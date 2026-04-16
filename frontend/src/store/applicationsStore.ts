import { create } from 'zustand';
import { applicationsApi, type ApplicationsFilter } from '@/api/applications';
import type { Application, ApplicationFilters, ApplicationStats, ApplicationStatus } from '@/types/application';
import type { PaginationMeta } from '@/types/api';

type Filters = ApplicationFilters;

interface ApplicationsState {
  applications: Application[];
  stats: ApplicationStats | null;
  timeline: Application[];
  pagination: PaginationMeta | null;
  isLoading: boolean;
  error: string | null;
  filters: Filters;
  currentPage: number;

  fetchApplications: (page?: number, filters?: Filters) => Promise<void>;
  approveApplication: (id: string) => Promise<void>;
  rejectApplication: (id: string) => Promise<void>;
  submitManualAnswers: (id: string, answers: Array<{ question: string; answer: string }>) => Promise<void>;
  fetchStats: () => Promise<void>;
  fetchTimeline: () => Promise<void>;
  setFilters: (filters: Filters) => void;
  setPage: (page: number) => void;
}

export const useApplicationsStore = create<ApplicationsState>((set, get) => ({
  applications: [],
  stats: null,
  timeline: [],
  pagination: null,
  isLoading: false,
  error: null,
  filters: {},
  currentPage: 1,

  fetchApplications: async (page, filters) => {
    const resolvedPage = page ?? get().currentPage;
    const resolvedFilters = filters ?? get().filters;
    set({ isLoading: true, error: null });
    try {
      const query: ApplicationsFilter = {
        ...resolvedFilters,
        page: resolvedPage,
        limit: 20,
        sort_by: resolvedFilters.sort_by ?? 'recent',
      };
      const data = await applicationsApi.list(query);
      set({
        applications: data.items ?? [],
        pagination: data.pagination,
        currentPage: resolvedPage,
        filters: resolvedFilters,
        isLoading: false,
      });
    } catch (err: unknown) {
      set({ isLoading: false, error: err instanceof Error ? err.message : 'Failed to load applications' });
    }
  },

  approveApplication: async (id) => {
    // Optimistic update
    set((state) => ({
      applications: state.applications.map((a) =>
        a.id === id ? { ...a, status: 'APPROVED' as ApplicationStatus } : a
      ),
    }));
    try {
      const updated = await applicationsApi.approve(id);
      set((state) => ({
        applications: state.applications.map((a) => (a.id === id ? updated : a)),
      }));
    } catch (err: unknown) {
      // Revert on failure
      await get().fetchApplications();
      throw err;
    }
  },

  rejectApplication: async (id) => {
    // Optimistic update
    set((state) => ({
      applications: state.applications.map((a) =>
        a.id === id ? { ...a, status: 'REJECTED' as ApplicationStatus } : a
      ),
    }));
    try {
      const updated = await applicationsApi.reject(id);
      set((state) => ({
        applications: state.applications.map((a) => (a.id === id ? updated : a)),
      }));
    } catch (err: unknown) {
      await get().fetchApplications();
      throw err;
    }
  },

  fetchStats: async () => {
    try {
      const stats = await applicationsApi.getStats();
      set({ stats });
    } catch {
      // Non-blocking
    }
  },

  fetchTimeline: async () => {
    try {
      const timeline = await applicationsApi.getTimeline();
      set({ timeline });
    } catch {
      // Non-blocking
    }
  },

  submitManualAnswers: async (id, answers) => {
    const updated = await applicationsApi.submitManualAnswers(id, answers);
    set((state) => ({
      applications: state.applications.map((a) => (a.id === id ? updated : a)),
    }));
  },

  setFilters: (filters) => {
    set({ filters, currentPage: 1 });
  },

  setPage: (page) => {
    set({ currentPage: page });
  },
}));
