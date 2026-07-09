"""Skill canonicalization with synonym mapping and fuzzy matching."""

from __future__ import annotations

import re
from typing import Any

from rapidfuzz import fuzz, process

from candidate_transformer.models import NormalizationResult
from candidate_transformer.normalizers.base import BaseNormalizer

SKILL_SYNONYMS: dict[str, str] = {
    "js": "JavaScript",
    "javascript": "JavaScript",
    "java script": "JavaScript",
    "ecmascript": "JavaScript",
    "es6": "JavaScript",
    "py": "Python",
    "python3": "Python",
    "python 3": "Python",
    "reactjs": "React",
    "react.js": "React",
    "react js": "React",
    "react native": "React Native",
    "rn": "React Native",
    "node": "Node.js",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "node js": "Node.js",
    "ts": "TypeScript",
    "typescript": "TypeScript",
    "aws": "Amazon Web Services",
    "amazon web services": "Amazon Web Services",
    "gcp": "Google Cloud Platform",
    "google cloud": "Google Cloud Platform",
    "k8s": "Kubernetes",
    "kube": "Kubernetes",
    "kubernates": "Kubernetes",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "psql": "PostgreSQL",
    "mongo": "MongoDB",
    "mongodb": "MongoDB",
    "ml": "Machine Learning",
    "machine learning": "Machine Learning",
    "ai": "Artificial Intelligence",
    "artificial intelligence": "Artificial Intelligence",
    "dl": "Deep Learning",
    "deep learning": "Deep Learning",
    "nlp": "Natural Language Processing",
    "natural language processing": "Natural Language Processing",
    "c++": "C++",
    "cpp": "C++",
    "c#": "C#",
    "csharp": "C#",
    "golang": "Go",
    "go lang": "Go",
    "ruby on rails": "Ruby on Rails",
    "ror": "Ruby on Rails",
    "rails": "Ruby on Rails",
    "vue": "Vue.js",
    "vuejs": "Vue.js",
    "vue.js": "Vue.js",
    "angularjs": "Angular",
    "angular.js": "Angular",
    "tf": "TensorFlow",
    "tensorflow": "TensorFlow",
    "pt": "PyTorch",
    "pytorch": "PyTorch",
    "scikit-learn": "Scikit-learn",
    "sklearn": "Scikit-learn",
    "sci-kit learn": "Scikit-learn",
    "ci/cd": "CI/CD",
    "cicd": "CI/CD",
    "ci cd": "CI/CD",
    "devops": "DevOps",
    "dev ops": "DevOps",
    "agile": "Agile",
    "scrum": "Scrum",
    "kanban": "Kanban",
    "sql": "SQL",
    "nosql": "NoSQL",
    "no sql": "NoSQL",
    "rest": "REST API",
    "rest api": "REST API",
    "rest apis": "REST API",
    "restful": "REST API",
    "api": "REST API",
    "graphql": "GraphQL",
    "graph ql": "GraphQL",
    "docker": "Docker",
    "containers": "Docker",
    "containerization": "Docker",
    "microservices": "Microservices",
    "micro services": "Microservices",
    "microservice": "Microservices",
    "spark": "Apache Spark",
    "apache spark": "Apache Spark",
    "hadoop": "Hadoop",
    "apache hadoop": "Hadoop",
    "kafka": "Apache Kafka",
    "apache kafka": "Apache Kafka",
    "redis": "Redis",
    "elasticsearch": "Elasticsearch",
    "elastic search": "Elasticsearch",
    "es": "Elasticsearch",
    "solr": "Apache Solr",
    "apache solr": "Apache Solr",
    "scala": "Scala",
    "django": "Django",
    "git": "Git",
    "jira": "Jira",
    "confluence": "Confluence",
    "jenkins": "Jenkins",
    "terraform": "Terraform",
    "ansible": "Ansible",
    "tableau": "Tableau",
    "power bi": "Power BI",
    "excel": "Excel",
    "linux": "Linux",
    "java": "Java",
    "ruby": "Ruby",
    "rust": "Rust",
    "swift": "Swift",
    "kotlin": "Kotlin",
    "r": "R",
}

NOISE_SKILLS: frozenset[str] = frozenset({
    "dashboard", "infrastructure", "development", "education", "experience",
    "current", "profile", "summary", "objective", "contact", "references",
    "projects", "certifications", "languages", "hobbies", "interests",
    "professional", "personal", "technical", "skills", "work", "history",
    "employment", "resume", "curriculum", "vitae", "unknown", "other",
    "misc", "general", "various", "etc", "na", "n/a",
})

CANONICAL_SKILLS: list[str] = sorted(set(SKILL_SYNONYMS.values()))
CANONICAL_BY_LOWER: dict[str, str] = {s.lower(): s for s in CANONICAL_SKILLS}


class SkillNormalizer(BaseNormalizer):
    """Canonicalize skills using synonym mapping and fuzzy matching."""

    name = "skill"
    FUZZY_THRESHOLD = 85

    def normalize(self, value: Any, *, context: dict[str, Any] | None = None) -> NormalizationResult:
        original = str(value).strip()
        lower = original.lower()

        if lower in NOISE_SKILLS or len(lower) < 2:
            return NormalizationResult(
                field="skill",
                original_value=original,
                normalized_value=None,
                success=False,
                normalizer=self.name,
                warnings=[f"Rejected noise skill: {original}"],
            )

        if lower in SKILL_SYNONYMS:
            canonical = SKILL_SYNONYMS[lower]
            return NormalizationResult(
                field="skill",
                original_value=original,
                normalized_value=canonical,
                success=True,
                normalizer=self.name,
                metadata={"match_type": "exact_synonym"},
            )

        if lower in CANONICAL_BY_LOWER:
            return NormalizationResult(
                field="skill",
                original_value=original,
                normalized_value=CANONICAL_BY_LOWER[lower],
                success=True,
                normalizer=self.name,
                metadata={"match_type": "canonical_match"},
            )

        match = process.extractOne(
            lower,
            list(SKILL_SYNONYMS.keys()),
            scorer=fuzz.ratio,
            score_cutoff=self.FUZZY_THRESHOLD,
        )
        if match:
            canonical = SKILL_SYNONYMS[match[0]]
            return NormalizationResult(
                field="skill",
                original_value=original,
                normalized_value=canonical,
                success=True,
                normalizer=self.name,
                metadata={"match_type": "fuzzy_synonym", "fuzzy_score": match[1]},
            )

        canon_match = process.extractOne(
            lower,
            list(CANONICAL_BY_LOWER.keys()),
            scorer=fuzz.ratio,
            score_cutoff=self.FUZZY_THRESHOLD,
        )
        if canon_match:
            canonical = CANONICAL_BY_LOWER[canon_match[0]]
            return NormalizationResult(
                field="skill",
                original_value=original,
                normalized_value=canonical,
                success=True,
                normalizer=self.name,
                metadata={"match_type": "fuzzy_canonical", "fuzzy_score": canon_match[1]},
            )

        title_case = original.title()
        if title_case.lower() in NOISE_SKILLS:
            return NormalizationResult(
                field="skill",
                original_value=original,
                normalized_value=None,
                success=False,
                normalizer=self.name,
                warnings=[f"Rejected noise skill: {original}"],
            )

        if title_case in CANONICAL_SKILLS:
            return NormalizationResult(
                field="skill",
                original_value=original,
                normalized_value=title_case,
                success=True,
                normalizer=self.name,
                metadata={"match_type": "title_canonical"},
            )

        if re.match(r"^[a-z0-9+#.\-/ ]{2,}$", lower):
            return NormalizationResult(
                field="skill",
                original_value=original,
                normalized_value=title_case,
                success=True,
                normalizer=self.name,
                metadata={"match_type": "title_case_fallback"},
            )

        return NormalizationResult(
            field="skill",
            original_value=original,
            normalized_value=None,
            success=False,
            normalizer=self.name,
            warnings=[f"Unrecognized skill: {original}"],
        )

    def can_normalize(self, field_type: str) -> bool:
        return field_type in ("skill", "skills")
