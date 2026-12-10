export type UserRole = "admin" | "recruiter" | "candidate";

export interface CandidateProfile {
  id: string;
  user_id: string;
  phone?: string | null;
  location?: string | null;
  headline?: string | null;
  total_experience_years: number;
  linkedin_url?: string | null;
  portfolio_url?: string | null;
  updated_at: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  candidate_profile?: CandidateProfile | null;
}

export interface Job {
  id: string;
  recruiter_id: string;
  recruiter_name?: string | null;
  title: string;
  department: string;
  location: string;
  employment_type: "full_time" | "part_time" | "contract" | "internship";
  experience_min: number;
  experience_max: number;
  salary_range?: string | null;
  description: string;
  required_skills: string[];
  preferred_skills: string[];
  status: "draft" | "open" | "paused" | "closed";
  applicant_count: number;
  created_at: string;
  updated_at: string;
}

export interface JobRecommendation {
  job_id: string;
  title: string;
  department: string;
  location: string;
  salary_range?: string | null;
  ai_match_score: number;
  semantic_similarity_score: number;
  skill_match_score: number;
  experience_score: number;
  education_score: number;
  matched_skills: string[];
  missing_skills: string[];
  ai_summary: string;
  already_applied: boolean;
}

export interface Resume {
  id: string;
  candidate_id: string;
  file_name: string;
  file_size_bytes: number;
  raw_text?: string | null;
  parsed_data?: {
    name?: string;
    email?: string | null;
    phone?: string | null;
    urls?: string[];
    skills?: string[];
    education?: string[];
    experience?: string[];
    projects?: string[];
    certifications?: string[];
    organizations?: string[];
    estimated_experience_years?: number;
    summary_snippet?: string;
  } | null;
  extracted_skills: string[];
  estimated_experience_years: number;
  parsing_status: "pending" | "processing" | "completed" | "scanned" | "failed";
  parsing_error?: string | null;
  is_primary: boolean;
  uploaded_at: string;
}

export type ApplicationStage =
  | "applied"
  | "screening"
  | "shortlisted"
  | "interview"
  | "offer"
  | "hired"
  | "rejected";

export interface StageLog {
  id: string;
  from_stage?: string | null;
  to_stage: string;
  note?: string | null;
  changed_at: string;
}

export interface Application {
  id: string;
  job_id: string;
  job_title?: string | null;
  job_department?: string | null;
  job_location?: string | null;
  candidate_id: string;
  candidate_name?: string | null;
  candidate_email?: string | null;
  resume_id: string;
  resume_file_name?: string | null;
  extracted_skills: string[];
  estimated_experience_years: number;
  stage: ApplicationStage;
  ai_match_score: number;
  semantic_similarity_score: number;
  skill_match_score: number;
  experience_score: number;
  education_score: number;
  matched_skills: string[];
  missing_skills: string[];
  ai_summary?: string | null;
  rank_position?: number | null;
  recruiter_notes?: string | null;
  applied_at: string;
  updated_at: string;
  stage_logs: StageLog[];
}

export interface Interview {
  id: string;
  application_id: string;
  scheduled_by: string;
  job_title?: string | null;
  candidate_name?: string | null;
  candidate_email?: string | null;
  interviewer_name: string;
  scheduled_at: string;
  duration_minutes: number;
  interview_type: "screening" | "technical" | "system_design" | "hr" | "final";
  meeting_link?: string | null;
  status: "scheduled" | "completed" | "cancelled" | "rescheduled";
  feedback?: string | null;
  rating?: number | null;
  created_at: string;
}

export interface AnalyticsOverview {
  total_jobs: number;
  open_jobs: number;
  total_candidates: number;
  total_applications: number;
  avg_match_score: number;
  interviews_scheduled: number;
  hired_count: number;
}

export interface FunnelStagePoint {
  stage: string;
  label: string;
  count: number;
}

export interface ScoreBucketPoint {
  range_label: string;
  count: number;
}

export interface HiringTrendPoint {
  period: string;
  applications: number;
  shortlisted: number;
  hired: number;
}

export interface TopJobMetric {
  job_id: string;
  title: string;
  applicants: number;
  avg_score: number;
  hired: number;
}
