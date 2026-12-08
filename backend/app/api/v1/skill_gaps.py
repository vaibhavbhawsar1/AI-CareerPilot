from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.redis_client import cache_get_json, cache_set_json
from app.core.security import get_current_user
from app.models.models import Job, LearningResource, User
from app.schemas.schemas import LearningResourceOut, SkillGapReportOut
from app.services.skill_gap import compute_skill_gaps
from app.services.skill_taxonomy import normalize_skill_name

router = APIRouter(tags=["Skill Gap Coach"])


@router.get("/jobs/{job_id}/skill-gaps", response_model=SkillGapReportOut)
def get_job_skill_gaps(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    cache_key = f"careerpilot:skill_gaps:{current_user.id}:{job_id}"
    cached = cache_get_json(cache_key)
    if isinstance(cached, dict):
        return SkillGapReportOut(**cached)

    req_skills = (job.requirements.required_skills if job.requirements else []) or []
    candidate_skills = (
        [cs.skill.name for cs in current_user.profile.candidate_skills if cs.skill]
        if current_user.profile
        else []
    )
    gap_data = compute_skill_gaps(db, req_skills, candidate_skills)
    report = SkillGapReportOut(
        job_id=job.id,
        job_title=job.title,
        company=job.company,
        **gap_data,
    )
    cache_set_json(cache_key, report.model_dump(mode="json"), ttl_seconds=180)
    return report


@router.get("/learning-resources", response_model=List[LearningResourceOut])
def list_learning_resources(
    skill: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    norm = normalize_skill_name(skill).lower() if skill else "all"
    cache_key = f"careerpilot:learning_resources:{norm}"
    cached = cache_get_json(cache_key)
    if isinstance(cached, list):
        return [LearningResourceOut(**item) for item in cached]

    query = db.query(LearningResource)
    if skill:
        query = query.filter(LearningResource.normalized_skill == norm)
    rows = query.order_by(LearningResource.skill_name.asc()).all()
    items = [
        LearningResourceOut(
            id=r.id,
            skill_name=r.skill_name,
            title=r.title,
            provider=r.provider,
            url=r.url,
            resource_type=r.resource_type,
            is_free=r.is_free,
            description=r.description,
        )
        for r in rows
    ]
    cache_set_json(cache_key, [item.model_dump(mode="json") for item in items], ttl_seconds=600)
    return items
