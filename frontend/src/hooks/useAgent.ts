import { useEffect, useRef } from 'react';
import { useAgentStore } from '@/store/agentStore';

const POLL_INTERVAL_MS = 5000;

export function useAgent() {
  const {
    scoutStatus,
    isStarting,
    isCancelling,
    error,
    liveJobs,
    isStreaming,
    startScout,
    cancelScout,
    pollStatus,
    resetError,
    clearLiveJobs,
  } = useAgentStore();

  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    // Fetch status on mount
    pollStatus();

    // Poll every 5s while running
    if (scoutStatus.status === 'running') {
      intervalRef.current = setInterval(() => {
        pollStatus();
      }, POLL_INTERVAL_MS);
    }

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, [scoutStatus.status]);  // eslint-disable-line react-hooks/exhaustive-deps

  return {
    scoutStatus,
    isStarting,
    isCancelling,
    error,
    liveJobs,
    isStreaming,
    startScout,
    cancelScout,
    resetError,
    clearLiveJobs,
    isRunning: scoutStatus.status === 'running',
  };
}
