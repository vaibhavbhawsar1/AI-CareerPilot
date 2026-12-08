import re
from typing import Dict, List, Set, Tuple

# Canonical skill -> (category, list of lowercase regex aliases)
SKILL_CATALOG: Dict[str, Tuple[str, List[str]]] = {
    "Python": ("Programming", ["python", "py"]),
    "SQL": ("Database", ["sql", "mysql", "tsql", "pl/sql", "sqlite"]),
    "PostgreSQL": ("Database", ["postgresql", "postgres"]),
    "MongoDB": ("Database", ["mongodb", "mongo"]),
    "Redis": ("Database", ["redis"]),
    "Snowflake": ("Data & Analytics", ["snowflake"]),
    "Airflow": ("Data & Analytics", ["airflow", "apache airflow"]),
    "dbt": ("Data & Analytics", ["dbt"]),
    "Spark": ("Data & Analytics", ["spark", "apache spark", "pyspark"]),
    "Kafka": ("Backend", ["kafka", "apache kafka"]),
    "Pandas": ("Data & AI", ["pandas"]),
    "NumPy": ("Data & AI", ["numpy"]),
    "Excel": ("Data & Analytics", ["excel", "ms excel", "microsoft excel"]),
    "Power BI": ("Data & Analytics", ["power bi", "powerbi"]),
    "Tableau": ("Data & Analytics", ["tableau"]),
    "Looker": ("Data & Analytics", ["looker"]),
    "R": ("Data & Analytics", ["r programming", "rstudio"]),
    "scikit-learn": ("Data & AI", ["scikit-learn", "sklearn", "scikit learn"]),
    "Machine Learning": ("Data & AI", ["machine learning"]),
    "Deep Learning": ("Data & AI", ["deep learning"]),
    "NLP": ("Data & AI", ["nlp", "natural language processing"]),
    "spaCy": ("Data & AI", ["spacy"]),
    "Sentence Transformers": ("Data & AI", ["sentence transformers", "sentence-transformers", "sbert"]),
    "PyTorch": ("Data & AI", ["pytorch"]),
    "TensorFlow": ("Data & AI", ["tensorflow"]),
    "Statistics": ("Data & Analytics", ["statistics", "statistical analysis", "probability"]),
    "Data Visualization": ("Data & Analytics", ["data visualization", "data viz", "seaborn", "eda"]),
    "Matplotlib": ("Data & Analytics", ["matplotlib"]),
    "Plotly": ("Data & Analytics", ["plotly"]),
    "JavaScript": ("Frontend", ["javascript", "ecmascript"]),
    "TypeScript": ("Frontend", ["typescript"]),
    "React": ("Frontend", ["react", "reactjs", "react.js"]),
    "Next.js": ("Frontend", ["next.js", "nextjs"]),
    "Vue.js": ("Frontend", ["vue", "vue.js", "vuejs"]),
    "Angular": ("Frontend", ["angular"]),
    "HTML": ("Frontend", ["html", "html5"]),
    "CSS": ("Frontend", ["css", "css3"]),
    "Tailwind CSS": ("Frontend", ["tailwind css", "tailwindcss", "tailwind"]),
    "Node.js": ("Backend", ["node.js", "nodejs", "node js"]),
    "Express.js": ("Backend", ["express", "express.js", "expressjs"]),
    "GraphQL": ("Backend", ["graphql"]),
    "FastAPI": ("Backend", ["fastapi"]),
    "Django": ("Backend", ["django"]),
    "Flask": ("Backend", ["flask"]),
    "SQLAlchemy": ("Backend", ["sqlalchemy"]),
    "REST API": ("Backend", ["rest api", "restful api", "rest apis", "restful apis", "rest"]),
    "Java": ("Programming", ["java"]),
    "Spring Boot": ("Backend", ["spring boot", "springboot"]),
    "Go": ("Programming", ["golang"]),
    "Rust": ("Programming", ["rust"]),
    "PHP": ("Programming", ["php"]),
    "C++": ("Programming", ["c\\+\\+", "cpp"]),
    "Git": ("DevOps & Tools", ["git", "github", "gitlab"]),
    "Docker": ("DevOps & Tools", ["docker", "containers"]),
    "Kubernetes": ("DevOps & Tools", ["kubernetes", "k8s"]),
    "Terraform": ("DevOps & Tools", ["terraform"]),
    "CI/CD": ("DevOps & Tools", ["ci/cd", "cicd", "github actions", "jenkins"]),
    "AWS": ("Cloud", ["aws", "amazon web services"]),
    "GCP": ("Cloud", ["gcp", "google cloud"]),
    "Azure": ("Cloud", ["azure", "microsoft azure"]),
    "Linux": ("DevOps & Tools", ["linux", "bash"]),
    "PyMuPDF": ("Data & AI", ["pymupdf", "fitz"]),
    "Jupyter": ("Data & Analytics", ["jupyter", "jupyter notebook"]),
    "ETL": ("Data & Analytics", ["etl", "data pipeline", "data pipelines"]),
    "A/B Testing": ("Data & Analytics", ["a/b testing", "ab testing"]),
}

SOFT_SKILLS: Dict[str, List[str]] = {
    "Communication": ["communication", "written communication", "verbal communication"],
    "Problem Solving": ["problem solving", "problem-solving", "analytical thinking"],
    "Teamwork": ["teamwork", "collaboration", "team player"],
    "Time Management": ["time management", "prioritization"],
}

_COMPILED_TECH: Dict[str, List[re.Pattern]] = {}
for canonical, (_, aliases) in SKILL_CATALOG.items():
    patterns = []
    for alias in aliases:
        if alias in {"c\\+\\+"}:
            patterns.append(re.compile(r"(?<![a-z0-9])c\+\+(?![a-z0-9])", re.IGNORECASE))
        else:
            escaped = re.escape(alias)
            patterns.append(re.compile(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", re.IGNORECASE))
    _COMPILED_TECH[canonical] = patterns

_COMPILED_SOFT: Dict[str, List[re.Pattern]] = {
    canonical: [
        re.compile(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", re.IGNORECASE)
        for alias in aliases
    ]
    for canonical, aliases in SOFT_SKILLS.items()
}

_ALIAS_TO_CANONICAL: Dict[str, str] = {}
for canonical, (_, aliases) in SKILL_CATALOG.items():
    _ALIAS_TO_CANONICAL[canonical.lower()] = canonical
    for alias in aliases:
        _ALIAS_TO_CANONICAL[alias.replace("\\", "").lower()] = canonical


def normalize_skill_name(raw: str) -> str:
    """Return canonical skill casing when known, otherwise trimmed original."""
    cleaned = raw.strip()
    if not cleaned:
        return ""
    return _ALIAS_TO_CANONICAL.get(cleaned.lower(), cleaned)


def extract_skills_from_text(text: str) -> Tuple[List[str], List[str]]:
    """Extract canonical technical skills and soft skills from text."""
    if not text:
        return [], []
    tech_found: List[str] = []
    seen_tech: Set[str] = set()
    for canonical, patterns in _COMPILED_TECH.items():
        if any(p.search(text) for p in patterns):
            if canonical not in seen_tech:
                tech_found.append(canonical)
                seen_tech.add(canonical)

    soft_found: List[str] = []
    seen_soft: Set[str] = set()
    for canonical, patterns in _COMPILED_SOFT.items():
        if any(p.search(text) for p in patterns):
            if canonical not in seen_soft:
                soft_found.append(canonical)
                seen_soft.add(canonical)

    return tech_found, soft_found
