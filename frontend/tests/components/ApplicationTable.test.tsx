import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { ApplicationTable } from '@/components/Applications/ApplicationTable';
import type { Application } from '@/types/application';

vi.mock('@/store/applicationsStore', () => ({
  useApplicationsStore: () => ({
    approveApplication: vi.fn().mockResolvedValue(undefined),
    rejectApplication: vi.fn().mockResolvedValue(undefined),
  }),
}));

vi.mock('react-hot-toast', () => ({ default: { success: vi.fn(), error: vi.fn() } }));

const mockApp: Application = {
  id: 'app-1',
  user_id: 'user-1',
  job_title: 'Software Engineer',
  company: 'Acme Corp',
  job_url: 'https://example.com/job/1',
  status: 'PENDING',
  match_score: 87,
  match_reason: 'Strong match on React skills',
  tailored_resume_url: null,
  applied_at: null,
  failed_at: null,
  failure_reason: null,
  followup_email_sent: false,
  followup_email_recipient: null,
  followup_sent_at: null,
  source: 'LINKEDIN',
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
};

const renderTable = (apps: Application[] = [mockApp], isLoading = false) =>
  render(
    <MemoryRouter>
      <ApplicationTable applications={apps} isLoading={isLoading} />
    </MemoryRouter>
  );

describe('ApplicationTable', () => {
  it('renders application rows', () => {
    renderTable();
    expect(screen.getByText('Acme Corp')).toBeInTheDocument();
    expect(screen.getByText('Software Engineer')).toBeInTheDocument();
  });

  it('shows empty state when no applications', () => {
    renderTable([]);
    expect(screen.getByText(/no applications found/i)).toBeInTheDocument();
  });

  it('shows loading spinner when loading', () => {
    renderTable([], true);
    expect(screen.getByRole('status')).toBeInTheDocument();
  });

  it('shows approve and reject buttons for PENDING applications', () => {
    renderTable();
    expect(screen.getByRole('button', { name: /approve/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /reject/i })).toBeInTheDocument();
  });

  it('does not show action buttons for non-PENDING applications', () => {
    renderTable([{ ...mockApp, status: 'APPLIED' }]);
    expect(screen.queryByRole('button', { name: /approve/i })).not.toBeInTheDocument();
  });

  it('opens job detail on row click', async () => {
    renderTable();
    await userEvent.click(screen.getByText('Acme Corp'));
    expect(screen.getByRole('dialog')).toBeInTheDocument();
    expect(screen.getByText(/job details/i)).toBeInTheDocument();
  });
});
