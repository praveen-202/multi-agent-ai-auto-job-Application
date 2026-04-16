import { useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useAuthStore } from '@/store/authStore';
import { useUserStore } from '@/store/userStore';
import { extractApiError } from '@/api/client';
import toast from 'react-hot-toast';
import clsx from 'clsx';

const profileSchema = z.object({
  username: z
    .string()
    .min(3, 'At least 3 characters')
    .max(50, 'Too long')
    .regex(/^[a-zA-Z0-9_-]+$/, 'Only letters, numbers, _ and - allowed'),
  email: z.string().email('Invalid email'),
});

type ProfileFormData = z.infer<typeof profileSchema>;

export function ProfileForm() {
  const { user } = useAuthStore();
  const { updateProfile, isLoading } = useUserStore();

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isDirty },
  } = useForm<ProfileFormData>({
    resolver: zodResolver(profileSchema),
    defaultValues: { username: user?.username ?? '', email: user?.email ?? '' },
  });

  useEffect(() => {
    if (user) reset({ username: user.username, email: user.email });
  }, [user, reset]);

  const onSubmit = async (data: ProfileFormData) => {
    if (!user) return;
    try {
      await updateProfile(user.id, data);
      toast.success('Profile updated');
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
        <label className="block text-sm font-medium text-gray-700">Username</label>
        <input type="text" {...register('username')} className={fieldClass(!!errors.username)} />
        {errors.username && <p className="mt-1 text-xs text-red-600">{errors.username.message}</p>}
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700">Email</label>
        <input type="email" {...register('email')} className={fieldClass(!!errors.email)} />
        {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
      </div>

      <button
        type="submit"
        disabled={!isDirty || isLoading}
        className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {isLoading ? 'Saving...' : 'Save changes'}
      </button>
    </form>
  );
}
