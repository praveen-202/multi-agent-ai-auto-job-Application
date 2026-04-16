export type AgentStatus = 'idle' | 'running' | 'completed' | 'failed';

export interface ScoutStatus {
  status: AgentStatus;
  task_id: string | null;
  jobs_found: number;
  started_at: string | null;
  completed_at: string | null;
  error: string | null;
}

export interface ScoutJob {
  id: string;
  job_title: string;
  company: string;
  job_url: string;
  source: string;
  discovered_at: string;
}
