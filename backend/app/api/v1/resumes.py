from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Job, Resume, ResumeAnalysis, User
from app.schemas.schemas import (
    ATSAnalysisOut,
    ATSAnalyzeRequest,
    ResumeGenerateRequest,
    ResumeOut,
    ResumeUpdateRequest,
)
from app.services.ats_analyzer import analyze_resume_ats
from app.services.helpers import job_to_dict, log_activity, profile_to_dict
from app.services.resume_studio import (
    export_resume_docx,
    export_resume_latex,
    export_resume_pdf,
    generate_tailored_resume_content,
)

router = APIRouter(prefix="/resumes", tags=["Resume Studio & ATS Analyzer"])


def _serialize_resume(r: Resume) -> ResumeOut:
    return ResumeOut(
        id=r.id,
        profile_id=r.profile_id,
        job_id=r.job_id,
        job_title=r.job.title if r.job else None,
        company=r.job.company if r.job else None,
        title=r.title,
        template=r.template,
        version=r.version,
        content_json=r.content_json,
        is_uploaded=r.is_uploaded,
        created_at=r.created_at,
        updated_at=r.updated_at,
    )


def _get_owned_resume(db: Session, user: User, resume_id: int) -> Resume:
    if not user.profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.profile_id == user.profile.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume


@router.get("", response_model=List[ResumeOut])
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.profile:
        return []
    resumes = (
        db.query(Resume)
        .filter(Resume.profile_id == current_user.profile.id)
        .order_by(Resume.updated_at.desc())
        .all()
    )
    return [_serialize_resume(r) for r in resumes]


@router.post("/generate", response_model=ResumeOut, status_code=201)
def generate_resume(
    payload: ResumeGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=400, detail="Please complete your candidate profile first.")

    job = None
    if payload.job_id is not None:
        job = db.query(Job).filter(Job.id == payload.job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Selected job not found.")

    existing_count = db.query(Resume).filter(Resume.profile_id == profile.id, Resume.job_id == payload.job_id).count()
    version = existing_count + 1
    title = payload.title or (
        f"{job.title} ({job.company}) — v{version}" if job else f"General Resume — v{version}"
    )

    content = generate_tailored_resume_content(
        profile_to_dict(profile),
        job_to_dict(job) if job else None,
    )

    resume = Resume(
        profile_id=profile.id,
        job_id=payload.job_id,
        title=title,
        template=payload.template or "modern-clean",
        version=version,
        content_json=content,
        is_uploaded=False,
    )
    db.add(resume)
    log_activity(db, profile.id, "Resume Generated", f"Created tailored resume: {title}")
    db.commit()
    db.refresh(resume)
    return _serialize_resume(resume)


@router.put("/{resume_id}", response_model=ResumeOut)
def update_resume(
    resume_id: int,
    payload: ResumeUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = _get_owned_resume(db, current_user, resume_id)
    if payload.title is not None:
        resume.title = payload.title
    if payload.template is not None:
        resume.template = payload.template
    resume.content_json = payload.content_json
    log_activity(db, current_user.profile.id, "Resume Edited", f"Updated {resume.title}")
    db.commit()
    db.refresh(resume)
    return _serialize_resume(resume)


@router.delete("/{resume_id}", status_code=204)
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = _get_owned_resume(db, current_user, resume_id)
    db.delete(resume)
    db.commit()


@router.get("/{resume_id}/latex")
def get_resume_latex(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = _get_owned_resume(db, current_user, resume_id)
    return {"latex": export_resume_latex(resume.content_json), "title": resume.title}


@router.get("/{resume_id}/export")
def export_resume(
    resume_id: int,
    format: str = Query(default="pdf", pattern="^(pdf|docx|tex)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = _get_owned_resume(db, current_user, resume_id)
    safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in resume.title)[:60]
    if format == "tex":
        tex = export_resume_latex(resume.content_json)
        return Response(
            content=tex.encode("utf-8"),
            media_type="application/x-tex",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}.tex"'},
        )
    if format == "docx":
        data = export_resume_docx(resume.content_json, resume.template)
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}.docx"'},
        )
    data = export_resume_pdf(resume.content_json, resume.template)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.pdf"'},
    )


@router.post("/{resume_id}/analyze", response_model=ATSAnalysisOut)
def analyze_resume(
    resume_id: int,
    payload: ATSAnalyzeRequest = ATSAnalyzeRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = _get_owned_resume(db, current_user, resume_id)
    target_job_id = payload.job_id if payload.job_id is not None else resume.job_id
    job = db.query(Job).filter(Job.id == target_job_id).first() if target_job_id else None

    result = analyze_resume_ats(resume.content_json, job_to_dict(job) if job else None)
    analysis = ResumeAnalysis(
        resume_id=resume.id,
        job_id=job.id if job else None,
        **result,
    )
    db.add(analysis)
    log_activity(db, current_user.profile.id, "ATS Analyzed", f"ATS score {result['overall_score']}/100 for {resume.title}")
    db.commit()
    db.refresh(analysis)

    return ATSAnalysisOut(
        id=analysis.id,
        resume_id=analysis.resume_id,
        job_id=analysis.job_id,
        overall_score=analysis.overall_score,
        keyword_coverage=analysis.keyword_coverage,
        section_structure=analysis.section_structure,
        contact_info_status=analysis.contact_info_status,
        formatting_status=analysis.formatting_status,
        readability_status=analysis.readability_status,
        matched_keywords=analysis.matched_keywords or [],
        missing_keywords=analysis.missing_keywords or [],
        recommendations=analysis.recommendations or [],
        analyzed_at=analysis.analyzed_at,
    )


@router.get("/{resume_id}/analyses", response_model=List[ATSAnalysisOut])
def list_resume_analyses(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = _get_owned_resume(db, current_user, resume_id)
    rows = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.resume_id == resume.id)
        .order_by(ResumeAnalysis.analyzed_at.desc())
        .all()
    )
    return [
        ATSAnalysisOut(
            id=a.id,
            resume_id=a.resume_id,
            job_id=a.job_id,
            overall_score=a.overall_score,
            keyword_coverage=a.keyword_coverage,
            section_structure=a.section_structure,
            contact_info_status=a.contact_info_status,
            formatting_status=a.formatting_status,
            readability_status=a.readability_status,
            matched_keywords=a.matched_keywords or [],
            missing_keywords=a.missing_keywords or [],
            recommendations=a.recommendations or [],
            analyzed_at=a.analyzed_at,
        )
        for a in rows
    ]
