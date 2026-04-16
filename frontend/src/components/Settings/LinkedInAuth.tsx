import { useEffect, useRef, useState } from 'react';
import { useAuthStore } from '@/store/authStore';
import { useUserStore } from '@/store/userStore';
import { extractApiError } from '@/api/client';
import toast from 'react-hot-toast';

export function LinkedInAuth() {
  const { user } = useAuthStore();
  const { linkedInConnected, fetchLinkedInStatus, saveLinkedInAuth, clearLinkedInAuth, isLoading } = useUserStore();
  const [confirmClear, setConfirmClear] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (user) fetchLinkedInStatus(user.id);
  }, [user]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !user) return;
    if (!file.name.endsWith('.json')) {
      toast.error('Please upload a JSON file');
      return;
    }
    try {
      await saveLinkedInAuth(user.id, file);
      toast.success('LinkedIn authentication saved');
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const handleClear = async () => {
    if (!user) return;
    try {
      await clearLinkedInAuth(user.id);
      setConfirmClear(false);
      toast.success('LinkedIn authentication cleared');
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  return (
    <div className="max-w-md space-y-6">
      {/* Status */}
      <div className={`flex items-center gap-3 rounded-lg p-4 ${
        linkedInConnected ? 'bg-green-50' : 'bg-gray-50'
      }`}>
        <div className={`flex h-10 w-10 items-center justify-center rounded-full ${
          linkedInConnected ? 'bg-green-100' : 'bg-gray-200'
        }`}>
          <svg className={`h-5 w-5 ${linkedInConnected ? 'text-green-600' : 'text-gray-500'}`}
            fill="currentColor" viewBox="0 0 24 24">
            <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/>
          </svg>
        </div>
        <div>
          <p className="text-sm font-semibold text-gray-900">
            {linkedInConnected ? 'LinkedIn Connected' : 'LinkedIn Not Connected'}
          </p>
          <p className="text-xs text-gray-500">
            {linkedInConnected
              ? 'Your LinkedIn session is active. The agent can apply on your behalf.'
              : 'Upload your LinkedIn state.json to enable auto-apply.'}
          </p>
        </div>
      </div>

      {/* Instructions */}
      <div className="rounded-lg bg-amber-50 p-4">
        <h4 className="mb-2 text-sm font-semibold text-amber-800">How to export LinkedIn state.json:</h4>
        <ol className="list-decimal pl-4 text-sm text-amber-700 space-y-1">
          <li>Install the <strong>EditThisCookie</strong> browser extension</li>
          <li>Log in to LinkedIn in your browser</li>
          <li>Click EditThisCookie → Export → copy JSON</li>
          <li>Save as <code className="rounded bg-amber-100 px-1">state.json</code> and upload below</li>
        </ol>
      </div>

      <input
        ref={inputRef}
        type="file"
        accept=".json,application/json"
        className="hidden"
        onChange={handleFileChange}
      />

      <div className="flex gap-3">
        <button
          onClick={() => inputRef.current?.click()}
          disabled={isLoading}
          className="flex-1 rounded-lg border border-indigo-300 bg-indigo-50 px-4 py-2.5 text-sm font-semibold text-indigo-700 hover:bg-indigo-100 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isLoading ? 'Uploading...' : linkedInConnected ? 'Update state.json' : 'Upload state.json'}
        </button>

        {linkedInConnected && !confirmClear && (
          <button
            onClick={() => setConfirmClear(true)}
            className="rounded-lg border border-red-300 bg-white px-4 py-2.5 text-sm font-semibold text-red-600 hover:bg-red-50"
          >
            Disconnect
          </button>
        )}

        {confirmClear && (
          <div className="flex gap-2">
            <button
              onClick={handleClear}
              disabled={isLoading}
              className="rounded-lg bg-red-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-red-500 disabled:opacity-60"
            >
              Confirm
            </button>
            <button
              onClick={() => setConfirmClear(false)}
              className="rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm font-semibold text-gray-700 hover:bg-gray-50"
            >
              Cancel
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
