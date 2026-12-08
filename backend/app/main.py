import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import Base, SessionLocal, database_status, engine
from app.core.redis_client import redis_status, reset_redis_client
from app.models.models import CandidateProfile, JobMatch, Resume
from app.services.db_migration import migrate_sqlite_to_engine
from app.services.helpers import (
    has_candidate_matching_data,
    hydrate_resume_content,
    job_has_required_skills,
)
from app.services.seed_data import run_all_seeds
from sqlalchemy.orm.attributes import flag_modified


SERVER_BOOT_ID = uuid.uuid4().hex


def _ensure_profile_link_columns() -> None:
    """Safely add social/portfolio link columns on existing SQLite/PostgreSQL databases."""
    inspector = inspect(engine)
    if "candidate_profiles" not in inspector.get_table_names():
        return
    existing = {col["name"] for col in inspector.get_columns("candidate_profiles")}
    migrations = {
        "linkedin_url": "VARCHAR(500) DEFAULT ''",
        "github_url": "VARCHAR(500) DEFAULT ''",
        "portfolio_url": "VARCHAR(500) DEFAULT ''",
        "other_links": "JSON DEFAULT '[]'",
    }
    with engine.begin() as conn:
        for col_name, col_ddl in migrations.items():
            if col_name not in existing:
                conn.execute(text(f"ALTER TABLE candidate_profiles ADD COLUMN {col_name} {col_ddl}"))


def _heal_saved_resumes(db) -> None:
    """Repair stored resumes and drop stale matches for jobs without required skills or empty profiles."""
    resumes = db.query(Resume).all()
    changed = False
    for resume in resumes:
        if not resume.profile:
            continue
        healed = hydrate_resume_content(resume.content_json, resume.profile)
        if healed != resume.content_json:
            resume.content_json = healed
            flag_modified(resume, "content_json")
            changed = True
    for jm in db.query(JobMatch).all():
        if not jm.profile or not jm.job or not job_has_required_skills(jm.job) or not has_candidate_matching_data(jm.profile):
            db.delete(jm)
            changed = True
    if changed:
        db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _ensure_profile_link_columns()
    if not settings.DATABASE_URL.startswith("sqlite") and settings.SQLITE_MIGRATION_PATH:
        migrate_sqlite_to_engine(settings.SQLITE_MIGRATION_PATH, engine)
    db = SessionLocal()
    try:
        run_all_seeds(db)
        _heal_saved_resumes(db)
    finally:
        db.close()
    yield
    reset_redis_client()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="AI CareerPilot — Intelligent AI-Based Job Discovery, Resume Optimization and Career Recommendation Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health")
@app.get(f"{settings.API_V1_PREFIX}/health")
def health_check():
    db_info = database_status()
    cache_info = redis_status()
    overall = "ok" if db_info["status"] == "connected" else "degraded"
    return {
        "status": overall,
        "service": settings.PROJECT_NAME,
        "boot_id": SERVER_BOOT_ID,
        "database": db_info,
        "redis": cache_info,
    }
