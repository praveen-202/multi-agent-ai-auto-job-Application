import { StatusBadge } from '@/components/Common/StatusBadge';
import { formatDate, formatMatchScore, formatSource } from '@/utils/formatters';
import type { Application } from '@/types/application';
import clsx from 'clsx';

interface JobCardProps {
  application: Application;
  onClick?: () => void;
}

export function JobCard({ application, onClick }: JobCardProps) {
  const scoreColor =
    application.match_score != null
      ? application.match_score >= 80
        ? 'text-green-600 bg-green-50'
        : application.match_score >= 60
        ? 'text-yellow-600 bg-yellow-50'
        : 'text-red-600 bg-red-50'
      : 'text-gray-400 bg-gray-50';

  return (
    <div
      onClick={onClick}
      className={clsx(
        'rounded-xl border border-gray-200 bg-white p-4 shadow-sm transition-shadow',
        onClick && 'cursor-pointer hover:shadow-md'
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0 flex-1">
          <p className="truncate font-semibold text-gray-900">{application.job_title}</p>
          <p className="text-sm text-gray-600">{application.company}</p>
        </div>
        {application.match_score != null && (
          <span className={clsx('flex-shrink-0 rounded-lg px-2 py-1 text-sm font-bold', scoreColor)}>
            {formatMatchScore(application.match_score)}
          </span>
        )}
      </div>

      <div className="mt-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-500">{formatSource(application.source)}</span>
          <span className="text-gray-300">·</span>
          <span className="text-xs text-gray-500">{formatDate(application.created_at)}</span>
        </div>
        <StatusBadge status={application.status} />
      </div>
    </div>
  );
}
