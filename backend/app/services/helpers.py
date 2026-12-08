import copy
from typing import Any, Dict, List
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.models.models import ActivityLog, CandidateProfile, Job, JobMatch, Resume
from app.schemas.schemas import (
    CompletionChecklistItem,
    EducationItem,
    ExperienceItem,
    JobMatchSummary,
    JobOut,
    JobRequirementsOut,
    ProfileResponse,
    ProjectItem,
    SkillItem,
)
from app.services.matching_engine import compute_job_match


def log_activity(db: Session, profile_id: int, action: str, detail: str = "") -> None:
    db.add(ActivityLog(profile_id=profile_id, action=action, detail=detail))
    db.flush()


def _resolve_profile_links(profile: CandidateProfile) -> Dict[str, Any]:
    """Resolve LinkedIn, GitHub, Portfolio, and custom links consistently across all modules."""
    authorized_links = {
        integ.provider: (integ.handle_or_url or "").strip()
        for integ in (profile.integrations or [])
        if integ.authorized and (integ.handle_or_url or "").strip()
    }
    raw_other = profile.other_links or []
    other_links = [
        {"label": (item.get("label") or "").strip(), "url": (item.get("url") or "").strip()}
        for item in raw_other
        if isinstance(item, dict) and (item.get("label") or "").strip() and (item.get("url") or "").strip()
    ]
    return {
        "linkedin": (profile.linkedin_url or "").strip() or authorized_links.get("linkedin", ""),
        "github": (profile.github_url or "").strip() or authorized_links.get("github", ""),
        "portfolio": (profile.portfolio_url or "").strip() or authorized_links.get("portfolio", ""),
        "other_links": other_links,
    }


def profile_contact_snapshot(profile: CandidateProfile) -> Dict[str, Any]:
    links = _resolve_profile_links(profile)
    return {
        "full_name": (profile.full_name or "").strip(),
        "email": (profile.email or "").strip(),
        "phone": (profile.phone or "").strip(),
        "location": (profile.location or "").strip(),
        "headline": (profile.headline or "").strip(),
        "linkedin": links["linkedin"],
        "github": links["github"],
        "portfolio": links["portfolio"],
        "other_links": links["other_links"],
    }


def hydrate_resume_content(content_json: Dict[str, Any], profile: CandidateProfile | None) -> Dict[str, Any]:
    """Fill missing contact/link fields on a stored resume from the user's verified profile."""
    content = copy.deepcopy(content_json or {})
    if not profile:
        return content
    snap = profile_contact_snapshot(profile)
    contact = dict(content.get("contact") or {})
    for field in ("full_name", "email", "phone", "location", "headline", "linkedin", "github", "portfolio"):
        if not str(contact.get(field) or "").strip() and snap[field]:
            contact[field] = snap[field]
    if not (contact.get("other_links") or []) and snap["other_links"]:
        contact["other_links"] = copy.deepcopy(snap["other_links"])
    content["contact"] = contact
    return content


def sync_saved_resumes_contact(
    db: Session,
    profile: CandidateProfile,
    previous_contact: Dict[str, Any] | None = None,
) -> int:
    """Propagate updated profile contact details & links to saved resumes unless manually customized."""
    snap = profile_contact_snapshot(profile)
    prev = previous_contact or {}
    updated_count = 0
    resumes = db.query(Resume).filter(Resume.profile_id == profile.id).all()
    for resume in resumes:
        content = copy.deepcopy(resume.content_json or {})
        contact = dict(content.get("contact") or {})
        changed = False
        for field in ("full_name", "email", "phone", "location", "headline", "linkedin", "github", "portfolio"):
            cur_val = str(contact.get(field) or "").strip()
            new_val = snap[field]
            old_val = str(prev.get(field) or "").strip()
            if (not cur_val and new_val) or (old_val and cur_val == old_val and cur_val != new_val):
                contact[field] = new_val
                changed = True
        cur_other = contact.get("other_links") or []
        prev_other = prev.get("other_links") or []
        if (not cur_other and snap["other_links"]) or (prev_other and cur_other == prev_other and cur_other != snap["other_links"]):
            contact["other_links"] = copy.deepcopy(snap["other_links"])
            changed = True
        if changed:
            content["contact"] = contact
            resume.content_json = content
            flag_modified(resume, "content_json")
            updated_count += 1
    return updated_count


def profile_to_dict(profile: CandidateProfile) -> Dict[str, Any]:
    links = _resolve_profile_links(profile)
    return {
        "full_name": profile.full_name,
        "email": profile.email,
        "phone": profile.phone,
        "location": profile.location,
        "headline": profile.headline,
        "summary": profile.summary,
        "links": links,
        "preferred_roles": profile.preferred_roles or [],
        "preferred_locations": profile.preferred_locations or [],
        "work_mode_preference": profile.work_mode_preference or "Any",
        "certifications": profile.certifications or [],
        "achievements": profile.achievements or [],
        "education": [
            {
                "id": e.id,
                "institution": e.institution,
                "degree": e.degree,
                "field_of_study": e.field_of_study,
                "start_year": e.start_year,
                "end_year": e.end_year,
                "cgpa": e.cgpa,
            }
            for e in profile.education_items
        ],
        "skills": [cs.skill.name for cs in profile.candidate_skills if cs.skill],
        "projects": [
            {
                "id": p.id,
                "title": p.title,
                "description": p.description,
                "tech_stack": p.tech_stack or [],
                "url": p.url,
                "highlights": p.highlights or [],
            }
            for p in profile.projects
        ],
        "experiences": [
            {
                "id": ex.id,
                "company": ex.company,
                "role": ex.role,
                "location": ex.location,
                "start_date": ex.start_date,
                "end_date": ex.end_date,
                "is_internship": ex.is_internship,
                "description": ex.description,
                "highlights": ex.highlights or [],
            }
            for ex in profile.experiences
        ],
    }


def get_completion_checklist(profile: CandidateProfile) -> List[CompletionChecklistItem]:
    items_spec = [
        ("full_name", "Full Name", "Add your full name in Personal Details.", "personal", bool((profile.full_name or "").strip())),
        ("email", "Email Address", "Add your primary email in Personal Details.", "personal", bool((profile.email or "").strip())),
        ("phone", "Phone Number", "Add a contact phone number in Personal Details.", "personal", bool((profile.phone or "").strip())),
        ("location", "Location / City", "Add your city/location in Personal Details.", "personal", bool((profile.location or "").strip())),
        ("summary", "Professional Summary", "Write a 2–3 sentence summary in Personal Details.", "personal", bool((profile.summary or "").strip())),
        ("education", "Education & CGPA", "Add your college degree and CGPA in Education.", "education", len(profile.education_items) > 0),
        ("skills", "Technical Skills (3+)", "Verify at least 3 technical skills in the Skills tab.", "skills", len(profile.candidate_skills) >= 3),
        ("projects", "Projects (1+)", "Add at least 1 academic or personal project.", "projects", len(profile.projects) > 0),
        ("preferred_roles", "Preferred Job Roles", "Add target roles in Career Preferences.", "preferences", len(profile.preferred_roles or []) > 0),
        (
            "certifications_or_experience",
            "Certifications or Experience",
            "Add at least 1 certification or internship/work experience.",
            "certifications",
            len(profile.certifications or []) > 0 or len(profile.experiences) > 0,
        ),
    ]
    weight = 100 // len(items_spec)
    return [
        CompletionChecklistItem(
            key=key,
            label=label,
            hint=hint,
            tab=tab,
            weight=weight,
            completed=ok,
        )
        for key, label, hint, tab, ok in items_spec
    ]


def calculate_completion(profile: CandidateProfile) -> int:
    checklist = get_completion_checklist(profile)
    return int(round((sum(1 for item in checklist if item.completed) / len(checklist)) * 100))


def serialize_profile(profile: CandidateProfile) -> ProfileResponse:
    links = _resolve_profile_links(profile)
    return ProfileResponse(
        id=profile.id,
        user_id=profile.user_id,
        full_name=profile.full_name or "",
        email=profile.email or "",
        phone=profile.phone or "",
        location=profile.location or "",
        headline=profile.headline or "",
        summary=profile.summary or "",
        linkedin_url=links["linkedin"],
        github_url=links["github"],
        portfolio_url=links["portfolio"],
        other_links=links["other_links"],
        preferred_roles=profile.preferred_roles or [],
        preferred_locations=profile.preferred_locations or [],
        work_mode_preference=profile.work_mode_preference or "Any",
        certifications=profile.certifications or [],
        achievements=profile.achievements or [],
        resume_filename=profile.resume_filename or "",
        education=[
            EducationItem(
                id=e.id,
                institution=e.institution,
                degree=e.degree,
                field_of_study=e.field_of_study or "",
                start_year=e.start_year or "",
                end_year=e.end_year or "",
                cgpa=e.cgpa,
            )
            for e in profile.education_items
        ],
        skills=[
            SkillItem(
                name=cs.skill.name,
                proficiency=cs.proficiency,
                verified=cs.verified,
            )
            for cs in profile.candidate_skills
            if cs.skill
        ],
        projects=[
            ProjectItem(
                id=p.id,
                title=p.title,
                description=p.description or "",
                tech_stack=p.tech_stack or [],
                url=p.url or "",
                highlights=p.highlights or [],
            )
            for p in profile.projects
        ],
        experiences=[
            ExperienceItem(
                id=ex.id,
                company=ex.company,
                role=ex.role,
                location=ex.location or "",
                start_date=ex.start_date or "",
                end_date=ex.end_date or "",
                is_internship=ex.is_internship,
                description=ex.description or "",
                highlights=ex.highlights or [],
            )
            for ex in profile.experiences
        ],
        completion_percent=calculate_completion(profile),
        completion_checklist=get_completion_checklist(profile),
    )


def job_to_dict(job: Job) -> Dict[str, Any]:
    req = job.requirements
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "work_mode": job.work_mode,
        "job_type": job.job_type,
        "experience_level": job.experience_level,
        "description": job.description,
        "required_skills": (req.required_skills if req else []) or [],
        "preferred_skills": (req.preferred_skills if req else []) or [],
        "soft_skills": (req.soft_skills if req else []) or [],
        "min_cgpa": req.min_cgpa if req else None,
    }


def compute_and_store_match(db: Session, profile: CandidateProfile, job: Job) -> JobMatch:
    result = compute_job_match(profile_to_dict(profile), job_to_dict(job))
    existing = (
        db.query(JobMatch)
        .filter(JobMatch.profile_id == profile.id, JobMatch.job_id == job.id)
        .first()
    )
    if existing:
        existing.overall_score = result["overall_score"]
        existing.skill_coverage_k = result["skill_coverage_k"]
        existing.semantic_similarity_s = result["semantic_similarity_s"]
        existing.project_relevance_p = result["project_relevance_p"]
        existing.eligibility_e = result["eligibility_e"]
        existing.matching_skills = result["matching_skills"]
        existing.missing_skills = result["missing_skills"]
        existing.why_matches = result["why_matches"]
        match_obj = existing
    else:
        match_obj = JobMatch(
            profile_id=profile.id,
            job_id=job.id,
            **result,
        )
        db.add(match_obj)
    db.commit()
    db.refresh(match_obj)
    return match_obj


def serialize_job(
    job: Job,
    match_obj: JobMatch | None = None,
    app_status: str | None = None,
    app_id: int | None = None,
) -> JobOut:
    req = job.requirements
    req_out = (
        JobRequirementsOut(
            required_skills=req.required_skills or [],
            preferred_skills=req.preferred_skills or [],
            soft_skills=req.soft_skills or [],
            min_cgpa=req.min_cgpa,
            education_requirement=req.education_requirement or "Bachelor's degree",
            experience_requirement=req.experience_requirement or "Fresher",
        )
        if req
        else None
    )
    match_out = (
        JobMatchSummary(
            overall_score=match_obj.overall_score,
            skill_coverage_k=match_obj.skill_coverage_k,
            semantic_similarity_s=match_obj.semantic_similarity_s,
            project_relevance_p=match_obj.project_relevance_p,
            eligibility_e=match_obj.eligibility_e,
            matching_skills=match_obj.matching_skills or [],
            missing_skills=match_obj.missing_skills or [],
            why_matches=match_obj.why_matches or [],
        )
        if match_obj
        else None
    )
    return JobOut(
        id=job.id,
        external_id=job.external_id,
        source=job.source,
        title=job.title,
        company=job.company,
        location=job.location,
        work_mode=job.work_mode,
        job_type=job.job_type,
        experience_level=job.experience_level,
        salary_or_stipend=job.salary_or_stipend or "",
        description=job.description,
        original_url=job.original_url,
        posted_at=job.posted_at,
        requirements=req_out,
        match=match_out,
        is_saved=app_status is not None,
        application_status=app_status,
        application_id=app_id,
    )
