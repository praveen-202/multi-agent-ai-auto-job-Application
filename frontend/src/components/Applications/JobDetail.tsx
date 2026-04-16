import { Modal } from '@/components/Common/Modal';
import { StatusBadge } from '@/components/Common/StatusBadge';
import { formatDate, formatMatchScore, formatSource } from '@/utils/formatters';
import type { Application } from '@/types/application';
import toast from 'react-hot-toast';
import { useApplicationsStore } from '@/store/applicationsStore';
import { extractApiError } from '@/api/client';
import clsx from 'clsx';

interface JobDetailProps {
  application: Application | null;
  onClose: () => void;
}

export function JobDetail({ application, onClose }: JobDetailProps) {
  const { approveApplication, rejectApplication } = useApplicationsStore();

  if (!application) return null;

  const isPending = application.status === 'PENDING';

  const handleApprove = async () => {
    try {
      await approveApplication(application.id);
      toast.success('Job approved for application');
      onClose();
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const handleReject = async () => {
    try {
      await rejectApplication(application.id);
      toast.success('Job rejected');
      onClose();
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const scoreColor = application.match_score
    ? application.match_score >= 80
      ? 'text-green-600'
      : application.match_score >= 60
      ? 'text-yellow-600'
      : 'text-red-600'
    : 'text-gray-400';

  return (
    <Modal isOpen={!!application} onClose={onClose} title="Job Details" size="lg">
      <div className="space-y-5">
        {/* Header */}
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-xl font-bold text-gray-900">{application.job_title}</h3>
            <p className="text-base text-gray-600">{application.company}</p>
          </div>
          <StatusBadge status={application.status} />
        </div>

        {/* Source + Score */}
        <div className="grid grid-cols-2 gap-4 rounded-lg bg-gray-50 p-4">
          <div>
            <p className="text-xs font-medium text-gray-500 uppercase">Source</p>
            <p className="mt-1 text-sm font-semibold text-gray-800">{formatSource(application.source)}</p>
          </div>
          <div>
            <p className="text-xs font-medium text-gray-500 uppercase">Match Score</p>
            <p className={clsx('mt-1 text-2xl font-bold', scoreColor)}>
              {application.match_score != null ? formatMatchScore(application.match_score) : '—'}
            </p>
          </div>
        </div>

        {/* Match reason */}
        {application.match_reason && (
          <div>
            <p className="text-xs font-medium uppercase text-gray-500">Why this score?</p>
            <p className="mt-1 text-sm text-gray-700">{application.match_reason}</p>
          </div>
        )}

        {/* Job URL */}
        <div>
          <p className="text-xs font-medium uppercase text-gray-500">Job URL</p>
          <a
            href={application.job_url}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-1 block truncate text-sm text-indigo-600 hover:text-indigo-500 hover:underline"
          >
            {application.job_url}
          </a>
        </div>

        {/* Dates */}
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <p className="text-xs font-medium uppercase text-gray-500">Discovered</p>
            <p className="mt-1 text-gray-700">{formatDate(application.created_at)}</p>
          </div>
          {application.applied_at && (
            <div>
              <p className="text-xs font-medium uppercase text-gray-500">Applied</p>
              <p className="mt-1 text-gray-700">{formatDate(application.applied_at)}</p>
            </div>
          )}
        </div>

        {/* Failure reason */}
        {application.failure_reason && (
          <div className="rounded-lg bg-red-50 p-3">
            <p className="text-xs font-medium uppercase text-red-500">Failure Reason</p>
            <p className="mt-1 text-sm text-red-700">{application.failure_reason}</p>
          </div>
        )}

        {/* Tailored resume */}
        {application.tailored_resume_url && (
          <div>
            <p className="text-xs font-medium uppercase text-gray-500">Tailored Resume</p>
            <a
              href={application.tailored_resume_url}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-1 inline-flex items-center gap-1.5 text-sm text-indigo-600 hover:text-indigo-500"
            >
              <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              Download
            </a>
          </div>
        )}

        {/* Follow-up */}
        {application.followup_email_sent && (
          <div className="flex items-center gap-2 rounded-lg bg-green-50 p-3">
            <svg className="h-4 w-4 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <p className="text-sm text-green-700">
              Follow-up sent to {application.followup_email_recipient ?? 'HR'}{application.followup_sent_at ? ` on ${formatDate(application.followup_sent_at)}` : ''}
            </p>
          </div>
        )}

        {/* Actions */}
        {isPending && (
          <div className="flex gap-3 pt-2">
            <button
              onClick={handleApprove}
              className="flex-1 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-500"
            >
              Approve
            </button>
            <button
              onClick={handleReject}
              className="flex-1 rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm font-semibold text-gray-700 hover:bg-gray-50"
            >
              Reject
            </button>
          </div>
        )}
      </div>
    </Modal>
  );
}
