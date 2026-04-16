import { useEffect } from 'react';
import { useApplicationsStore } from '@/store/applicationsStore';
import { LoadingSpinner } from '@/components/Common/LoadingSpinner';
import { StatusBadge } from '@/components/Common/StatusBadge';
import type { ApplicationStatus, JobSource } from '@/types/application';
import clsx from 'clsx';

const SOURCE_COLORS: Record<JobSource, string> = {
  LINKEDIN: 'bg-blue-500',
  NAUKRI: 'bg-orange-500',
  INDEED: 'bg-purple-500',
};

const STATUS_ORDER: ApplicationStatus[] = [
  'APPLIED', 'PENDING', 'APPROVED', 'IN_PROGRESS',
  'FORM_REQUIRED', 'FAILED', 'REJECTED', 'SKIPPED',
];

export function StatsPage() {
  const { stats, fetchStats } = useApplicationsStore();

  useEffect(() => {
    fetchStats();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  if (!stats) {
    return (
      <div className="flex h-48 items-center justify-center">
        <LoadingSpinner />
      </div>
    );
  }

  const totalBySource = Object.values(stats.by_source).reduce((a, b) => a + b, 0);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Statistics</h1>
        <p className="text-sm text-gray-500">Your application performance at a glance</p>
      </div>

      {/* Top metrics */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        {[
          { label: 'Total', value: stats.total, color: 'text-gray-900' },
          { label: 'Applied', value: stats.applied, color: 'text-green-600' },
          { label: 'Pending', value: stats.pending, color: 'text-yellow-600' },
          { label: 'Failed', value: stats.failed, color: 'text-red-600' },
        ].map(({ label, value, color }) => (
          <div key={label} className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm text-center">
            <p className="text-sm text-gray-500">{label}</p>
            <p className={clsx('mt-1 text-3xl font-bold', color)}>{value}</p>
          </div>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Success Rate */}
        <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <h3 className="mb-4 text-base font-semibold text-gray-900">Success Rate</h3>
          <div className="flex items-center gap-4">
            <div className="relative h-32 w-32 flex-shrink-0">
              <svg viewBox="0 0 36 36" className="h-full w-full -rotate-90">
                <circle cx="18" cy="18" r="15.9" fill="none" stroke="#e5e7eb" strokeWidth="3" />
                <circle
                  cx="18" cy="18" r="15.9" fill="none"
                  stroke="#4f46e5" strokeWidth="3"
                  strokeDasharray={`${stats.success_rate} ${100 - stats.success_rate}`}
                  strokeLinecap="round"
                />
              </svg>
              <div className="absolute inset-0 flex items-center justify-center">
                <span className="text-xl font-bold text-gray-900">{Math.round(stats.success_rate)}%</span>
              </div>
            </div>
            <div className="space-y-2 text-sm">
              <p className="text-gray-600">
                <span className="font-semibold text-green-600">{stats.applied}</span> applied out of{' '}
                <span className="font-semibold">{stats.total}</span> discovered
              </p>
              <p className="text-gray-600">
                <span className="font-semibold text-red-600">{stats.rejected}</span> rejected by you
              </p>
              <p className="text-gray-600">
                <span className="font-semibold text-red-500">{stats.failed}</span> failed during apply
              </p>
            </div>
          </div>
        </div>

        {/* By Source */}
        <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <h3 className="mb-4 text-base font-semibold text-gray-900">Applications by Source</h3>
          <div className="space-y-3">
            {(Object.entries(stats.by_source) as [JobSource, number][]).map(([source, count]) => {
              const pct = totalBySource > 0 ? Math.round((count / totalBySource) * 100) : 0;
              return (
                <div key={source}>
                  <div className="mb-1 flex justify-between text-sm">
                    <span className="font-medium text-gray-700">{source}</span>
                    <span className="text-gray-500">{count} ({pct}%)</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-gray-100">
                    <div
                      className={clsx('h-full rounded-full transition-all', SOURCE_COLORS[source])}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* By Status breakdown */}
      <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
        <h3 className="mb-4 text-base font-semibold text-gray-900">By Status</h3>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {STATUS_ORDER.map((status) => {
            const count = status === 'APPLIED' ? stats.applied
              : status === 'PENDING' ? stats.pending
              : status === 'FAILED' ? stats.failed
              : status === 'REJECTED' ? stats.rejected
              : status === 'APPROVED' ? stats.approved
              : 0;
            return (
              <div key={status} className="flex items-center justify-between rounded-lg bg-gray-50 px-3 py-2.5">
                <StatusBadge status={status} />
                <span className="text-sm font-semibold text-gray-900">{count}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
