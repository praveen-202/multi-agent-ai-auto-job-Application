import { apiPost, apiGet } from './client';
import { API_ENDPOINTS } from './endpoints';
import type { ScoutStatus } from '@/types/agent';
import type { Application } from '@/types/application';

export const agentsApi = {
  startScout: () =>
    apiPost<{ task_id: string; status: string }>(API_ENDPOINTS.agents.scoutStart),

  getScoutStatus: () =>
    apiGet<ScoutStatus>(API_ENDPOINTS.agents.scoutStatus),

  cancelScout: () =>
    apiPost<{ message: string }>(API_ENDPOINTS.agents.scoutCancel),

  getScoutJobs: (page = 1, limit = 20) =>
    apiGet<{ items: Application[]; total: number }>(
      `${API_ENDPOINTS.agents.scoutJobs}?page=${page}&limit=${limit}`
    ),
};
