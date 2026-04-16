import clsx from 'clsx';
import type { ApplicationStatus } from '@/types/application';

const STATUS_CONFIG: Record<ApplicationStatus, { label: string; classes: string }> = {
  PENDING:       { label: 'Pending',      classes: 'bg-yellow-100 text-yellow-800' },
  APPROVED:      { label: 'Approved',     classes: 'bg-blue-100 text-blue-800' },
  IN_PROGRESS:   { label: 'In Progress',  classes: 'bg-purple-100 text-purple-800' },
  APPLIED:       { label: 'Applied',      classes: 'bg-green-100 text-green-800' },
  FORM_REQUIRED:    { label: 'Form Required',    classes: 'bg-orange-100 text-orange-800' },
  MANUAL_REQUIRED:  { label: 'Answer Required',  classes: 'bg-amber-100 text-amber-800' },
  FAILED:        { label: 'Failed',       classes: 'bg-red-100 text-red-800' },
  REJECTED:      { label: 'Rejected',     classes: 'bg-gray-100 text-gray-600' },
  SKIPPED:       { label: 'Skipped',      classes: 'bg-gray-100 text-gray-500' },
};

interface StatusBadgeProps {
  status: ApplicationStatus;
  className?: string;
}

export function StatusBadge({ status, className }: StatusBadgeProps) {
  const config = STATUS_CONFIG[status] ?? { label: status, classes: 'bg-gray-100 text-gray-600' };
  return (
    <span
      className={clsx(
        'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium',
        config.classes,
        className
      )}
    >
      {config.label}
    </span>
  );
}
