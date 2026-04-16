export interface User {
  id: string;
  email: string;
  username: string;
  email_verified: boolean;
  is_active: boolean;
  created_at: string;
  last_login: string | null;
  target_job_title: string | null;
  target_location: string | null;
  years_experience: number | null;
  telegram_chat_id: string | null;
  telegram_verified: boolean;
  has_resume: boolean;
  linkedin_authenticated: boolean;
}

export interface UserPreferences {
  target_job_title: string;
  target_location: string;
  years_experience: number;
}

export interface UpdateProfilePayload {
  username?: string;
  email?: string;
}

export interface ChangePasswordPayload {
  current_password: string;
  new_password: string;
}

export interface ResumeInfo {
  filename: string;
  uploaded_at: string;
  size_bytes: number;
  url: string;
}
