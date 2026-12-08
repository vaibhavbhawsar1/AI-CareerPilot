from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.jobs import _attach_matches_and_status
from app.core.database import get_db
from app.core.redis_client import cache_get_json, cache_set_json, invalidate_user_cache
from app.core.security import get_current_user
from app.models.models import ActivityLog, Application, Integration, Job, User
from app.schemas.schemas import ActivityOut, DashboardOut, IntegrationItem
from app.services.helpers import (
    calculate_completion,
    get_completion_checklist,
    is_job_recommended_for_profile,
    job_has_required_skills,
    log_activity,
    profile_contact_snapshot,
    sync_saved_resumes_contact,
)

router = APIRouter(tags=["Dashboard & Integrations"])


@router.get("/dashboard", response_model=DashboardOut)
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if not profile:
        return DashboardOut(
            profile_completion=0,
            average_match_score=0.0,
            saved_jobs_count=0,
            applications_count=0,
            stage_counts={"Saved": 0, "Applied": 0, "Interview": 0, "Rejected": 0},
            top_recommendations=[],
            recent_activity=[],
        )

    cache_key = f"careerpilot:dashboard:{current_user.id}"
    cached = cache_get_json(cache_key)
    if isinstance(cached, dict):
        return DashboardOut(**cached)

    jobs = [j for j in db.query(Job).all() if job_has_required_skills(j)]
    matched_jobs = _attach_matches_and_status(db, current_user, jobs)
    recommended = [r for r in matched_jobs if is_job_recommended_for_profile(r, profile)]
    recommended.sort(
        key=lambda x: (
            len(x.match.matching_skills) if x.match else 0,
            x.match.overall_score if x.match else 0,
        ),
        reverse=True,
    )

    scores = [j.match.overall_score for j in recommended if j.match]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0

    apps = db.query(Application).filter(Application.profile_id == profile.id).all()
    stage_counts = {"Saved": 0, "Applied": 0, "Interview": 0, "Rejected": 0}
    for a in apps:
        stage_counts[a.status] = stage_counts.get(a.status, 0) + 1

    logs = (
        db.query(ActivityLog)
        .filter(ActivityLog.profile_id == profile.id)
        .order_by(ActivityLog.created_at.desc())
        .limit(8)
        .all()
    )

    dashboard_out = DashboardOut(
        profile_completion=calculate_completion(profile),
        completion_checklist=get_completion_checklist(profile),
        average_match_score=avg_score,
        saved_jobs_count=stage_counts["Saved"],
        applications_count=len(apps),
        stage_counts=stage_counts,
        top_recommendations=recommended[:4],
        recent_activity=[
            ActivityOut(id=l.id, action=l.action, detail=l.detail, created_at=l.created_at)
            for l in logs
        ],
    )
    cache_set_json(cache_key, dashboard_out.model_dump(mode="json"), ttl_seconds=120)
    return dashboard_out


@router.get("/integrations", response_model=List[IntegrationItem])
def list_integrations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if not profile:
        return []
    rows = db.query(Integration).filter(Integration.profile_id == profile.id).all()
    existing_providers = {r.provider for r in rows}
    added = False
    for provider, col_val in [
        ("github", profile.github_url),
        ("linkedin", profile.linkedin_url),
        ("portfolio", profile.portfolio_url),
    ]:
        if provider not in existing_providers:
            cleaned = (col_val or "").strip()
            db.add(
                Integration(
                    profile_id=profile.id,
                    provider=provider,
                    handle_or_url=cleaned,
                    authorized=bool(cleaned),
                )
            )
            added = True
    if added:
        db.commit()
        rows = db.query(Integration).filter(Integration.profile_id == profile.id).all()
    return [
        IntegrationItem(
            provider=r.provider,
            handle_or_url=r.handle_or_url or "",
            authorized=r.authorized,
            last_synced_at=r.last_synced_at,
        )
        for r in rows
    ]


@router.put("/integrations", response_model=List[IntegrationItem])
def update_integrations(
    payload: List[IntegrationItem],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    prev_contact = profile_contact_snapshot(profile)
    for item in payload:
        cleaned_url = (item.handle_or_url or "").strip()
        row = (
            db.query(Integration)
            .filter(Integration.profile_id == profile.id, Integration.provider == item.provider)
            .first()
        )
        if row:
            row.handle_or_url = cleaned_url
            row.authorized = item.authorized
            row.last_synced_at = datetime.now(timezone.utc) if item.authorized else None
        else:
            db.add(
                Integration(
                    profile_id=profile.id,
                    provider=item.provider,
                    handle_or_url=cleaned_url,
                    authorized=item.authorized,
                    last_synced_at=datetime.now(timezone.utc) if item.authorized else None,
                )
            )
        if item.provider == "linkedin":
            profile.linkedin_url = cleaned_url if item.authorized else ""
        elif item.provider == "github":
            profile.github_url = cleaned_url if item.authorized else ""
        elif item.provider == "portfolio":
            profile.portfolio_url = cleaned_url if item.authorized else ""
    db.flush()
    db.expire(profile, ["integrations"])
    sync_saved_resumes_contact(db, profile, prev_contact)
    log_activity(db, profile.id, "Integrations Updated", "Updated authorized platform connections")
    db.commit()
    invalidate_user_cache(current_user.id, profile.id)
    return list_integrations(current_user=current_user, db=db)
