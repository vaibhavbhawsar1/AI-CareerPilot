from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.services.seed_data import run_all_seeds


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


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _ensure_profile_link_columns()
    db = SessionLocal()
    try:
        run_all_seeds(db)
    finally:
        db.close()
    yield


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
def health_check():
    return {"status": "ok", "service": settings.PROJECT_NAME}
