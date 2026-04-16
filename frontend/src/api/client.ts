import axios, { AxiosError, AxiosRequestConfig, InternalAxiosRequestConfig } from 'axios';
import { storage, TOKEN_KEY, REFRESH_TOKEN_KEY } from '@/utils/storage';
import { API_ENDPOINTS } from './endpoints';
import type { ApiResponse } from '@/types/api';

const BASE_URL = import.meta.env.VITE_API_URL ?? '/api/v1';

const MAX_RETRIES = 3;
const RETRY_DELAY_MS = 300;

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

interface RetryConfig extends InternalAxiosRequestConfig {
  _retryCount?: number;
  _isRetry?: boolean;
}

export const apiClient = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor — attach Authorization header
apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = storage.get<string>(TOKEN_KEY);
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error: AxiosError) => Promise.reject(error),
);

// Track whether a token refresh is in progress to avoid multiple refresh calls
let isRefreshing = false;
let refreshSubscribers: Array<(token: string) => void> = [];

function subscribeTokenRefresh(cb: (token: string) => void): void {
  refreshSubscribers.push(cb);
}

function onRefreshSuccess(token: string): void {
  refreshSubscribers.forEach((cb) => cb(token));
  refreshSubscribers = [];
}

async function refreshAccessToken(): Promise<string> {
  const refreshToken = storage.get<string>(REFRESH_TOKEN_KEY);
  if (!refreshToken) {
    throw new Error('No refresh token available');
  }

  // Backend uses @jwt_required(refresh=True) which reads from Authorization header, not body
  const response = await axios.post<ApiResponse<{ access_token: string }>>(
    `${BASE_URL}${API_ENDPOINTS.auth.refresh}`,
    {},
    { headers: { Authorization: `Bearer ${refreshToken}` } },
  );

  const { access_token } = response.data.data;
  storage.set(TOKEN_KEY, access_token);
  // Refresh token remains valid until its own expiry — no need to rotate it
  return access_token;
}

function clearAuthAndRedirect(): void {
  storage.remove(TOKEN_KEY);
  storage.remove(REFRESH_TOKEN_KEY);
  // Use a small delay to let any pending state updates settle
  setTimeout(() => {
    window.location.href = '/login';
  }, 100);
}

// Response interceptor — unwrap envelope, handle 401, retry on network errors
apiClient.interceptors.response.use(
  (response) => {
    // Unwrap the API envelope — return data.data directly
    if (response.data && typeof response.data === 'object' && 'data' in response.data) {
      response.data = response.data.data;
    }
    return response;
  },
  async (error: AxiosError) => {
    const originalRequest = error.config as RetryConfig | undefined;

    if (!originalRequest) {
      return Promise.reject(error);
    }

    // Handle 401 — attempt token refresh once
    if (error.response?.status === 401 && !originalRequest._isRetry) {
      if (isRefreshing) {
        // Wait for the ongoing refresh
        return new Promise<string>((resolve) => {
          subscribeTokenRefresh(resolve);
        }).then((token) => {
          originalRequest.headers.Authorization = `Bearer ${token}`;
          return apiClient(originalRequest);
        });
      }

      originalRequest._isRetry = true;
      isRefreshing = true;

      try {
        const newToken = await refreshAccessToken();
        isRefreshing = false;
        onRefreshSuccess(newToken);
        originalRequest.headers.Authorization = `Bearer ${newToken}`;
        return apiClient(originalRequest);
      } catch {
        isRefreshing = false;
        refreshSubscribers = [];
        clearAuthAndRedirect();
        return Promise.reject(error);
      }
    }

    // Retry on network errors with exponential backoff
    if (!error.response) {
      const retryCount = originalRequest._retryCount ?? 0;
      if (retryCount < MAX_RETRIES) {
        originalRequest._retryCount = retryCount + 1;
        const delay = RETRY_DELAY_MS * Math.pow(2, retryCount);
        await sleep(delay);
        return apiClient(originalRequest);
      }
    }

    return Promise.reject(error);
  },
);

// Helper to make typed GET requests
export async function apiGet<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
  const response = await apiClient.get<T>(url, config);
  return response.data;
}

// Helper to make typed POST requests
export async function apiPost<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
  const response = await apiClient.post<T>(url, data, config);
  return response.data;
}

// Helper to make typed PUT requests
export async function apiPut<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
  const response = await apiClient.put<T>(url, data, config);
  return response.data;
}

// Helper to make typed PATCH requests
export async function apiPatch<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
  const response = await apiClient.patch<T>(url, data, config);
  return response.data;
}

// Helper to make typed DELETE requests
export async function apiDelete<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
  const response = await apiClient.delete<T>(url, config);
  return response.data;
}

export function extractApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const axiosError = error as AxiosError<{
      message?: string;
      errors?: Array<{ message: string }>;
    }>;
    if (axiosError.response?.data?.errors?.length) {
      return axiosError.response.data.errors[0].message;
    }
    if (axiosError.response?.data?.message) {
      return axiosError.response.data.message;
    }
    if (axiosError.message) {
      return axiosError.message;
    }
  }
  if (error instanceof Error) {
    return error.message;
  }
  return 'An unexpected error occurred';
}
