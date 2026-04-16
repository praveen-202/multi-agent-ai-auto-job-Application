import { useApplications } from '@/hooks/useApplications';
import { ApplicationTable } from '@/components/Applications/ApplicationTable';
import { JobFilters } from '@/components/Applications/JobFilters';
import { Pagination } from '@/components/Common/Pagination';
import type { ApplicationFilters } from '@/types/application';

export function ApplicationsPage() {
  const {
    applications,
    pagination,
    isLoading,
    currentPage,
    applyFilters,
    goToPage,
  } = useApplications({ autoFetch: true });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Applications</h1>
        <p className="text-sm text-gray-500">
          {pagination ? `${pagination.total} total applications` : 'Loading...'}
        </p>
      </div>

      <JobFilters onFilter={(filters: ApplicationFilters) => applyFilters(filters)} />

      <ApplicationTable applications={applications} isLoading={isLoading} />

      {pagination && pagination.total > 0 && (
        <Pagination
          page={currentPage}
          totalPages={Math.ceil(pagination.total / pagination.limit)}
          hasNext={pagination.has_next}
          hasPrev={currentPage > 1}
          onPageChange={goToPage}
        />
      )}
    </div>
  );
}
