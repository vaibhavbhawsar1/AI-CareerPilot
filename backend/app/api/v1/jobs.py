import hashlib
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.redis_client import (
    cache_get_json,
    cache_set_json,
    invalidate_all_jobs_cache,
    invalidate_user_cache,
)
from app.core.security import get_current_user
from app.models.models import Application, Job, JobMatch, JobRequirement, User
from app.schemas.schemas import JobIngestRequest, JobMatchSummary, JobOut
from app.services.helpers import (
    compute_and_store_match,
    is_job_recommended_for_profile,
    job_has_required_skills,
    log_activity,
    serialize_job,
)
from app.services.jd_processor import parse_job_description
from app.services.seed_data import sync_live_jobs

router = APIRouter(tags=["Jobs & Matching"])


def _attach_matches_and_status(db: Session, user: User, jobs: List[Job]) -> List[JobOut]:
    profile = user.profile
    app_map = {}
    match_map = {}
    if profile:
        apps = db.query(Application).filter(Application.profile_id == profile.id).all()
        app_map = {a.job_id: (a.status, a.id) for a in apps}
        existing_matches = db.query(JobMatch).filter(JobMatch.profile_id == profile.id).all()
        match_map = {m.job_id: m for m in existing_matches}

    out: List[JobOut] = []
    for job in jobs:
        match_obj = match_map.get(job.id)
        if profile and match_obj is None:
            match_obj = compute_and_store_match(db, profile, job)
        app_info = app_map.get(job.id)
        out.append(
            serialize_job(
                job,
                match_obj,
                app_info[0] if app_info else None,
                app_info[1] if app_info else None,
            )
        )
    return out


@router.get("/jobs", response_model=List[JobOut])
def list_jobs(
    role: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    work_mode: Optional[str] = Query(default=None),
    job_type: Optional[str] = Query(default=None),
    experience_level: Optional[str] = Query(default=None),
    skill: Optional[str] = Query(default=None),
    matched_only: bool = Query(default=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filter_sig = hashlib.sha1(
        f"{role or ''}|{location or ''}|{work_mode or ''}|{job_type or ''}|{experience_level or ''}|{skill or ''}|{matched_only}".lower().encode()
    ).hexdigest()[:16]
    cache_key = f"careerpilot:jobs:{current_user.id}:{filter_sig}"
    cached = cache_get_json(cache_key)
    if isinstance(cached, list):
        return [JobOut(**item) for item in cached]

    jobs = db.query(Job).order_by(Job.posted_at.desc()).all()
    filtered: List[Job] = []
    for j in jobs:
        if not job_has_required_skills(j):
            continue
        if role and role.lower() not in j.title.lower() and role.lower() not in j.description.lower():
            continue
        if location and location.lower() not in j.location.lower():
            continue
        if work_mode and work_mode.lower() != "all" and j.work_mode.lower() != work_mode.lower():
            continue
        if job_type and job_type.lower() != "all" and j.job_type.lower() != job_type.lower():
            continue
        if experience_level and experience_level.lower() != "all" and experience_level.lower() not in j.experience_level.lower():
            continue
        if skill:
            req_skills = (j.requirements.required_skills if j.requirements else []) or []
            if not any(skill.lower() in s.lower() for s in req_skills) and skill.lower() not in j.description.lower():
                continue
        filtered.append(j)

    results = _attach_matches_and_status(db, current_user, filtered)
    if matched_only:
        results = [r for r in results if is_job_recommended_for_profile(r, current_user.profile)]
    results.sort(
        key=lambda x: (
            len(x.match.matching_skills) if x.match else 0,
            x.match.overall_score if x.match else 0,
        ),
        reverse=True,
    )
    cache_set_json(cache_key, [r.model_dump(mode="json") for r in results], ttl_seconds=120)
    return results


@router.post("/jobs/sync")
def sync_jobs_from_live_apis(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetch fresh real-world jobs from public Remotive and Arbeitnow APIs."""
    summary = sync_live_jobs(db)
    if current_user.profile:
        log_activity(
            db,
            current_user.profile.id,
            "Live Jobs Synced",
            f"Synced live job boards ({summary['inserted']} new, {summary['total_jobs']} total)",
        )
        db.commit()
    invalidate_all_jobs_cache()
    return summary


@router.post("/jobs/ingest", response_model=JobOut, status_code=201)
def ingest_custom_job(
    payload: JobIngestRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """User-provided job adapter: parse & store a pasted job description or URL."""
    digest = hashlib.sha1(f"{payload.title.lower()}|{payload.company.lower()}".encode()).hexdigest()[:12]
    ext_id = f"user-{digest}"
    existing = db.query(Job).filter(Job.external_id == ext_id).first()
    if existing:
        raise HTTPException(status_code=409, detail="A job with the same title and company already exists.")

    job = Job(
        external_id=ext_id,
        source=payload.source or "User-Provided JD",
        title=payload.title.strip(),
        company=payload.company.strip(),
        location=payload.location.strip(),
        work_mode=payload.work_mode.strip(),
        job_type=payload.job_type.strip(),
        experience_level=payload.experience_level.strip(),
        salary_or_stipend=payload.salary_or_stipend.strip(),
        description=payload.description.strip(),
        original_url=payload.original_url.strip(),
    )
    db.add(job)
    db.flush()

    parsed = parse_job_description(job.title, job.description, job.experience_level)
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
    if current_user.profile:
        log_activity(db, current_user.profile.id, "Job Added", f"Added custom JD: {job.title} at {job.company}")
    db.commit()
    db.refresh(job)
    invalidate_all_jobs_cache()

    match_obj = compute_and_store_match(db, current_user.profile, job) if current_user.profile else None
    return serialize_job(job, match_obj)


@router.get("/recommendations", response_model=List[JobOut])
def get_recommendations(
    limit: int = Query(default=6, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cache_key = f"careerpilot:recommendations:{current_user.id}:{limit}"
    cached = cache_get_json(cache_key)
    if isinstance(cached, list):
        return [JobOut(**item) for item in cached]

    jobs = [j for j in db.query(Job).all() if job_has_required_skills(j)]
    results = _attach_matches_and_status(db, current_user, jobs)
    results = [r for r in results if is_job_recommended_for_profile(r, current_user.profile)]
    results.sort(
        key=lambda x: (
            len(x.match.matching_skills) if x.match else 0,
            x.match.overall_score if x.match else 0,
        ),
        reverse=True,
    )
    top = results[:limit]
    cache_set_json(cache_key, [r.model_dump(mode="json") for r in top], ttl_seconds=120)
    return top


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job_detail(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return _attach_matches_and_status(db, current_user, [job])[0]


@router.post("/jobs/{job_id}/match", response_model=JobMatchSummary)
def recalculate_job_match(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    if not current_user.profile:
        raise HTTPException(status_code=400, detail="Candidate profile missing.")

    m = compute_and_store_match(db, current_user.profile, job)
    invalidate_user_cache(current_user.id, current_user.profile.id)
    return JobMatchSummary(
        overall_score=m.overall_score,
        skill_coverage_k=m.skill_coverage_k,
        semantic_similarity_s=m.semantic_similarity_s,
        project_relevance_p=m.project_relevance_p,
        eligibility_e=m.eligibility_e,
        matching_skills=m.matching_skills or [],
        missing_skills=m.missing_skills or [],
        why_matches=m.why_matches or [],
    )
