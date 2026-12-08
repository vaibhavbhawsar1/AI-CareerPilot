from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


# ---------- Auth ----------
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=2, max_length=255)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr
    new_password: Optional[str] = Field(default=None, min_length=6, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    email: str
    full_name: str


# ---------- Profile ----------
class EducationItem(BaseModel):
    id: Optional[int] = None
    institution: str
    degree: str
    field_of_study: str = ""
    start_year: str = ""
    end_year: str = ""
    cgpa: Optional[float] = None


class SkillItem(BaseModel):
    name: str
    proficiency: str = "Intermediate"
    verified: bool = True


class ProjectItem(BaseModel):
    id: Optional[int] = None
    title: str
    description: str = ""
    tech_stack: List[str] = Field(default_factory=list)
    url: str = ""
    highlights: List[str] = Field(default_factory=list)


class ExperienceItem(BaseModel):
    id: Optional[int] = None
    company: str
    role: str
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    is_internship: bool = True
    description: str = ""
    highlights: List[str] = Field(default_factory=list)


class ProfileLinkItem(BaseModel):
    label: str
    url: str


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    headline: Optional[str] = None
    summary: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    other_links: Optional[List[ProfileLinkItem]] = None
    preferred_roles: Optional[List[str]] = None
    preferred_locations: Optional[List[str]] = None
    work_mode_preference: Optional[str] = None
    certifications: Optional[List[str]] = None
    achievements: Optional[List[str]] = None
    resume_filename: Optional[str] = None
    education: Optional[List[EducationItem]] = None
    skills: Optional[List[SkillItem]] = None
    projects: Optional[List[ProjectItem]] = None
    experiences: Optional[List[ExperienceItem]] = None


class CompletionChecklistItem(BaseModel):
    key: str
    label: str
    hint: str
    tab: str
    weight: int
    completed: bool


class ProfileResponse(BaseModel):
    id: int
    user_id: int
    full_name: str
    email: str
    phone: str
    location: str
    headline: str
    summary: str
    linkedin_url: str = ""
    github_url: str = ""
    portfolio_url: str = ""
    other_links: List[ProfileLinkItem] = Field(default_factory=list)
    preferred_roles: List[str]
    preferred_locations: List[str]
    work_mode_preference: str
    certifications: List[str]
    achievements: List[str]
    resume_filename: str
    education: List[EducationItem]
    skills: List[SkillItem]
    projects: List[ProjectItem]
    experiences: List[ExperienceItem]
    completion_percent: int
    completion_checklist: List[CompletionChecklistItem] = Field(default_factory=list)


class ParsedResumePreview(BaseModel):
    filename: str
    extracted_name: str
    extracted_email: str
    extracted_phone: str
    extracted_location: str = ""
    extracted_headline: str = ""
    extracted_summary: str = ""
    extracted_linkedin: str = ""
    extracted_github: str = ""
    extracted_portfolio: str = ""
    extracted_other_links: List[ProfileLinkItem] = Field(default_factory=list)
    education: List[EducationItem]
    skills: List[str]
    projects: List[ProjectItem]
    experiences: List[ExperienceItem]
    certifications: List[str]
    achievements: List[str] = Field(default_factory=list)
    raw_text_preview: str


# ---------- Jobs & Matching ----------
class JobRequirementsOut(BaseModel):
    required_skills: List[str]
    preferred_skills: List[str]
    soft_skills: List[str]
    min_cgpa: Optional[float] = None
    education_requirement: str
    experience_requirement: str


class JobMatchSummary(BaseModel):
    overall_score: float
    skill_coverage_k: float
    semantic_similarity_s: float
    project_relevance_p: float
    eligibility_e: float
    matching_skills: List[str]
    missing_skills: List[str]
    why_matches: List[str]
    disclaimer: str = "Illustrative AI compatibility estimate, not a hiring probability."


class JobOut(BaseModel):
    id: int
    external_id: str
    source: str
    title: str
    company: str
    location: str
    work_mode: str
    job_type: str
    experience_level: str
    salary_or_stipend: str
    description: str
    original_url: str
    posted_at: datetime
    requirements: Optional[JobRequirementsOut] = None
    match: Optional[JobMatchSummary] = None
    is_saved: bool = False
    application_status: Optional[str] = None
    application_id: Optional[int] = None


class JobIngestRequest(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    company: str = Field(min_length=1, max_length=255)
    location: str = "Remote"
    work_mode: str = "Remote"
    job_type: str = "Internship"
    experience_level: str = "Fresher"
    salary_or_stipend: str = "Competitive"
    description: str = Field(min_length=20)
    original_url: str = "https://careers.example.com"
    source: str = "User-Provided JD"


# ---------- Resume Studio & ATS ----------
class ResumeGenerateRequest(BaseModel):
    job_id: Optional[int] = None
    title: Optional[str] = None
    template: str = "modern-clean"


class ResumeUpdateRequest(BaseModel):
    title: Optional[str] = None
    template: Optional[str] = None
    content_json: Dict[str, Any]


class ResumeOut(BaseModel):
    id: int
    profile_id: int
    job_id: Optional[int]
    job_title: Optional[str] = None
    company: Optional[str] = None
    title: str
    template: str
    version: int
    content_json: Dict[str, Any]
    is_uploaded: bool
    created_at: datetime
    updated_at: datetime


class ATSAnalyzeRequest(BaseModel):
    job_id: Optional[int] = None


class ATSAnalysisOut(BaseModel):
    id: int
    resume_id: int
    job_id: Optional[int]
    overall_score: int
    keyword_coverage: int
    section_structure: str
    contact_info_status: str
    formatting_status: str
    readability_status: str
    matched_keywords: List[str]
    missing_keywords: List[str]
    recommendations: List[str]
    disclaimer: str = "Estimated ATS compatibility check, not a guarantee of passing an employer's ATS."
    analyzed_at: datetime


# ---------- Skill Gap Coach ----------
class LearningResourceOut(BaseModel):
    id: int
    skill_name: str
    title: str
    provider: str
    url: str
    resource_type: str
    is_free: bool
    description: str


class SkillGapItem(BaseModel):
    skill: str
    status: str  # "Missing" or "Matched"
    message: str
    resources: List[LearningResourceOut] = Field(default_factory=list)


class SkillGapReportOut(BaseModel):
    job_id: int
    job_title: str
    company: str
    required_skills: List[str]
    matched_skills: List[str]
    missing_skills: List[str]
    items: List[SkillGapItem]


# ---------- Applications ----------
class ApplicationCreate(BaseModel):
    job_id: int
    resume_id: Optional[int] = None
    status: str = "Saved"
    notes: str = ""
    applied_date: str = ""
    original_url: Optional[str] = None


class ApplicationPatch(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    applied_date: Optional[str] = None
    resume_id: Optional[int] = None


class ApplicationOut(BaseModel):
    id: int
    job_id: int
    job_title: str
    company: str
    location: str
    work_mode: str
    job_type: str
    resume_id: Optional[int]
    status: str
    notes: str
    applied_date: str
    original_url: str
    match_score: Optional[float] = None
    updated_at: datetime


# ---------- Integrations & Dashboard ----------
class IntegrationItem(BaseModel):
    provider: str
    handle_or_url: str
    authorized: bool
    last_synced_at: Optional[datetime] = None


class ActivityOut(BaseModel):
    id: int
    action: str
    detail: str
    created_at: datetime


class DashboardOut(BaseModel):
    profile_completion: int
    completion_checklist: List[CompletionChecklistItem] = Field(default_factory=list)
    average_match_score: float
    saved_jobs_count: int
    applications_count: int
    stage_counts: Dict[str, int]
    top_recommendations: List[JobOut]
    recent_activity: List[ActivityOut]
