export type ApplicationStatus =
  | 'PENDING'
  | 'APPROVED'
  | 'IN_PROGRESS'
  | 'APPLIED'
  | 'FORM_REQUIRED'
  | 'MANUAL_REQUIRED'
  | 'FAILED'
  | 'REJECTED'
  | 'SKIPPED';

export type JobSource = 'LINKEDIN' | 'NAUKRI' | 'INDEED';

export interface Application {
  id: string;
  user_id: string;
  job_title: string;
  company: string;
  job_url: string;
  status: ApplicationStatus;
  match_score: number | null;
  match_reason: string | null;
  tailored_resume_url: string | null;
  pending_questions: Array<{ question: string; answer: string }>;
  applied_at: string | null;
  failed_at: string | null;
  failure_reason: string | null;
  followup_email_sent: boolean;
  followup_email_recipient: string | null;
  followup_sent_at: string | null;
  source: JobSource;
  created_at: string;
  updated_at: string;
}

export interface ApplicationStats {
  total: number;
  applied: number;
  pending: number;
  approved: number;
  rejected: number;
  failed: number;
  success_rate: number;
  by_source: Record<JobSource, number>;
}

export interface ApplicationFilters {
  status?: ApplicationStatus;
  source?: JobSource;
  sort_by?: 'recent' | 'relevant';
  date_posted?: 'any' | 'past_week' | 'past_24h';
  experience?: string;
  company?: string;
  job_type?: string;
  remote?: string;
  easy_apply?: boolean;
  location?: string;
  industry?: string;
  job_function?: string;
  min_score?: number;
}

export interface TimelineEntry {
  date: string;
  count: number;
  applications: Application[];
}
