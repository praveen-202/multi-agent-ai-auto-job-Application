import { useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useAuthStore } from '@/store/authStore';
import { useUserStore } from '@/store/userStore';
import { extractApiError } from '@/api/client';
import toast from 'react-hot-toast';
import clsx from 'clsx';

const preferencesSchema = z.object({
  target_job_title: z.string().min(1, 'Required').max(255),
  target_location: z.string().min(1, 'Required').max(255),
  years_experience: z.coerce.number().int().min(0).max(50),
});

type PreferencesFormData = z.infer<typeof preferencesSchema>;

export function PreferencesForm() {
  const { user } = useAuthStore();
  const { preferences, fetchPreferences, updatePreferences, isLoading } = useUserStore();

  useEffect(() => {
    if (user) fetchPreferences(user.id);
  }, [user]); // eslint-disable-line react-hooks/exhaustive-deps

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isDirty },
  } = useForm<PreferencesFormData>({
    resolver: zodResolver(preferencesSchema),
    defaultValues: {
      target_job_title: preferences?.target_job_title ?? '',
      target_location: preferences?.target_location ?? '',
      years_experience: preferences?.years_experience ?? 0,
    },
  });

  useEffect(() => {
    if (preferences) {
      reset({
        target_job_title: preferences.target_job_title,
        target_location: preferences.target_location,
        years_experience: preferences.years_experience,
      });
    }
  }, [preferences, reset]);

  const onSubmit = async (data: PreferencesFormData) => {
    if (!user) return;
    try {
      await updatePreferences(user.id, data);
      toast.success('Preferences saved');
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const fieldClass = (hasError: boolean) =>
    clsx(
      'mt-1 block w-full rounded-lg border px-3 py-2.5 text-sm shadow-sm focus:outline-none focus:ring-2',
      hasError ? 'border-red-300 focus:ring-red-500' : 'border-gray-300 focus:ring-indigo-500'
    );

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="max-w-md space-y-5">
      <div>
        <label className="block text-sm font-medium text-gray-700">Target Job Title</label>
        <input
          type="text"
          {...register('target_job_title')}
          className={fieldClass(!!errors.target_job_title)}
          placeholder="e.g. Senior Software Engineer"
        />
        {errors.target_job_title && <p className="mt-1 text-xs text-red-600">{errors.target_job_title.message}</p>}
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700">Target Location</label>
        <input
          type="text"
          {...register('target_location')}
          className={fieldClass(!!errors.target_location)}
          placeholder="e.g. Bangalore, Remote"
        />
        {errors.target_location && <p className="mt-1 text-xs text-red-600">{errors.target_location.message}</p>}
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700">Years of Experience</label>
        <input
          type="number"
          min={0}
          max={50}
          {...register('years_experience')}
          className={fieldClass(!!errors.years_experience)}
        />
        {errors.years_experience && <p className="mt-1 text-xs text-red-600">{errors.years_experience.message}</p>}
      </div>

      <button
        type="submit"
        disabled={!isDirty || isLoading}
        className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {isLoading ? 'Saving...' : 'Save preferences'}
      </button>
    </form>
  );
}
