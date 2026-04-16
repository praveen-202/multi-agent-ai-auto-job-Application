import { useState } from 'react';
import { StatusBadge } from '@/components/Common/StatusBadge';
import { JobDetail } from './JobDetail';
import { ManualFormModal } from './ManualFormModal';
import { formatDate, formatMatchScore, formatSource } from '@/utils/formatters';
import { LoadingSpinner } from '@/components/Common/LoadingSpinner';
import { useApplicationsStore } from '@/store/applicationsStore';
import type { Application } from '@/types/application';
import toast from 'react-hot-toast';
import { extractApiError } from '@/api/client';
import clsx from 'clsx';

interface ApplicationTableProps {
  applications: Application[];
  isLoading: boolean;
}

export function ApplicationTable({ applications, isLoading }: ApplicationTableProps) {
  const [selected, setSelected] = useState<Application | null>(null);
  const [manualApp, setManualApp] = useState<Application | null>(null);
  const { approveApplication, rejectApplication, submitManualAnswers } = useApplicationsStore();

  const handleApprove = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    try {
      await approveApplication(id);
      toast.success('Approved');
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const handleReject = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    try {
      await rejectApplication(id);
      toast.success('Rejected');
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  if (isLoading) {
    return (
      <div className="flex h-48 items-center justify-center">
        <LoadingSpinner />
      </div>
    );
  }

  if (applications.length === 0) {
    return (
      <div className="flex h-48 flex-col items-center justify-center text-center">
        <svg className="mb-3 h-12 w-12 text-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
            d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01" />
        </svg>
        <p className="text-sm text-gray-500">No applications found</p>
      </div>
    );
  }

  return (
    <>
      <div className="overflow-x-auto rounded-xl border border-gray-200 bg-white">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              {['Company', 'Job Title', 'Source', 'Match', 'Status', 'Date', 'Actions'].map((col) => (
                <th
                  key={col}
                  className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500"
                >
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100 bg-white">
            {applications.map((app) => (
              <tr
                key={app.id}
                onClick={() => setSelected(app)}
                className="cursor-pointer transition-colors hover:bg-gray-50"
              >
                <td className="whitespace-nowrap px-4 py-3 text-sm font-medium text-gray-900">
                  {app.company}
                </td>
                <td className="px-4 py-3 text-sm text-gray-700 max-w-xs truncate">{app.job_title}</td>
                <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-500">
                  {formatSource(app.source)}
                </td>
                <td className="whitespace-nowrap px-4 py-3 text-sm">
                  {app.match_score != null ? (
                    <span className={clsx(
                      'font-semibold',
                      app.match_score >= 80 ? 'text-green-600' :
                      app.match_score >= 60 ? 'text-yellow-600' : 'text-red-600'
                    )}>
                      {formatMatchScore(app.match_score)}
                    </span>
                  ) : (
                    <span className="text-gray-400">—</span>
                  )}
                </td>
                <td className="whitespace-nowrap px-4 py-3">
                  <StatusBadge status={app.status} />
                </td>
                <td className="whitespace-nowrap px-4 py-3 text-sm text-gray-500">
                  {formatDate(app.created_at)}
                </td>
                <td className="whitespace-nowrap px-4 py-3">
                  {app.status === 'PENDING' && (
                    <div className="flex gap-2">
                      <button
                        onClick={(e) => handleApprove(e, app.id)}
                        className="rounded-md bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
                      >
                        Approve
                      </button>
                      <button
                        onClick={(e) => handleReject(e, app.id)}
                        className="rounded-md bg-gray-100 px-2.5 py-1 text-xs font-medium text-gray-600 hover:bg-gray-200"
                      >
                        Reject
                      </button>
                    </div>
                  )}
                  {app.status === 'MANUAL_REQUIRED' && (
                    <button
                      onClick={(e) => { e.stopPropagation(); setManualApp(app); }}
                      className="rounded-md bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-700 hover:bg-amber-100"
                    >
                      Answer Questions
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <JobDetail application={selected} onClose={() => setSelected(null)} />
      <ManualFormModal
        application={manualApp}
        onClose={() => setManualApp(null)}
        onSubmit={async (appId, answers) => {
          await submitManualAnswers(appId, answers);
          toast.success('Answers saved — re-applying now');
          setManualApp(null);
        }}
      />
    </>
  );
}
