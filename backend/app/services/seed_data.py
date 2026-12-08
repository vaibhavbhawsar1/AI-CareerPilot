from typing import Dict, List, Tuple
from sqlalchemy.orm import Session

from app.models.models import (
    Job,
    JobRequirement,
    LearningResource,
    Skill,
)
from app.services.jd_processor import parse_job_description
from app.services.job_adapters import fetch_all_live_jobs
from app.services.skill_taxonomy import normalize_skill_name


CURATED_RESOURCES: List[Tuple[str, str, str, str, str]] = [
    (
        "Power BI",
        "Microsoft Learn: Get started with Power BI",
        "Microsoft Learn",
        "https://learn.microsoft.com/en-us/training/powerplatform/power-bi/",
        "Official Learning Path",
        "Learn dashboards, data modeling, DAX basics, and interactive visual reporting.",
    ),
    (
        "Tableau",
        "Tableau Public Free Training Videos",
        "Tableau",
        "https://www.tableau.com/learn/training",
        "Video Course",
        "Create interactive charts, KPI dashboards, and calculated fields.",
    ),
    (
        "SQL",
        "SQL Reference and Interactive Tutorials",
        "W3Schools",
        "https://www.w3schools.com/sql/",
        "Interactive Tutorial",
        "Practice SELECT, JOIN, GROUP BY, subqueries, and window functions.",
    ),
    (
        "Python",
        "The Official Python Tutorial",
        "Python.org",
        "https://docs.python.org/3/tutorial/",
        "Official Documentation",
        "Master Python data structures, modules, file I/O, and clean idioms.",
    ),
    (
        "Pandas",
        "Pandas Getting Started & User Guide",
        "PyData",
        "https://pandas.pydata.org/docs/getting_started/index.html",
        "Official Documentation",
        "Learn DataFrame manipulation, merging, grouping, and missing-value cleaning.",
    ),
    (
        "Excel",
        "Microsoft Excel Video Training",
        "Microsoft Support",
        "https://support.microsoft.com/en-us/excel",
        "Official Training",
        "Master PivotTables, XLOOKUP, conditional formatting, and data cleaning.",
    ),
    (
        "React",
        "React Official Learn Guide",
        "React.dev",
        "https://react.dev/learn",
        "Interactive Docs",
        "Learn components, hooks, state management, and modern UI patterns.",
    ),
    (
        "TypeScript",
        "TypeScript Handbook for JS Programmers",
        "TypeScriptLang",
        "https://www.typescriptlang.org/docs/handbook/intro.html",
        "Official Handbook",
        "Learn static typing, interfaces, generics, and React + TS patterns.",
    ),
    (
        "FastAPI",
        "FastAPI Official Tutorial & User Guide",
        "FastAPI",
        "https://fastapi.tiangolo.com/tutorial/",
        "Official Tutorial",
        "Build typed REST APIs with Pydantic validation, dependency injection, and OpenAPI.",
    ),
    (
        "PostgreSQL",
        "PostgreSQL Tutorial & SQL Guide",
        "PostgreSQL.org",
        "https://www.postgresql.org/docs/current/tutorial.html",
        "Official Documentation",
        "Learn relational schema design, indexing, and transactional SQL queries.",
    ),
    (
        "Docker",
        "Docker Getting Started Workshop",
        "Docker Docs",
        "https://docs.docker.com/get-started/",
        "Hands-on Guide",
        "Containerize backend APIs and multi-service stacks using Dockerfile and Compose.",
    ),
    (
        "Kubernetes",
        "Kubernetes Basics Interactive Tutorial",
        "Kubernetes.io",
        "https://kubernetes.io/docs/tutorials/kubernetes-basics/",
        "Official Tutorial",
        "Deploy, scale, and manage containerized workloads with Pods and Services.",
    ),
    (
        "Machine Learning",
        "Intro to Machine Learning",
        "Kaggle Learn",
        "https://www.kaggle.com/learn/intro-to-machine-learning",
        "Free Micro-Course",
        "Hands-on model training, validation, and feature engineering.",
    ),
    (
        "NLP",
        "spaCy 101: Everything You Need to Know",
        "Explosion / spaCy",
        "https://spacy.io/usage/spacy-101",
        "Official Guide",
        "Tokenization, entity recognition, and linguistic pipelines in Python.",
    ),
    (
        "scikit-learn",
        "scikit-learn User Guide & Tutorials",
        "scikit-learn",
        "https://scikit-learn.org/stable/user_guide.html",
        "Official Documentation",
        "Vectorizers, cosine similarity, classification, and model evaluation metrics.",
    ),
    (
        "Git",
        "Git Handbook & Pro Git Book",
        "Git SCM",
        "https://git-scm.com/book/en/v2",
        "Free Book",
        "Branching, pull requests, rebasing, and collaborative Git workflows.",
    ),
    (
        "Statistics",
        "Statistics & Probability",
        "Khan Academy",
        "https://www.khanacademy.org/math/statistics-probability",
        "Free Course",
        "Distributions, hypothesis testing, correlation, and confidence intervals.",
    ),
    (
        "Data Visualization",
        "Data Visualization with Python",
        "Kaggle Learn",
        "https://www.kaggle.com/learn/data-visualization",
        "Free Micro-Course",
        "Build clear analytical charts and visual storytelling.",
    ),
    (
        "AWS",
        "AWS Cloud Practitioner Essentials",
        "AWS Skill Builder",
        "https://explore.skillbuilder.aws/learn",
        "Free Course",
        "Core cloud compute, storage, IAM, and deployment fundamentals.",
    ),
    (
        "ETL",
        "Building Data Pipelines Fundamentals",
        "freeCodeCamp",
        "https://www.freecodecamp.org/news/tag/data-engineering/",
        "Articles & Guides",
        "Extract, transform, and load patterns for analytics datasets.",
    ),
    (
        "Spring Boot",
        "Spring Boot Quickstart Guide",
        "Spring.io",
        "https://spring.io/quickstart",
        "Official Guide",
        "Create RESTful Java services with Spring Boot.",
    ),
    (
        "Java",
        "Java Tutorials Learning Paths",
        "Dev.java",
        "https://dev.java/learn/",
        "Official Learning Path",
        "Object-oriented Java fundamentals, collections, and streams.",
    ),
    (
        "REST API",
        "RESTful API Design Best Practices",
        "MDN Web Docs",
        "https://developer.mozilla.org/en-US/docs/Glossary/REST",
        "Reference Guide",
        "HTTP methods, status codes, stateless design, and JSON payloads.",
    ),
    (
        "Tailwind CSS",
        "Tailwind CSS Core Concepts",
        "Tailwind Docs",
        "https://tailwindcss.com/docs/utility-first",
        "Official Documentation",
        "Utility-first responsive layouts and design systems.",
    ),
]


def get_or_create_skill(db: Session, name: str, category: str = "Technical") -> Skill:
    canonical = normalize_skill_name(name)
    norm = canonical.lower()
    skill = db.query(Skill).filter(Skill.normalized_name == norm).first()
    if not skill:
        skill = Skill(name=canonical, normalized_name=norm, category=category)
        db.add(skill)
        db.flush()
    return skill


def seed_learning_resources(db: Session) -> None:
    if db.query(LearningResource).count() > 0:
        return
    for item in CURATED_RESOURCES:
        skill_name, title, provider, url, rtype, desc = item
        db.add(
            LearningResource(
                skill_name=skill_name,
                normalized_skill=normalize_skill_name(skill_name).lower(),
                title=title,
                provider=provider,
                url=url,
                resource_type=rtype,
                is_free=True,
                description=desc,
            )
        )
    db.commit()


def sync_live_jobs(db: Session) -> Dict[str, int]:
    """Fetch live real-world jobs from public adapters, parse JDs via NLP, and store new listings."""
    records = fetch_all_live_jobs()
    inserted = 0
    for rec in records:
        exists = db.query(Job).filter(Job.external_id == rec.external_id).first()
        if exists:
            continue
        job = Job(
            external_id=rec.external_id,
            source=rec.source,
            title=rec.title,
            company=rec.company,
            location=rec.location,
            work_mode=rec.work_mode,
            job_type=rec.job_type,
            experience_level=rec.experience_level,
            salary_or_stipend=rec.salary_or_stipend,
            description=rec.description,
            original_url=rec.original_url,
        )
        db.add(job)
        db.flush()
        parsed = parse_job_description(rec.title, rec.description, rec.experience_level)
        db.add(
            JobRequirement(
                job_id=job.id,
                required_skills=parsed["required_skills"],
                preferred_skills=parsed["preferred_skills"],
                soft_skills=parsed["soft_skills"],
                min_cgpa=parsed["min_cgpa"],
                education_requirement=parsed["education_requirement"],
                experience_requirement=parsed["experience_requirement"],
            )
        )
        inserted += 1
    db.commit()
    return {"inserted": inserted, "total_jobs": db.query(Job).count()}


def run_all_seeds(db: Session) -> None:
    """Initialize reference learning catalog and sync real live jobs if DB has no jobs yet."""
    seed_learning_resources(db)
    if db.query(Job).count() == 0:
        sync_live_jobs(db)
