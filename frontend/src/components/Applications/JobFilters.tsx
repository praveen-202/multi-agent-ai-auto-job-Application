import { useState } from 'react';
import type { ApplicationFilters, ApplicationStatus, JobSource } from '@/types/application';

const STATUS_OPTIONS: { value: ApplicationStatus | ''; label: string }[] = [
  { value: '', label: 'All Statuses' },
  { value: 'PENDING', label: 'Pending' },
  { value: 'APPROVED', label: 'Approved' },
  { value: 'IN_PROGRESS', label: 'In Progress' },
  { value: 'APPLIED', label: 'Applied' },
  { value: 'FORM_REQUIRED', label: 'Form Required' },
  { value: 'FAILED', label: 'Failed' },
  { value: 'REJECTED', label: 'Rejected' },
  { value: 'SKIPPED', label: 'Skipped' },
];

const SOURCE_OPTIONS: { value: JobSource | ''; label: string }[] = [
  { value: '', label: 'All Sources' },
  { value: 'LINKEDIN', label: 'LinkedIn' },
  { value: 'NAUKRI', label: 'Naukri' },
  { value: 'INDEED', label: 'Indeed' },
];

const EXPERIENCE_OPTIONS = [
  { value: 'Internship', label: 'Internship' },
  { value: 'Entry Level', label: 'Entry Level' },
  { value: 'Associate', label: 'Associate' },
  { value: 'Mid-Senior', label: 'Mid-Senior Level' },
  { value: 'Director', label: 'Director' },
  { value: 'Executive', label: 'Executive' },
];

const JOB_TYPE_OPTIONS = [
  { value: 'Full-time', label: 'Full-time' },
  { value: 'Part-time', label: 'Part-time' },
  { value: 'Contract', label: 'Contract' },
  { value: 'Volunteer', label: 'Volunteer' },
  { value: 'Internship', label: 'Internship' },
];

const REMOTE_OPTIONS = [
  { value: 'On-site', label: 'On-site' },
  { value: 'Remote', label: 'Remote' },
  { value: 'Hybrid', label: 'Hybrid' },
];

const INDUSTRY_OPTIONS = [
  'Technology', 'Finance', 'Healthcare', 'Education', 'Manufacturing',
  'Retail', 'Media', 'Consulting', 'Government', 'Non-profit', 'Other',
];

const JOB_FUNCTION_OPTIONS = [
  'Information Technology', 'Engineering', 'Training', 'Analyst',
  'Research', 'Design', 'Education', 'Art & Creative',
  'Business Development', 'Consulting', 'Finance', 'Other',
];

interface JobFiltersProps {
  onFilter: (filters: ApplicationFilters) => void;
}

const selectCls = 'w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-700 shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500';
const inputCls = 'w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-700 shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500';
const checkboxCls = 'h-4 w-4 rounded border-gray-300 text-indigo-600 focus:ring-indigo-500';

export function JobFilters({ onFilter }: JobFiltersProps) {
  const [open, setOpen] = useState(false);
  const [filters, setFilters] = useState<ApplicationFilters>({ sort_by: 'recent' });

  const update = (patch: Partial<ApplicationFilters>) => {
    const next = { ...filters, ...patch };
    setFilters(next);
    onFilter(next);
  };

  const toggleMulti = (field: 'experience' | 'job_type' | 'remote' | 'industry' | 'job_function', value: string) => {
    const current = filters[field] ? filters[field]!.split(',').map(s => s.trim()) : [];
    const next = current.includes(value)
      ? current.filter(v => v !== value)
      : [...current, value];
    update({ [field]: next.length ? next.join(',') : undefined });
  };

  const isChecked = (field: 'experience' | 'job_type' | 'remote' | 'industry' | 'job_function', value: string) => {
    return filters[field]?.split(',').map(s => s.trim()).includes(value) ?? false;
  };

  const hasFilters = Object.keys(filters).some(k => k !== 'sort_by' && filters[k as keyof ApplicationFilters] != null && filters[k as keyof ApplicationFilters] !== '');

  const clearAll = () => {
    const reset: ApplicationFilters = { sort_by: 'recent' };
    setFilters(reset);
    onFilter(reset);
  };

  return (
    <div className="w-full">
      {/* Top bar */}
      <div className="flex flex-wrap items-center gap-3">
        {/* Sort by */}
        <select
          value={filters.sort_by ?? 'recent'}
          onChange={e => update({ sort_by: e.target.value as 'recent' | 'relevant' })}
          className="rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-700 shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
        >
          <option value="recent">Most Recent</option>
          <option value="relevant">Most Relevant</option>
        </select>

        {/* Status */}
        <select
          value={filters.status ?? ''}
          onChange={e => update({ status: (e.target.value as ApplicationStatus) || undefined })}
          className="rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-700 shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
        >
          {STATUS_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>

        {/* Source */}
        <select
          value={filters.source ?? ''}
          onChange={e => update({ source: (e.target.value as JobSource) || undefined })}
          className="rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-700 shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
        >
          {SOURCE_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>

        {/* Toggle advanced */}
        <button
          onClick={() => setOpen(o => !o)}
          className="flex items-center gap-1.5 rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-700 shadow-sm hover:bg-gray-50"
        >
          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2a1 1 0 01-.293.707L13 13.414V19a1 1 0 01-.553.894l-4 2A1 1 0 017 21v-7.586L3.293 6.707A1 1 0 013 6V4z" />
          </svg>
          More Filters
          {hasFilters && <span className="ml-1 rounded-full bg-indigo-600 px-1.5 py-0.5 text-xs text-white">•</span>}
        </button>

        {hasFilters && (
          <button onClick={clearAll} className="flex items-center gap-1 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-600 hover:bg-red-100">
            <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
            Clear all
          </button>
        )}
      </div>

      {/* Advanced panel */}
      {open && (
        <div className="mt-4 rounded-xl border border-gray-200 bg-gray-50 p-5 shadow-sm">
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">

            {/* Date Posted */}
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">Date Posted</label>
              <select value={filters.date_posted ?? 'any'} onChange={e => update({ date_posted: e.target.value as ApplicationFilters['date_posted'] })} className={selectCls}>
                <option value="any">Any time</option>
                <option value="past_24h">Past 24 hours</option>
                <option value="past_week">Past week</option>
              </select>
            </div>

            {/* Company */}
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">Company</label>
              <input
                type="text"
                placeholder="e.g. Google, Amazon..."
                value={filters.company ?? ''}
                onChange={e => update({ company: e.target.value || undefined })}
                className={inputCls}
              />
            </div>

            {/* Location */}
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">Location</label>
              <input
                type="text"
                placeholder="e.g. Hyderabad, Remote..."
                value={filters.location ?? ''}
                onChange={e => update({ location: e.target.value || undefined })}
                className={inputCls}
              />
            </div>

            {/* Min Match Score */}
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">
                Min Match Score: {filters.min_score ?? 0}%
              </label>
              <input
                type="range"
                min={0}
                max={100}
                step={5}
                value={filters.min_score ?? 0}
                onChange={e => update({ min_score: Number(e.target.value) || undefined })}
                className="w-full accent-indigo-600"
              />
            </div>

            {/* Industry */}
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">Industry</label>
              <select value="" onChange={e => e.target.value && toggleMulti('industry', e.target.value)} className={selectCls}>
                <option value="">Select industry...</option>
                {INDUSTRY_OPTIONS.map(o => <option key={o} value={o}>{o}</option>)}
              </select>
              {filters.industry && (
                <div className="mt-2 flex flex-wrap gap-1">
                  {filters.industry.split(',').map(v => (
                    <span key={v} onClick={() => toggleMulti('industry', v.trim())} className="cursor-pointer rounded-full bg-indigo-100 px-2 py-0.5 text-xs text-indigo-700 hover:bg-indigo-200">
                      {v.trim()} ×
                    </span>
                  ))}
                </div>
              )}
            </div>

            {/* Job Function */}
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">Job Function</label>
              <select value="" onChange={e => e.target.value && toggleMulti('job_function', e.target.value)} className={selectCls}>
                <option value="">Select function...</option>
                {JOB_FUNCTION_OPTIONS.map(o => <option key={o} value={o}>{o}</option>)}
              </select>
              {filters.job_function && (
                <div className="mt-2 flex flex-wrap gap-1">
                  {filters.job_function.split(',').map(v => (
                    <span key={v} onClick={() => toggleMulti('job_function', v.trim())} className="cursor-pointer rounded-full bg-purple-100 px-2 py-0.5 text-xs text-purple-700 hover:bg-purple-200">
                      {v.trim()} ×
                    </span>
                  ))}
                </div>
              )}
            </div>

            {/* Experience Level */}
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">Experience Level</label>
              <div className="space-y-1.5">
                {EXPERIENCE_OPTIONS.map(o => (
                  <label key={o.value} className="flex cursor-pointer items-center gap-2 text-sm text-gray-700">
                    <input type="checkbox" checked={isChecked('experience', o.value)} onChange={() => toggleMulti('experience', o.value)} className={checkboxCls} />
                    {o.label}
                  </label>
                ))}
              </div>
            </div>

            {/* Job Type */}
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">Job Type</label>
              <div className="space-y-1.5">
                {JOB_TYPE_OPTIONS.map(o => (
                  <label key={o.value} className="flex cursor-pointer items-center gap-2 text-sm text-gray-700">
                    <input type="checkbox" checked={isChecked('job_type', o.value)} onChange={() => toggleMulti('job_type', o.value)} className={checkboxCls} />
                    {o.label}
                  </label>
                ))}
              </div>
            </div>

            {/* Remote */}
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-gray-500">Work Mode</label>
              <div className="space-y-1.5">
                {REMOTE_OPTIONS.map(o => (
                  <label key={o.value} className="flex cursor-pointer items-center gap-2 text-sm text-gray-700">
                    <input type="checkbox" checked={isChecked('remote', o.value)} onChange={() => toggleMulti('remote', o.value)} className={checkboxCls} />
                    {o.label}
                  </label>
                ))}
              </div>
              {/* Easy Apply toggle */}
              <label className="mt-4 flex cursor-pointer items-center gap-2 text-sm font-medium text-gray-700">
                <input
                  type="checkbox"
                  checked={filters.easy_apply ?? false}
                  onChange={e => update({ easy_apply: e.target.checked || undefined })}
                  className={checkboxCls}
                />
                Easy Apply only
              </label>
            </div>

          </div>
        </div>
      )}
    </div>
  );
}
