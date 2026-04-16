import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useAuthStore } from '@/store/authStore';
import { useUserStore } from '@/store/userStore';
import { extractApiError } from '@/api/client';
import toast from 'react-hot-toast';
import clsx from 'clsx';

const telegramSchema = z.object({
  chat_id: z.string().min(1, 'Chat ID is required').regex(/^-?\d+$/, 'Must be a numeric ID'),
});

type TelegramFormData = z.infer<typeof telegramSchema>;

export function TelegramSetup() {
  const { user } = useAuthStore();
  const { setupTelegram, isLoading } = useUserStore();
  const [verified, setVerified] = useState(user?.telegram_verified ?? false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<TelegramFormData>({
    resolver: zodResolver(telegramSchema),
    defaultValues: { chat_id: user?.telegram_chat_id ?? '' },
  });

  const onSubmit = async (data: TelegramFormData) => {
    if (!user) return;
    try {
      await setupTelegram(user.id, data.chat_id);
      setVerified(true);
      toast.success('Telegram configured successfully');
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  return (
    <div className="max-w-md space-y-6">
      {/* Instructions */}
      <div className="rounded-lg bg-blue-50 p-4">
        <h4 className="mb-2 text-sm font-semibold text-blue-800">How to set up Telegram notifications:</h4>
        <ol className="list-decimal pl-4 text-sm text-blue-700 space-y-1">
          <li>Open Telegram and search for <strong>@userinfobot</strong></li>
          <li>Send <code className="rounded bg-blue-100 px-1">/start</code> to the bot</li>
          <li>Copy the numeric Chat ID it sends back</li>
          <li>Paste it below and click Save</li>
        </ol>
      </div>

      {verified && (
        <div className="flex items-center gap-2 rounded-lg bg-green-50 p-3">
          <svg className="h-5 w-5 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <p className="text-sm font-medium text-green-700">Telegram notifications are active</p>
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700">Telegram Chat ID</label>
          <input
            type="text"
            {...register('chat_id')}
            placeholder="e.g. 123456789"
            className={clsx(
              'mt-1 block w-full rounded-lg border px-3 py-2.5 text-sm shadow-sm focus:outline-none focus:ring-2',
              errors.chat_id ? 'border-red-300 focus:ring-red-500' : 'border-gray-300 focus:ring-indigo-500'
            )}
          />
          {errors.chat_id && <p className="mt-1 text-xs text-red-600">{errors.chat_id.message}</p>}
        </div>

        <button
          type="submit"
          disabled={isLoading}
          className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isLoading ? 'Saving...' : 'Save & verify'}
        </button>
      </form>
    </div>
  );
}
