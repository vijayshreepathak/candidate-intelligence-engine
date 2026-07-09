"""Skill categorization for merge visualization grouping."""

from __future__ import annotations

SKILL_CATEGORIES: dict[str, set[str]] = {
    "Languages": {
        "Python", "JavaScript", "TypeScript", "Java", "Go", "Ruby", "C++", "C#",
        "Rust", "Kotlin", "Swift", "Scala", "PHP", "R", "Elixir", "C",
    },
    "Frameworks": {
        "React", "React Native", "Angular", "Vue.js", "Node.js", "Ruby on Rails",
        "Django", "Flask", "FastAPI", "Spring", "Express.js", "Next.js",
    },
    "Cloud": {
        "Amazon Web Services", "Google Cloud Platform", "Microsoft Azure",
        "Azure", "Heroku", "DigitalOcean",
    },
    "Databases": {
        "PostgreSQL", "MongoDB", "MySQL", "Redis", "Elasticsearch", "DynamoDB",
        "SQLite", "Cassandra", "Oracle",
    },
    "Messaging": {
        "Kafka", "RabbitMQ", "Apache Kafka", "SQS", "SNS", "ActiveMQ",
    },
    "DevOps": {
        "Docker", "Kubernetes", "CI/CD", "DevOps", "Terraform", "Ansible",
        "Jenkins", "GitHub Actions", "Helm",
    },
    "Practices": {
        "Agile", "Scrum", "REST API", "GraphQL", "Microservices", "TDD",
        "Design Patterns", "System Design",
    },
    "ML": {
        "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch",
        "Natural Language Processing", "Artificial Intelligence", "Scikit-learn",
        "Data-Engineering",
    },
}

_CATEGORY_ORDER = [
    "Languages",
    "Frameworks",
    "Cloud",
    "Databases",
    "Messaging",
    "DevOps",
    "Practices",
    "ML",
    "Other",
]

_LOOKUP: dict[str, str] = {}
for category, names in SKILL_CATEGORIES.items():
    for name in names:
        _LOOKUP[name.lower()] = category


def categorize_skill(canonical_name: str) -> str:
    """Return the display category for a canonical skill name."""
    return _LOOKUP.get(canonical_name.lower(), "Other")


def category_sort_key(category: str) -> int:
    """Sort categories in a stable display order."""
    try:
        return _CATEGORY_ORDER.index(category)
    except ValueError:
        return len(_CATEGORY_ORDER)
