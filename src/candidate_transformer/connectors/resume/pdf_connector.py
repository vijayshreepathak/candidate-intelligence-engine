"""Resume PDF source connector."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from candidate_transformer.connectors.base import SourceConnector
from candidate_transformer.exceptions import ConnectorError
from candidate_transformer.models import (
    ExtractedCandidate,
    ExtractedField,
    ExtractionResult,
    SourceType,
)
from candidate_transformer.utils import (
    extract_emails_from_text,
    extract_phones_from_text,
    extract_urls_from_text,
    normalize_whitespace,
)
from candidate_transformer.validators.education import filter_education_entries, is_valid_degree

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None  # type: ignore[assignment]


class ResumePDFConnector(SourceConnector):
    """Connector for resume PDF files with text extraction."""

    source_type = SourceType.RESUME_PDF
    connector_name = "resume_pdf"
    DEFAULT_WEIGHT = 0.78

    SKILL_KEYWORDS = {
        "python", "java", "javascript", "typescript", "react", "angular", "vue",
        "node.js", "nodejs", "django", "flask", "spring", "aws", "azure", "gcp", "docker",
        "kubernetes", "sql", "postgresql", "mysql", "mongodb", "redis", "git",
        "linux", "agile", "scrum", "machine learning", "deep learning", "nlp",
        "tensorflow", "pytorch", "spark", "hadoop", "kafka", "elasticsearch",
        "c++", "c#", "ruby", "go", "rust", "swift", "kotlin", "scala", "r",
        "tableau", "power bi", "excel", "jira", "confluence", "ci/cd", "jenkins",
        "terraform", "ansible", "graphql", "rest api", "microservices",
    }

    DEGREE_PATTERNS = [
        r"\b(?:B\.?\s*S\.?|B\.?\s*A\.?|B\.?\s*E\.?|Bachelor(?:'s)?(?:\s+of)?(?:\s+(?:Science|Arts|Engineering))?)\b",
        r"\b(?:M\.?\s*S\.?|M\.?\s*A\.?|M\.?\s*E\.?|M\.?\s*BA|Master(?:'s)?(?:\s+of)?(?:\s+(?:Science|Arts|Engineering|Business Administration))?)\b",
        r"\b(?:Ph\.?\s*D\.?|Doctor(?:ate)?(?:\s+of)?(?:\s+Philosophy)?)\b",
        r"\bAssociate(?:'s)?(?:\s+of)?(?:\s+(?:Science|Arts))?\b",
        r"\bMBA\b",
    ]

    def load(self, source_path: Path, **kwargs: Any) -> str:
        """Extract text from PDF file."""
        if not source_path.exists():
            raise ConnectorError(
                f"PDF file not found: {source_path}",
                connector=self.connector_name,
            )

        if fitz is None:
            raise ConnectorError(
                "PyMuPDF not installed",
                connector=self.connector_name,
            )

        try:
            doc = fitz.open(str(source_path))
            text_parts: list[str] = []
            for page in doc:
                text_parts.append(page.get_text())
            doc.close()
            return "\n".join(text_parts)
        except Exception as e:
            raise ConnectorError(
                f"Failed to parse PDF: {e}",
                connector=self.connector_name,
            ) from e

    def validate(self, raw_data: str) -> list[str]:
        """Validate extracted text."""
        errors: list[str] = []
        if not raw_data or len(raw_data.strip()) < 50:
            errors.append("PDF text extraction yielded insufficient content")
        return errors

    def extract(self, raw_data: str, *, source_path: Path | None = None) -> ExtractionResult:
        """Extract candidate data from resume text."""
        import time

        start = time.perf_counter()
        metadata = self.metadata(source_path) if source_path else self._default_metadata()
        metadata.weight = self.DEFAULT_WEIGHT

        text = normalize_whitespace(raw_data)
        fields: dict[str, ExtractedField] = {}
        warnings: list[str] = []

        name = self._extract_name(text)
        if name:
            fields["full_name"] = ExtractedField(
                name="full_name",
                value=name,
                confidence=metadata.weight * 0.7,
            )

        emails = extract_emails_from_text(text)
        if emails:
            fields["emails"] = ExtractedField(
                name="emails",
                value=emails,
                confidence=metadata.weight * 0.85,
            )

        phones = extract_phones_from_text(text)
        if phones:
            fields["phones"] = ExtractedField(
                name="phones",
                value=phones,
                confidence=metadata.weight * 0.75,
            )

        skills = self._extract_skills(text)
        if skills:
            fields["skills"] = ExtractedField(
                name="skills",
                value=skills,
                confidence=metadata.weight * 0.7,
            )

        education = self._extract_education(text)
        if education:
            fields["education"] = ExtractedField(
                name="education",
                value=education,
                confidence=metadata.weight * 0.65,
            )

        experience = self._extract_experience(text)
        if experience:
            fields["experience"] = ExtractedField(
                name="experience",
                value=experience,
                confidence=metadata.weight * 0.6,
            )

        urls = extract_urls_from_text(text)
        links: dict[str, str] = {}
        for url in urls:
            if "linkedin.com" in url.lower():
                links["linkedin"] = url
            elif "github.com" in url.lower():
                links["github"] = url
            elif "portfolio" not in links:
                links["portfolio"] = url

        if links:
            fields["links"] = ExtractedField(
                name="links",
                value=links,
                confidence=metadata.weight * 0.8,
            )

        if not fields:
            warnings.append("No fields extracted from resume")

        candidate = ExtractedCandidate(
            source_metadata=metadata,
            fields=fields,
            warnings=warnings,
            extraction_method="pdf_regex_extraction",
        )

        duration = (time.perf_counter() - start) * 1000

        return ExtractionResult(
            candidates=[candidate],
            metadata=metadata,
            warnings=warnings,
            duration_ms=duration,
        )

    def _extract_name(self, text: str) -> str | None:
        """Extract candidate name from resume (typically first prominent line)."""
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        for line in lines[:5]:
            if len(line) < 50 and not re.search(r"[@\d]|resume|curriculum|cv", line, re.I):
                words = line.split()
                if 2 <= len(words) <= 4 and all(w[0].isupper() for w in words if w):
                    return line
        return None

    def _extract_skills(self, text: str) -> list[str]:
        """Extract skills by keyword matching."""
        text_lower = text.lower()
        found: list[str] = []
        for skill in self.SKILL_KEYWORDS:
            if skill in text_lower:
                found.append(skill.title() if skill != "c++" else "C++")
        return list(dict.fromkeys(found))

    def _extract_education(self, text: str) -> list[dict[str, str]]:
        """Extract education entries from resume text with strict validation."""
        education: list[dict[str, str]] = []
        for pattern in self.DEGREE_PATTERNS:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                degree = match.group().strip()
                if not is_valid_degree(degree):
                    continue
                context_start = max(0, match.start() - 100)
                context_end = min(len(text), match.end() + 100)
                context = text[context_start:context_end]
                institution = self._find_institution(context)
                if not institution:
                    continue
                education.append({"degree": degree, "institution": institution})

        return filter_education_entries(education[:5], source_confidence=self.DEFAULT_WEIGHT)

    def _find_institution(self, context: str) -> str | None:
        """Find university/institution name near degree mention."""
        uni_pattern = r"(?:University|College|Institute|School)\s+of\s+[\w\s]+|[\w\s]+\s+(?:University|College|Institute)"
        match = re.search(uni_pattern, context, re.IGNORECASE)
        return match.group().strip() if match else None

    def _extract_experience(self, text: str) -> list[dict[str, str]]:
        """Extract work experience entries."""
        experience: list[dict[str, str]] = []
        exp_section = re.search(
            r"(?:experience|employment|work\s+history)(.*?)(?:education|skills|projects|$)",
            text,
            re.IGNORECASE | re.DOTALL,
        )

        if not exp_section:
            return experience

        section_text = exp_section.group(1)
        date_pattern = r"(\d{4})\s*[-–—]\s*(\d{4}|present|current)"
        matches = list(re.finditer(date_pattern, section_text, re.IGNORECASE))

        for match in matches:
            before = section_text[max(0, match.start() - 200):match.start()]
            lines = [l.strip() for l in before.split("\n") if l.strip()]
            if lines:
                company_line = lines[-1] if lines else ""
                title_line = lines[-2] if len(lines) > 1 else ""
                experience.append({
                    "company": company_line,
                    "title": title_line,
                    "start_date": match.group(1),
                    "end_date": match.group(2),
                })

        return experience[:10]

    def _default_metadata(self) -> Any:
        from candidate_transformer.models import SourceMetadata

        return SourceMetadata(
            source_type=self.source_type,
            source_id="resume_inline",
            connector=self.connector_name,
            weight=self.DEFAULT_WEIGHT,
        )
