"""Generate sample resume PDF for testing."""

from pathlib import Path

RESUME_TEXT = """
Sarah Chen
sarah.chen@techcorp.com | (415) 555-0142
San Francisco, CA
https://linkedin.com/in/sarahchen | https://github.com/schen-dev

SUMMARY
Senior Software Engineer with 8+ years of experience in full-stack development,
distributed systems, and cloud infrastructure. Passionate about building
scalable applications and mentoring junior engineers.

SKILLS
Python, JavaScript, TypeScript, React, Node.js, AWS, Docker, Kubernetes,
PostgreSQL, MongoDB, Redis, Git, Agile, Scrum, Machine Learning, CI/CD

EXPERIENCE

TechCorp Inc - Senior Software Engineer
March 2020 - Present
- Led migration of monolithic application to microservices architecture
- Designed and implemented Kubernetes-based deployment pipeline
- Mentored team of 4 junior engineers

StartupXYZ - Software Engineer
June 2017 - February 2020
- Built real-time data processing pipeline using Python and Apache Kafka
- Developed React-based admin dashboard serving 10K+ daily users

DataFlow Systems - Junior Developer
August 2015 - May 2017
- Maintained ETL pipelines processing 1M+ records daily
- Implemented REST APIs using Django and PostgreSQL

EDUCATION

Stanford University
Master of Science in Computer Science
2013 - 2015

UC Berkeley
Bachelor of Science in Computer Science
2009 - 2013
"""


def generate_resume_pdf(output_path: Path) -> None:
    """Generate a sample resume PDF."""
    try:
        import fitz
    except ImportError:
        print("PyMuPDF not installed, skipping PDF generation")
        return

    doc = fitz.open()
    page = doc.new_page(width=612, height=792)

    text_instances = page.insert_text(
        (50, 50),
        RESUME_TEXT,
        fontsize=10,
        fontname="helv",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    doc.close()
    print(f"Generated: {output_path}")


if __name__ == "__main__":
    generate_resume_pdf(
        Path(__file__).parent.parent / "examples" / "sample_inputs" / "resume_sarah_chen.pdf"
    )
