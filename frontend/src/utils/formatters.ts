import { format, formatDistanceToNow, parseISO, isValid } from 'date-fns';
import type { ApplicationStatus, JobSource } from '@/types/application';

export function formatDate(date: string): string {
  try {
    const parsed = parseISO(date);
    if (!isValid(parsed)) return 'Invalid date';
    return format(parsed, 'MMM d, yyyy');
  } catch {
    return 'Invalid date';
  }
}

export function formatDateTime(date: string): string {
  try {
    const parsed = parseISO(date);
    if (!isValid(parsed)) return 'Invalid date';
    return format(parsed, 'MMM d, yyyy h:mm a');
  } catch {
    return 'Invalid date';
  }
}

export function formatRelativeTime(date: string): string {
  try {
    const parsed = parseISO(date);
    if (!isValid(parsed)) return 'Unknown';
    return formatDistanceToNow(parsed, { addSuffix: true });
  } catch {
    return 'Unknown';
  }
}

export function formatMatchScore(score: number): string {
  return `${Math.round(score)}%`;
}

export function formatSource(source: JobSource): string {
  const sourceMap: Record<JobSource, string> = {
    LINKEDIN: 'LinkedIn',
    NAUKRI: 'Naukri',
    INDEED: 'Indeed',
  };
  return sourceMap[source] ?? source;
}

export function formatStatus(status: ApplicationStatus): string {
  const statusMap: Record<ApplicationStatus, string> = {
    PENDING: 'Pending',
    APPROVED: 'Approved',
    IN_PROGRESS: 'In Progress',
    APPLIED: 'Applied',
    FORM_REQUIRED: 'Form Required',
    FAILED: 'Failed',
    REJECTED: 'Rejected',
    SKIPPED: 'Skipped',
  };
  return statusMap[status] ?? status;
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function truncateText(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text;
  return `${text.slice(0, maxLength)}...`;
}
