import { apiGet, apiPatch, apiPost } from './client';
import { API_ENDPOINTS } from './endpoints';
import type { Application, ApplicationStats, ApplicationStatus, JobSource } from '@/types/application';
import type { PaginationMeta } from '@/types/api';

export interface ApplicationsListResponse {
  items: Application[];
  pagination: PaginationMeta;
}

export interface ApplicationsFilter {
  status?: ApplicationStatus;
  source?: JobSource;
  page?: number;
  limit?: number;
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

export const applicationsApi = {
  list: (filters: ApplicationsFilter = {}) => {
    const params = new URLSearchParams();
    if (filters.status) params.set('status', filters.status);
    if (filters.source) params.set('source', filters.source);
    if (filters.page) params.set('page', String(filters.page));
    if (filters.limit) params.set('limit', String(filters.limit));
    if (filters.sort_by) params.set('sort_by', filters.sort_by);
    if (filters.date_posted && filters.date_posted !== 'any') params.set('date_posted', filters.date_posted);
    if (filters.experience) params.set('experience', filters.experience);
    if (filters.company) params.set('company', filters.company);
    if (filters.job_type) params.set('job_type', filters.job_type);
    if (filters.remote) params.set('remote', filters.remote);
    if (filters.easy_apply != null) params.set('easy_apply', String(filters.easy_apply));
    if (filters.location) params.set('location', filters.location);
    if (filters.industry) params.set('industry', filters.industry);
    if (filters.job_function) params.set('job_function', filters.job_function);
    if (filters.min_score != null) params.set('min_score', String(filters.min_score));
    const query = params.toString() ? `?${params.toString()}` : '';
    return apiGet<ApplicationsListResponse>(`${API_ENDPOINTS.applications.list}${query}`);
  },

  get: (appId: string) =>
    apiGet<Application>(API_ENDPOINTS.applications.detail(appId)),

  approve: (appId: string) =>
    apiPatch<Application>(API_ENDPOINTS.applications.approve(appId)),

  reject: (appId: string) =>
    apiPatch<Application>(API_ENDPOINTS.applications.reject(appId)),

  getStats: () =>
    apiGet<ApplicationStats>(API_ENDPOINTS.applications.stats),

  getTimeline: () =>
    apiGet<Application[]>(API_ENDPOINTS.applications.timeline),

  submitManualAnswers: (appId: string, answers: Array<{ question: string; answer: string }>) =>
    apiPost<Application>(API_ENDPOINTS.applications.manualAnswers(appId), { answers }),
};
