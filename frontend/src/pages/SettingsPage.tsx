import { useState } from 'react';
import { ProfileForm } from '@/components/Settings/ProfileForm';
import { PreferencesForm } from '@/components/Settings/PreferencesForm';
import { ResumeUpload } from '@/components/Settings/ResumeUpload';
import { TelegramSetup } from '@/components/Settings/TelegramSetup';
import { LinkedInAuth } from '@/components/Settings/LinkedInAuth';
import clsx from 'clsx';

type Tab = 'profile' | 'preferences' | 'resume' | 'telegram' | 'linkedin';

const TABS: { id: Tab; label: string }[] = [
  { id: 'profile', label: 'Profile' },
  { id: 'preferences', label: 'Preferences' },
  { id: 'resume', label: 'Resume' },
  { id: 'telegram', label: 'Telegram' },
  { id: 'linkedin', label: 'LinkedIn' },
];

export function SettingsPage() {
  const [activeTab, setActiveTab] = useState<Tab>('profile');

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="text-sm text-gray-500">Manage your account and automation settings</p>
      </div>

      <div className="rounded-xl border border-gray-200 bg-white shadow-sm">
        {/* Tab bar */}
        <div className="flex border-b border-gray-200 px-1">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={clsx(
                'px-5 py-4 text-sm font-medium transition-colors',
                activeTab === tab.id
                  ? 'border-b-2 border-indigo-600 text-indigo-600'
                  : 'text-gray-500 hover:text-gray-700'
              )}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Tab content */}
        <div className="p-6">
          {activeTab === 'profile' && (
            <div>
              <h2 className="mb-4 text-base font-semibold text-gray-900">Profile Information</h2>
              <ProfileForm />
            </div>
          )}
          {activeTab === 'preferences' && (
            <div>
              <h2 className="mb-4 text-base font-semibold text-gray-900">Job Preferences</h2>
              <p className="mb-5 text-sm text-gray-500">
                These preferences guide the scout agent when searching for jobs.
              </p>
              <PreferencesForm />
            </div>
          )}
          {activeTab === 'resume' && (
            <div>
              <h2 className="mb-4 text-base font-semibold text-gray-900">Resume</h2>
              <p className="mb-5 text-sm text-gray-500">
                Upload your base resume. The AI will tailor it for each job before applying.
              </p>
              <ResumeUpload />
            </div>
          )}
          {activeTab === 'telegram' && (
            <div>
              <h2 className="mb-4 text-base font-semibold text-gray-900">Telegram Notifications</h2>
              <TelegramSetup />
            </div>
          )}
          {activeTab === 'linkedin' && (
            <div>
              <h2 className="mb-4 text-base font-semibold text-gray-900">LinkedIn Authentication</h2>
              <LinkedInAuth />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
