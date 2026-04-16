import { useEffect, useRef } from 'react';
import type { Application } from '@/types/application';
import { StatusBadge } from '@/components/Common/StatusBadge';
import clsx from 'clsx';

interface ScoutLiveFeedProps {
  jobs: Application[];
  isStreaming: boolean;
}

export function ScoutLiveFeed({ jobs, isStreaming }: ScoutLiveFeedProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to latest job
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [jobs.length]);

  if (!isStreaming && jobs.length === 0) return null;

  return (
    <div className="rounded-xl border border-gray-200 bg-white shadow-sm">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-gray-100 px-4 py-3">
        <div className="flex items-center gap-2">
          {isStreaming ? (
            <span className="relative flex h-2.5 w-2.5">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-green-400 opacity-75" />
              <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-green-500" />
            </span>
          ) : (
            <span className="h-2.5 w-2.5 rounded-full bg-blue-500" />
          )}
          <h3 className="text-sm font-semibold text-gray-900">
            {isStreaming ? 'Scouting live...' : 'Scout completed'}
          </h3>
        </div>
        <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700">
          {jobs.length} found
        </span>
      </div>

      {/* Feed */}
      <div className="max-h-72 overflow-y-auto divide-y divide-gray-50">
        {jobs.length === 0 && isStreaming && (
          <div className="flex items-center gap-3 px-4 py-3 text-sm text-gray-400">
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-gray-200 border-t-indigo-500" />
            Searching LinkedIn...
          </div>
        )}

        {[...jobs].reverse().map((job, i) => (
          <div
            key={job.id}
            className={clsx(
              'flex items-start gap-3 px-4 py-3 transition-all duration-300',
              i === 0 && 'animate-fade-in bg-green-50/60',
            )}
          >
            {/* Company initial */}
            <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg bg-indigo-100 text-xs font-bold text-indigo-700">
              {job.company?.[0]?.toUpperCase() ?? '?'}
            </div>

            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-gray-900">{job.job_title}</p>
              <p className="truncate text-xs text-gray-500">{job.company}</p>
            </div>

            <div className="flex flex-shrink-0 flex-col items-end gap-1">
              <StatusBadge status={job.status} />
              {job.match_score != null && (
                <span className={clsx(
                  'text-xs font-semibold',
                  job.match_score >= 70 ? 'text-green-600' : job.match_score >= 50 ? 'text-yellow-600' : 'text-gray-400'
                )}>
                  {job.match_score}% match
                </span>
              )}
            </div>
          </div>
        ))}

        <div ref={bottomRef} />
      </div>

      {/* Footer */}
      {!isStreaming && jobs.length > 0 && (
        <div className="border-t border-gray-100 px-4 py-2.5 text-xs text-gray-500">
          Scout finished — {jobs.length} job{jobs.length !== 1 ? 's' : ''} added to your applications
        </div>
      )}
    </div>
  );
}
