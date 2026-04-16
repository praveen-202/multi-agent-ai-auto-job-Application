import { useEffect } from 'react';
import { useApplicationsStore } from '@/store/applicationsStore';
import type { ApplicationFilters } from '@/types/application';

interface UseApplicationsOptions {
  autoFetch?: boolean;
}

export function useApplications(options: UseApplicationsOptions = { autoFetch: true }) {
  const {
    applications,
    stats,
    timeline,
    pagination,
    isLoading,
    error,
    filters,
    currentPage,
    fetchApplications,
    approveApplication,
    rejectApplication,
    fetchStats,
    fetchTimeline,
    setFilters,
    setPage,
  } = useApplicationsStore();

  useEffect(() => {
    if (options.autoFetch) {
      fetchApplications(currentPage, filters);
    }
  }, []);  // eslint-disable-line react-hooks/exhaustive-deps

  const applyFilters = (newFilters: ApplicationFilters) => {
    setFilters(newFilters);
    fetchApplications(1, newFilters);
  };

  const goToPage = (page: number) => {
    setPage(page);
    fetchApplications(page, filters);
  };

  return {
    applications,
    stats,
    timeline,
    pagination,
    isLoading,
    error,
    filters,
    currentPage,
    approveApplication,
    rejectApplication,
    fetchStats,
    fetchTimeline,
    applyFilters,
    goToPage,
    refresh: () => fetchApplications(currentPage, filters),
  };
}
