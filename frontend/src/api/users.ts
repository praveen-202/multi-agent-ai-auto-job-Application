import { apiGet, apiPatch, apiPost, apiDelete, apiClient } from './client';
import { API_ENDPOINTS } from './endpoints';
import type { User, UserPreferences } from '@/types/user';

export interface ResumeInfo {
  url: string;
  filename: string;
  uploaded_at: string;
}

export interface LinkedInAuthStatus {
  connected: boolean;
  authenticated_at: string | null;
}

export const usersApi = {
  getProfile: (userId: string) =>
    apiGet<User>(API_ENDPOINTS.users.profile(userId)),

  updateProfile: (userId: string, data: Partial<Pick<User, 'username' | 'email'>>) =>
    apiPatch<User>(API_ENDPOINTS.users.profile(userId), data),

  getPreferences: (userId: string) =>
    apiGet<UserPreferences>(API_ENDPOINTS.users.preferences(userId)),

  updatePreferences: (userId: string, data: Partial<UserPreferences>) =>
    apiPatch<UserPreferences>(API_ENDPOINTS.users.preferences(userId), data),

  uploadResume: (userId: string, file: File) => {
    const formData = new FormData();
    formData.append('resume', file);
    return apiClient.post<ResumeInfo>(API_ENDPOINTS.users.uploadResume(userId), formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then((r) => r.data);
  },

  getResume: (userId: string) =>
    apiGet<ResumeInfo>(API_ENDPOINTS.users.resume(userId)),

  setupTelegram: (userId: string, chat_id: string) =>
    apiPatch<{ verified: boolean }>(API_ENDPOINTS.users.telegramSetup(userId), { chat_id }),

  getLinkedInAuth: (userId: string) =>
    apiGet<LinkedInAuthStatus>(API_ENDPOINTS.users.linkedinAuth(userId)),

  saveLinkedInAuth: (userId: string, file: File) => {
    return new Promise<LinkedInAuthStatus>((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = async (e) => {
        try {
          const cookies = JSON.parse(e.target?.result as string);
          const get = (name: string) => cookies.find((c: any) => c.name === name)?.value ?? null;
          const payload = {
            access_token: get('li_at') ?? get('JSESSIONID') ?? 'cookies',
            refresh_token: get('li_rm') ?? null,
            cookies,
          };
          const result = await apiPost<LinkedInAuthStatus>(
            API_ENDPOINTS.users.linkedinAuth(userId),
            payload
          );
          resolve(result);
        } catch (err) {
          reject(err);
        }
      };
      reader.onerror = () => reject(new Error('Failed to read file'));
      reader.readAsText(file);
    });
  },

  clearLinkedInAuth: (userId: string) =>
    apiDelete<{ message: string }>(API_ENDPOINTS.users.linkedinAuth(userId)),
};
