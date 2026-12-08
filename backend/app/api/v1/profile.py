from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.redis_client import invalidate_user_cache
from app.core.security import get_current_user
from app.models.models import (
    ActivityLog,
    Application,
    CandidateProfile,
    CandidateSkill,
    Education,
    Experience,
    Integration,
    JobMatch,
    Project,
    Resume,
    ResumeAnalysis,
    User,
)
from app.schemas.schemas import ParsedResumePreview, ProfileResponse, ProfileUpdate
from app.services.helpers import (
    log_activity,
    profile_contact_snapshot,
    serialize_profile,
    sync_saved_resumes_contact,
)
from app.services.resume_parser import (
    extract_docx_links,
    extract_pdf_links,
    extract_text_from_file,
    parse_resume_text,
)
from app.services.seed_data import get_or_create_skill

router = APIRouter(prefix="/profile", tags=["Candidate Profile"])


def _get_or_create_profile(db: Session, user: User) -> CandidateProfile:
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == user.id).first()
    if not profile:
        profile = CandidateProfile(
            user_id=user.id,
            full_name=user.full_name,
            email=user.email,
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.get("", response_model=ProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_or_create_profile(db, current_user)
    prev_contact = profile_contact_snapshot(profile)
    prev_sections = {
        "certifications": list(profile.certifications or []),
        "achievements": list(profile.achievements or []),
        "project_titles": [p.title for p in (profile.projects or [])],
    }
    return serialize_profile(profile)


@router.put("", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_or_create_profile(db, current_user)
    prev_contact = profile_contact_snapshot(profile)
    prev_sections = {
        "certifications": list(profile.certifications or []),
        "achievements": list(profile.achievements or []),
        "project_titles": [p.title for p in (profile.projects or [])],
    }

    simple_fields = [
        "full_name",
        "email",
        "phone",
        "location",
        "headline",
        "summary",
        "linkedin_url",
        "github_url",
        "portfolio_url",
        "preferred_roles",
        "preferred_locations",
        "work_mode_preference",
        "certifications",
        "achievements",
        "resume_filename",
    ]
    for field in simple_fields:
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)

    if payload.other_links is not None:
        profile.other_links = [
            {"label": item.label.strip(), "url": item.url.strip()}
            for item in payload.other_links
            if item.label.strip() and item.url.strip()
        ]

    # Keep authorized integrations in sync when profile links are updated
    for prov, field_name in [("linkedin", "linkedin_url"), ("github", "github_url"), ("portfolio", "portfolio_url")]:
        link_val = getattr(payload, field_name)
        if link_val is not None:
            integ = (
                db.query(Integration)
                .filter(Integration.profile_id == profile.id, Integration.provider == prov)
                .first()
            )
            cleaned_link = link_val.strip()
            if integ:
                integ.handle_or_url = cleaned_link
                if cleaned_link:
                    integ.authorized = True
            elif cleaned_link:
                db.add(
                    Integration(
                        profile_id=profile.id,
                        provider=prov,
                        handle_or_url=cleaned_link,
                        authorized=True,
                    )
                )

    if payload.full_name:
        current_user.full_name = payload.full_name

    if payload.education is not None:
        db.query(Education).filter(Education.profile_id == profile.id).delete()
        for edu in payload.education:
            db.add(
                Education(
                    profile_id=profile.id,
                    institution=edu.institution,
                    degree=edu.degree,
                    field_of_study=edu.field_of_study,
                    start_year=edu.start_year,
                    end_year=edu.end_year,
                    cgpa=edu.cgpa,
                )
            )

    if payload.skills is not None:
        db.query(CandidateSkill).filter(CandidateSkill.profile_id == profile.id).delete()
        seen_ids = set()
        for s_item in payload.skills:
            if not s_item.name.strip():
                continue
            skill = get_or_create_skill(db, s_item.name)
            if skill.id in seen_ids:
                continue
            seen_ids.add(skill.id)
            db.add(
                CandidateSkill(
                    profile_id=profile.id,
                    skill_id=skill.id,
                    proficiency=s_item.proficiency,
                    verified=s_item.verified,
                )
            )

    if payload.projects is not None:
        db.query(Project).filter(Project.profile_id == profile.id).delete()
        for proj in payload.projects:
            db.add(
                Project(
                    profile_id=profile.id,
                    title=proj.title,
                    description=proj.description,
                    tech_stack=proj.tech_stack,
                    url=proj.url,
                    highlights=proj.highlights,
                )
            )

    if payload.experiences is not None:
        db.query(Experience).filter(Experience.profile_id == profile.id).delete()
        for exp in payload.experiences:
            db.add(
                Experience(
                    profile_id=profile.id,
                    company=exp.company,
                    role=exp.role,
                    location=exp.location,
                    start_date=exp.start_date,
                    end_date=exp.end_date,
                    is_internship=exp.is_internship,
                    description=exp.description,
                    highlights=exp.highlights,
                )
            )

    # Invalidate cached job match scores so recommendations stay accurate after profile edits
    db.query(JobMatch).filter(JobMatch.profile_id == profile.id).delete()
    db.flush()
    db.expire(profile, ["integrations", "projects"])
    sync_saved_resumes_contact(db, profile, prev_contact, prev_sections)
    log_activity(db, profile.id, "Profile Updated", "Updated candidate profile & verified details")
    db.commit()
    db.refresh(profile)
    invalidate_user_cache(current_user.id, profile.id)
    return serialize_profile(profile)


@router.post("/upload-resume", response_model=ParsedResumePreview)
async def upload_and_parse_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filename = file.filename or "resume.pdf"
    if not filename.lower().endswith((".pdf", ".docx", ".txt")):
        raise HTTPException(status_code=400, detail="Unsupported file format. Please upload PDF, DOCX, or TXT.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    raw_text = extract_text_from_file(filename, content)
    if not raw_text:
        raise HTTPException(status_code=422, detail="Could not extract readable text from the uploaded resume.")

    lower_name = filename.lower()
    doc_links = (
        extract_pdf_links(content)
        if lower_name.endswith(".pdf")
        else (extract_docx_links(content) if lower_name.endswith(".docx") else [])
    )
    parsed = parse_resume_text(filename, raw_text, pdf_links=doc_links)
    return ParsedResumePreview(**parsed)


@router.delete("/reset", response_model=ProfileResponse)
def reset_profile_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Clear all saved profile data, generated resumes, matches, and applications for a fresh start."""
    profile = _get_or_create_profile(db, current_user)
    db.query(Education).filter(Education.profile_id == profile.id).delete()
    db.query(CandidateSkill).filter(CandidateSkill.profile_id == profile.id).delete()
    db.query(Project).filter(Project.profile_id == profile.id).delete()
    db.query(Experience).filter(Experience.profile_id == profile.id).delete()
    db.query(JobMatch).filter(JobMatch.profile_id == profile.id).delete()
    db.query(Application).filter(Application.profile_id == profile.id).delete()
    db.query(ActivityLog).filter(ActivityLog.profile_id == profile.id).delete()

    resume_ids = [r[0] for r in db.query(Resume.id).filter(Resume.profile_id == profile.id).all()]
    if resume_ids:
        db.query(ResumeAnalysis).filter(ResumeAnalysis.resume_id.in_(resume_ids)).delete(synchronize_session=False)
    db.query(Resume).filter(Resume.profile_id == profile.id).delete()

    for integ in db.query(Integration).filter(Integration.profile_id == profile.id).all():
        integ.handle_or_url = ""
        integ.authorized = False
        integ.last_synced_at = None

    profile.full_name = current_user.full_name
    profile.email = current_user.email
    profile.phone = ""
    profile.location = ""
    profile.headline = ""
    profile.summary = ""
    profile.linkedin_url = ""
    profile.github_url = ""
    profile.portfolio_url = ""
    profile.other_links = []
    profile.preferred_roles = []
    profile.preferred_locations = []
    profile.work_mode_preference = "Any"
    profile.certifications = []
    profile.achievements = []
    profile.resume_filename = ""
    profile.parsed_resume_raw = ""

    db.commit()
    db.refresh(profile)
    invalidate_user_cache(current_user.id, profile.id)
    return serialize_profile(profile)
