from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    profile = relationship("CandidateProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")


class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    full_name = Column(String(255), nullable=False, default="")
    email = Column(String(255), nullable=False, default="")
    phone = Column(String(50), default="")
    location = Column(String(255), default="")
    headline = Column(String(255), default="")
    summary = Column(Text, default="")
    linkedin_url = Column(String(500), default="")
    github_url = Column(String(500), default="")
    portfolio_url = Column(String(500), default="")
    other_links = Column(JSON, default=list)
    preferred_roles = Column(JSON, default=list)
    preferred_locations = Column(JSON, default=list)
    work_mode_preference = Column(String(50), default="Any")  # Remote, Hybrid, Onsite, Any
    certifications = Column(JSON, default=list)
    achievements = Column(JSON, default=list)
    resume_filename = Column(String(255), default="")
    parsed_resume_raw = Column(Text, default="")
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="profile")
    education_items = relationship("Education", back_populates="profile", cascade="all, delete-orphan")
    candidate_skills = relationship("CandidateSkill", back_populates="profile", cascade="all, delete-orphan")
    projects = relationship("Project", back_populates="profile", cascade="all, delete-orphan")
    experiences = relationship("Experience", back_populates="profile", cascade="all, delete-orphan")
    job_matches = relationship("JobMatch", back_populates="profile", cascade="all, delete-orphan")
    resumes = relationship("Resume", back_populates="profile", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="profile", cascade="all, delete-orphan")
    integrations = relationship("Integration", back_populates="profile", cascade="all, delete-orphan")
    activity_logs = relationship("ActivityLog", back_populates="profile", cascade="all, delete-orphan")


class Education(Base):
    __tablename__ = "education"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False)
    institution = Column(String(255), nullable=False)
    degree = Column(String(255), nullable=False)
    field_of_study = Column(String(255), default="")
    start_year = Column(String(20), default="")
    end_year = Column(String(20), default="")
    cgpa = Column(Float, nullable=True)

    profile = relationship("CandidateProfile", back_populates="education_items")


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False)
    normalized_name = Column(String(120), unique=True, index=True, nullable=False)
    category = Column(String(80), default="Technical")

    candidate_links = relationship("CandidateSkill", back_populates="skill", cascade="all, delete-orphan")


class CandidateSkill(Base):
    __tablename__ = "candidate_skills"
    __table_args__ = (UniqueConstraint("profile_id", "skill_id", name="uq_profile_skill"),)

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False)
    skill_id = Column(Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False)
    proficiency = Column(String(40), default="Intermediate")
    verified = Column(Boolean, default=True)

    profile = relationship("CandidateProfile", back_populates="candidate_skills")
    skill = relationship("Skill", back_populates="candidate_links")


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    tech_stack = Column(JSON, default=list)
    url = Column(String(500), default="")
    highlights = Column(JSON, default=list)

    profile = relationship("CandidateProfile", back_populates="projects")


class Experience(Base):
    __tablename__ = "experiences"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False)
    company = Column(String(255), nullable=False)
    role = Column(String(255), nullable=False)
    location = Column(String(255), default="")
    start_date = Column(String(50), default="")
    end_date = Column(String(50), default="")
    is_internship = Column(Boolean, default=True)
    description = Column(Text, default="")
    highlights = Column(JSON, default=list)

    profile = relationship("CandidateProfile", back_populates="experiences")


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String(255), unique=True, index=True, nullable=False)
    source = Column(String(100), nullable=False, default="Curated Dataset")
    title = Column(String(255), nullable=False, index=True)
    company = Column(String(255), nullable=False)
    location = Column(String(255), nullable=False)
    work_mode = Column(String(50), default="Remote")  # Remote, Hybrid, Onsite
    job_type = Column(String(50), default="Internship")  # Internship, Full-Time
    experience_level = Column(String(80), default="Fresher")
    salary_or_stipend = Column(String(120), default="")
    description = Column(Text, nullable=False)
    original_url = Column(String(500), nullable=False)
    posted_at = Column(DateTime(timezone=True), default=utcnow)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    requirements = relationship("JobRequirement", back_populates="job", uselist=False, cascade="all, delete-orphan")
    matches = relationship("JobMatch", back_populates="job", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="job", cascade="all, delete-orphan")


class JobRequirement(Base):
    __tablename__ = "job_requirements"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), unique=True, nullable=False)
    required_skills = Column(JSON, default=list)
    preferred_skills = Column(JSON, default=list)
    soft_skills = Column(JSON, default=list)
    min_cgpa = Column(Float, nullable=True)
    education_requirement = Column(String(255), default="Bachelor's degree")
    experience_requirement = Column(String(120), default="Fresher / 0-1 years")

    job = relationship("Job", back_populates="requirements")


class JobMatch(Base):
    __tablename__ = "job_matches"
    __table_args__ = (UniqueConstraint("profile_id", "job_id", name="uq_profile_job_match"),)

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    overall_score = Column(Float, nullable=False)
    skill_coverage_k = Column(Float, nullable=False)
    semantic_similarity_s = Column(Float, nullable=False)
    project_relevance_p = Column(Float, nullable=False)
    eligibility_e = Column(Float, nullable=False)
    matching_skills = Column(JSON, default=list)
    missing_skills = Column(JSON, default=list)
    why_matches = Column(JSON, default=list)
    calculated_at = Column(DateTime(timezone=True), default=utcnow)

    profile = relationship("CandidateProfile", back_populates="job_matches")
    job = relationship("Job", back_populates="matches")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    template = Column(String(80), default="modern-clean")
    version = Column(Integer, default=1)
    content_json = Column(JSON, nullable=False)
    is_uploaded = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    profile = relationship("CandidateProfile", back_populates="resumes")
    job = relationship("Job")
    analyses = relationship("ResumeAnalysis", back_populates="resume", cascade="all, delete-orphan")


class ResumeAnalysis(Base):
    __tablename__ = "resume_analyses"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True)
    overall_score = Column(Integer, nullable=False)
    keyword_coverage = Column(Integer, nullable=False)
    section_structure = Column(String(50), nullable=False)
    contact_info_status = Column(String(50), nullable=False)
    formatting_status = Column(String(50), nullable=False)
    readability_status = Column(String(50), nullable=False)
    matched_keywords = Column(JSON, default=list)
    missing_keywords = Column(JSON, default=list)
    recommendations = Column(JSON, default=list)
    analyzed_at = Column(DateTime(timezone=True), default=utcnow)

    resume = relationship("Resume", back_populates="analyses")
    job = relationship("Job")


class LearningResource(Base):
    __tablename__ = "learning_resources"

    id = Column(Integer, primary_key=True, index=True)
    skill_name = Column(String(120), nullable=False)
    normalized_skill = Column(String(120), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    provider = Column(String(120), nullable=False)
    url = Column(String(500), nullable=False)
    resource_type = Column(String(60), default="Course / Docs")
    is_free = Column(Boolean, default=True)
    description = Column(Text, default="")


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("profile_id", "job_id", name="uq_profile_job_application"),)

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(40), default="Saved", nullable=False)  # Saved, Applied, Interview, Rejected
    notes = Column(Text, default="")
    applied_date = Column(String(40), default="")
    original_url = Column(String(500), default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    profile = relationship("CandidateProfile", back_populates="applications")
    job = relationship("Job", back_populates="applications")
    resume = relationship("Resume")


class Integration(Base):
    __tablename__ = "integrations"
    __table_args__ = (UniqueConstraint("profile_id", "provider", name="uq_profile_provider"),)

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False)
    provider = Column(String(60), nullable=False)  # github, linkedin, portfolio
    handle_or_url = Column(String(500), default="")
    authorized = Column(Boolean, default=False)
    last_synced_at = Column(DateTime(timezone=True), nullable=True)

    profile = relationship("CandidateProfile", back_populates="integrations")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False)
    action = Column(String(120), nullable=False)
    detail = Column(String(500), default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    profile = relationship("CandidateProfile", back_populates="activity_logs")
