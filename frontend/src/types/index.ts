export interface EducationItem {
  id?: number;
  institution: string;
  degree: string;
  field_of_study: string;
  start_year: string;
  end_year: string;
  cgpa: number | null;
}

export interface SkillItem {
  name: string;
  proficiency: string;
  verified: boolean;
}

export interface ProjectItem {
  id?: number;
  title: string;
  description: string;
  tech_stack: string[];
  url: string;
  highlights: string[];
}

export interface ExperienceItem {
  id?: number;
  company: string;
  role: string;
  location: string;
  start_date: string;
  end_date: string;
  is_internship: boolean;
  description: string;
  highlights: string[];
}

export interface CompletionChecklistItem {
  key: string;
  label: string;
  hint: string;
  tab: 'personal' | 'education' | 'skills' | 'projects' | 'experience' | 'certifications' | 'preferences';
  weight: number;
  completed: boolean;
}

export interface ProfileLinkItem {
  label: string;
  url: string;
}

export interface CandidateProfile {
  id: number;
  user_id: number;
  full_name: string;
  email: string;
  phone: string;
  location: string;
  headline: string;
  summary: string;
  linkedin_url?: string;
  github_url?: string;
  portfolio_url?: string;
  other_links?: ProfileLinkItem[];
  preferred_roles: string[];
  preferred_locations: string[];
  work_mode_preference: string;
  certifications: string[];
  achievements: string[];
  resume_filename: string;
  education: EducationItem[];
  skills: SkillItem[];
  projects: ProjectItem[];
  experiences: ExperienceItem[];
  completion_percent: number;
  completion_checklist?: CompletionChecklistItem[];
}

export interface ParsedResumePreview {
  filename: string;
  extracted_name: string;
  extracted_email: string;
  extracted_phone: string;
  extracted_location: string;
  extracted_headline: string;
  extracted_summary: string;
  extracted_linkedin?: string;
  extracted_github?: string;
  extracted_portfolio?: string;
  extracted_other_links?: ProfileLinkItem[];
  education: EducationItem[];
  skills: string[];
  projects: ProjectItem[];
  experiences: ExperienceItem[];
  certifications: string[];
  achievements: string[];
  raw_text_preview: string;
}

export interface JobRequirements {
  required_skills: string[];
  preferred_skills: string[];
  soft_skills: string[];
  min_cgpa: number | null;
  education_requirement: string;
  experience_requirement: string;
}

export interface JobMatch {
  overall_score: number;
  skill_coverage_k: number;
  semantic_similarity_s: number;
  project_relevance_p: number;
  eligibility_e: number;
  matching_skills: string[];
  missing_skills: string[];
  why_matches: string[];
  disclaimer: string;
}

export interface Job {
  id: number;
  external_id: string;
  source: string;
  title: string;
  company: string;
  location: string;
  work_mode: string;
  job_type: string;
  experience_level: string;
  salary_or_stipend: string;
  description: string;
  original_url: string;
  posted_at: string;
  requirements: JobRequirements | null;
  match: JobMatch | null;
  is_saved: boolean;
  application_status: string | null;
  application_id?: number | null;
}

export interface ResumeContent {
  contact: {
    full_name: string;
    email: string;
    phone: string;
    location: string;
    headline?: string;
    github?: string;
    linkedin?: string;
    portfolio?: string;
    other_links?: ProfileLinkItem[];
  };
  summary: string;
  skills: string[];
  skill_groups?: Record<string, string[]>;
  highlighted_keywords?: string[];
  education: EducationItem[];
  experiences: ExperienceItem[];
  projects: ProjectItem[];
  certifications: string[];
  achievements: string[];
  factual_guarantee?: string;
}

export interface ResumeRecord {
  id: number;
  profile_id: number;
  job_id: number | null;
  job_title: string | null;
  company: string | null;
  title: string;
  template: string;
  version: number;
  content_json: ResumeContent;
  is_uploaded: boolean;
  created_at: string;
  updated_at: string;
}

export interface ATSAnalysis {
  id: number;
  resume_id: number;
  job_id: number | null;
  overall_score: number;
  keyword_coverage: number;
  section_structure: string;
  contact_info_status: string;
  formatting_status: string;
  readability_status: string;
  matched_keywords: string[];
  missing_keywords: string[];
  recommendations: string[];
  disclaimer: string;
  analyzed_at: string;
}

export interface LearningResource {
  id: number;
  skill_name: string;
  title: string;
  provider: string;
  url: string;
  resource_type: string;
  is_free: boolean;
  description: string;
}

export interface SkillGapItem {
  skill: string;
  status: 'Missing' | 'Matched';
  message: string;
  resources: LearningResource[];
}

export interface SkillGapReport {
  job_id: number;
  job_title: string;
  company: string;
  required_skills: string[];
  matched_skills: string[];
  missing_skills: string[];
  items: SkillGapItem[];
}

export interface ApplicationRecord {
  id: number;
  job_id: number;
  job_title: string;
  company: string;
  location: string;
  work_mode: string;
  job_type: string;
  resume_id: number | null;
  status: 'Saved' | 'Applied' | 'Interview' | 'Rejected';
  notes: string;
  applied_date: string;
  original_url: string;
  match_score: number | null;
  updated_at: string;
}

export interface IntegrationItem {
  provider: string;
  handle_or_url: string;
  authorized: boolean;
  last_synced_at: string | null;
}

export interface DashboardData {
  profile_completion: number;
  completion_checklist?: CompletionChecklistItem[];
  average_match_score: number;
  saved_jobs_count: number;
  applications_count: number;
  stage_counts: Record<string, number>;
  top_recommendations: Job[];
  recent_activity: {
    id: number;
    action: string;
    detail: string;
    created_at: string;
  }[];
}
