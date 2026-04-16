import { useEffect } from 'react';
import { useApplicationsStore } from '@/store/applicationsStore';
import { StatusBadge } from '@/components/Common/StatusBadge';
import { LoadingSpinner } from '@/components/Common/LoadingSpinner';
import { formatRelativeTime } from '@/utils/formatters';

export function JobTimeline() {
  const { timeline, fetchTimeline } = useApplicationsStore();
  const isLoading = timeline.length === 0;

  useEffect(() => {
    fetchTimeline();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  if (isLoading) {
    return (
      <div className="flex h-32 items-center justify-center">
        <LoadingSpinner />
      </div>
    );
  }

  if (timeline.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-gray-300 bg-gray-50 p-8 text-center">
        <p className="text-sm text-gray-500">No activity yet. Start the scout agent to discover jobs.</p>
      </div>
    );
  }

  return (
    <div className="flow-root">
      <ul className="-mb-8">
        {timeline.slice(0, 10).map((app, idx) => (
          <li key={app.id}>
            <div className="relative pb-8">
              {idx < Math.min(timeline.length, 10) - 1 && (
                <span className="absolute left-4 top-4 -ml-px h-full w-0.5 bg-gray-200" />
              )}
              <div className="relative flex items-start gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-indigo-100 ring-8 ring-white">
                  <svg className="h-4 w-4 text-indigo-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                      d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01" />
                  </svg>
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-medium text-gray-900 truncate">
                      {app.job_title} @ {app.company}
                    </p>
                    <StatusBadge status={app.status} />
                  </div>
                  <p className="mt-0.5 text-xs text-gray-500">
                    {formatRelativeTime(app.updated_at)}
                  </p>
                </div>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
