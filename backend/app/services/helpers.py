import copy
import re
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


_SECTION_NOISE_TITLES = {
    "certifications",
    "certificates",
    "extra curricular activities",
    "extracurricular activities",
    "co-curricular activities",
    "achievements",
    "activities",
    "leadership",
    "education",
    "skills",
    "technical skills",
    "projects",
    "experience",
    "professional summary",
    "summary",
}


def _looks_like_corrupted_project(proj: Dict[str, Any], profile: CandidateProfile) -> bool:
    title = (proj.get("title") or "").strip()
    low = re.sub(r"[:\-_|]+", "", title).strip().lower()
    bullets = proj.get("highlights") or ([proj["description"]] if proj.get("description") else [])
    if not title or low in _SECTION_NOISE_TITLES:
        return True
    cert_lows = {(c or "").strip().lower() for c in (profile.certifications or [])}
    ach_lows = {(a or "").strip().lower() for a in (profile.achievements or [])}
    if title.lower() in cert_lows or title.lower() in ach_lows:
        return True
    if not bullets and ("certif" in low or "certified in" in low):
        return True
    if not bullets and (title[0].islower() or (len(title.split()) <= 2 and title.endswith("."))):
        return True
    return False


def hydrate_resume_content(content_json: Dict[str, Any], profile: CandidateProfile | None) -> Dict[str, Any]:
    """Fill missing contact/link fields and heal mixed/stale projects & certifications from verified profile."""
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

    raw_projects = content.get("projects") or []
    corrupted = any(_looks_like_corrupted_project(p, profile) for p in raw_projects if isinstance(p, dict))
    if corrupted:
        if profile.projects:
            content["projects"] = [
                {
                    "id": p.id,
                    "title": p.title,
                    "description": p.description,
                    "tech_stack": p.tech_stack or [],
                    "url": p.url,
                    "highlights": p.highlights or [],
                }
                for p in profile.projects
                if (p.title or "").strip()
            ]
        else:
            content["projects"] = [
                p for p in raw_projects
                if isinstance(p, dict) and not _looks_like_corrupted_project(p, profile)
            ]

    cleaned_certs = [
        c.strip()
        for c in (content.get("certifications") or [])
        if isinstance(c, str) and c.strip() and c.strip().lower() not in _SECTION_NOISE_TITLES
    ]
    if not cleaned_certs and profile.certifications:
        cleaned_certs = [c.strip() for c in profile.certifications if isinstance(c, str) and c.strip()]
    content["certifications"] = cleaned_certs

    cleaned_ach = [
        a.strip()
        for a in (content.get("achievements") or [])
        if isinstance(a, str) and a.strip() and a.strip().lower() not in _SECTION_NOISE_TITLES
    ]
    if not cleaned_ach and profile.achievements:
        cleaned_ach = [a.strip() for a in profile.achievements if isinstance(a, str) and a.strip()]
    content["achievements"] = cleaned_ach

    return content


def sync_saved_resumes_contact(
    db: Session,
    profile: CandidateProfile,
    previous_contact: Dict[str, Any] | None = None,
    previous_sections: Dict[str, Any] | None = None,
) -> int:
    """Propagate updated profile contact details, links, and corrected sections to saved resumes."""
    snap = profile_contact_snapshot(profile)
    prev = previous_contact or {}
    prev_sec = previous_sections or {}
    updated_count = 0
    resumes = db.query(Resume).filter(Resume.profile_id == profile.id).all()
    verified_projects = [
        {
            "id": p.id,
            "title": p.title,
            "description": p.description,
            "tech_stack": p.tech_stack or [],
            "url": p.url,
            "highlights": p.highlights or [],
        }
        for p in (profile.projects or [])
    ]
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

        # Heal or sync projects, certifications, and achievements when empty, corrupted, or matching prior snapshot
        cur_certs = content.get("certifications") or []
        new_certs = list(profile.certifications or [])
        old_certs = prev_sec.get("certifications")
        if (not cur_certs and new_certs) or (old_certs is not None and cur_certs == old_certs and cur_certs != new_certs):
            content["certifications"] = new_certs
            changed = True

        cur_ach = content.get("achievements") or []
        new_ach = list(profile.achievements or [])
        old_ach = prev_sec.get("achievements")
        if (not cur_ach and new_ach) or (old_ach is not None and cur_ach == old_ach and cur_ach != new_ach):
            content["achievements"] = new_ach
            changed = True

        cur_projects = content.get("projects") or []
        has_corrupted_proj = any(
            isinstance(p, dict) and _looks_like_corrupted_project(p, profile) for p in cur_projects
        )
        old_proj_titles = prev_sec.get("project_titles")
        cur_proj_titles = [p.get("title") for p in cur_projects if isinstance(p, dict)]
        if verified_projects and (
            has_corrupted_proj
            or (not cur_projects)
            or (old_proj_titles is not None and cur_proj_titles == old_proj_titles and cur_proj_titles != [p["title"] for p in verified_projects])
        ):
            content["projects"] = copy.deepcopy(verified_projects)
            changed = True

        if changed:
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


def has_candidate_matching_data(profile: CandidateProfile | None) -> bool:
    """Return True only if the candidate provided skills, projects, experiences, preferred roles, headline, or summary."""
    if not profile:
        return False
    return bool(
        (profile.candidate_skills or [])
        or (profile.projects or [])
        or (profile.experiences or [])
        or (profile.preferred_roles or [])
        or (profile.summary or "").strip()
        or (profile.headline or "").strip()
    )


def job_has_required_skills(job: Job) -> bool:
    """Return True only when a job listing specifies at least one required skill."""
    req = job.requirements
    return bool(req and len(req.required_skills or []) > 0)


def is_job_recommended_for_profile(job_out: JobOut, profile: CandidateProfile | None) -> bool:
    """Only suggest skill-requiring jobs aligned with the candidate's entered profile data."""
    if not profile or not has_candidate_matching_data(profile):
        return False
    if not job_out.requirements or not (job_out.requirements.required_skills or []):
        return False
    m = job_out.match
    if not m or m.overall_score <= 0.0:
        return False
    if len(m.matching_skills or []) >= 1:
        return True
    preferred_roles = [r.strip().lower() for r in (profile.preferred_roles or []) if r and r.strip()]
    title_low = (job_out.title or "").lower()
    if any(role in title_low or title_low in role for role in preferred_roles):
        return True
    return bool(
        (m.semantic_similarity_s >= 28.0 or m.project_relevance_p >= 30.0)
        and m.overall_score >= 25.0
    )
