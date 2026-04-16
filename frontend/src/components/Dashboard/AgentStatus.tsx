import { useAgent } from '@/hooks/useAgent';
import { LoadingSpinner } from '@/components/Common/LoadingSpinner';
import { ScoutLiveFeed } from '@/components/Dashboard/ScoutLiveFeed';
import { formatRelativeTime } from '@/utils/formatters';
import clsx from 'clsx';
import toast from 'react-hot-toast';

const STATUS_LABELS = {
  idle: 'Idle',
  running: 'Running',
  completed: 'Completed',
  failed: 'Failed',
};

const STATUS_DOT_CLASSES = {
  idle: 'bg-gray-400',
  running: 'bg-green-500 animate-pulse',
  completed: 'bg-blue-500',
  failed: 'bg-red-500',
};

export function AgentStatus() {
  const { scoutStatus, isStarting, isCancelling, error, liveJobs, isStreaming, startScout, cancelScout, isRunning } = useAgent();

  const handleStart = async () => {
    try {
      await startScout();
      toast.success('Scout agent started');
    } catch {
      toast.error('Failed to start scout');
    }
  };

  const handleCancel = async () => {
    await cancelScout();
    toast.success('Scout agent cancelled');
  };

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="text-base font-semibold text-gray-900">Scout Agent</h3>
          <p className="mt-1 text-sm text-gray-500">Discovers matching jobs automatically</p>
        </div>

        <div className="flex items-center gap-2">
          <span className={clsx('h-2.5 w-2.5 rounded-full', STATUS_DOT_CLASSES[scoutStatus.status])} />
          <span className="text-sm font-medium text-gray-700">{STATUS_LABELS[scoutStatus.status]}</span>
        </div>
      </div>

      {error && (
        <div className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>
      )}

      <div className="mt-4 grid grid-cols-2 gap-4 rounded-lg bg-gray-50 p-4">
        <div>
          <p className="text-xs text-gray-500">Jobs Found</p>
          <p className="mt-0.5 text-2xl font-bold text-gray-900">{scoutStatus.jobs_found}</p>
        </div>
        <div>
          <p className="text-xs text-gray-500">
            {scoutStatus.status === 'running' ? 'Started' : scoutStatus.status === 'completed' ? 'Completed' : 'Last Run'}
          </p>
          <p className="mt-0.5 text-sm font-medium text-gray-700">
            {scoutStatus.started_at
              ? formatRelativeTime(scoutStatus.status === 'completed' && scoutStatus.completed_at
                  ? scoutStatus.completed_at
                  : scoutStatus.started_at)
              : '—'}
          </p>
        </div>
      </div>

      <ScoutLiveFeed jobs={liveJobs} isStreaming={isStreaming} />

      <div className="mt-4 flex gap-3">
        {!isRunning ? (
          <button
            onClick={handleStart}
            disabled={isStarting}
            className="flex flex-1 items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isStarting ? (
              <>
                <LoadingSpinner size="sm" className="border-white" />
                Starting...
              </>
            ) : (
              <>
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                Start Scout
              </>
            )}
          </button>
        ) : (
          <button
            onClick={handleCancel}
            disabled={isCancelling}
            className="flex flex-1 items-center justify-center gap-2 rounded-lg border border-red-300 bg-white px-4 py-2.5 text-sm font-semibold text-red-600 hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isCancelling ? (
              <>
                <LoadingSpinner size="sm" className="border-red-400 border-t-transparent" />
                Cancelling...
              </>
            ) : (
              <>
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 11-18 0 9 9 0 0118 0zM9 10a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1h-4a1 1 0 01-1-1v-4z" />
                </svg>
                Cancel
              </>
            )}
          </button>
        )}
      </div>
    </div>
  );
}
