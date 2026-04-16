import { useEffect } from 'react';
import { StatsCard } from '@/components/Dashboard/StatsCard';
import { AgentStatus } from '@/components/Dashboard/AgentStatus';
import { JobTimeline } from '@/components/Dashboard/JobTimeline';
import { ApplicationTable } from '@/components/Applications/ApplicationTable';
import { useApplicationsStore } from '@/store/applicationsStore';

export function DashboardPage() {
  const { applications, stats, fetchApplications, fetchStats, isLoading } = useApplicationsStore();

  useEffect(() => {
    fetchApplications(1, {});
    fetchStats();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const successRate = stats?.success_rate != null
    ? `${Math.round(stats.success_rate)}%`
    : '—';

  const thisWeek = applications.filter((a) => {
    const d = new Date(a.created_at);
    const now = new Date();
    const diffDays = (now.getTime() - d.getTime()) / (1000 * 60 * 60 * 24);
    return diffDays <= 7;
  }).length;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-sm text-gray-500">Your job application overview</p>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatsCard
          title="Total Applied"
          value={stats?.applied ?? 0}
          icon={
            <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          }
        />
        <StatsCard
          title="Pending Review"
          value={stats?.pending ?? 0}
          icon={
            <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          }
        />
        <StatsCard
          title="Success Rate"
          value={successRate}
          icon={
            <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
            </svg>
          }
        />
        <StatsCard
          title="This Week"
          value={thisWeek}
          icon={
            <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
          }
        />
      </div>

      {/* Agent + Timeline */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <AgentStatus />
        <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <h3 className="mb-4 text-base font-semibold text-gray-900">Recent Activity</h3>
          <JobTimeline />
        </div>
      </div>

      {/* Recent applications */}
      <div>
        <h2 className="mb-3 text-base font-semibold text-gray-900">Recent Applications</h2>
        <ApplicationTable
          applications={applications.slice(0, 10)}
          isLoading={isLoading}
        />
      </div>
    </div>
  );
}
