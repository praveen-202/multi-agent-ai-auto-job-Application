import { create } from 'zustand';
import { usersApi } from '@/api/users';
import type { User, UserPreferences } from '@/types/user';

interface UserState {
  profile: User | null;
  preferences: UserPreferences | null;
  resumeUrl: string | null;
  linkedInConnected: boolean;
  isLoading: boolean;
  error: string | null;

  fetchProfile: (userId: string) => Promise<void>;
  updateProfile: (userId: string, data: Partial<Pick<User, 'username' | 'email'>>) => Promise<void>;
  fetchPreferences: (userId: string) => Promise<void>;
  updatePreferences: (userId: string, data: Partial<UserPreferences>) => Promise<void>;
  fetchResume: (userId: string) => Promise<void>;
  uploadResume: (userId: string, file: File) => Promise<void>;
  setupTelegram: (userId: string, chatId: string) => Promise<void>;
  fetchLinkedInStatus: (userId: string) => Promise<void>;
  saveLinkedInAuth: (userId: string, file: File) => Promise<void>;
  clearLinkedInAuth: (userId: string) => Promise<void>;
}

export const useUserStore = create<UserState>((set) => ({
  profile: null,
  preferences: null,
  resumeUrl: null,
  linkedInConnected: false,
  isLoading: false,
  error: null,

  fetchProfile: async (userId) => {
    set({ isLoading: true, error: null });
    try {
      const profile = await usersApi.getProfile(userId);
      set({ profile, isLoading: false });
    } catch (err: unknown) {
      set({ isLoading: false, error: err instanceof Error ? err.message : 'Failed to load profile' });
    }
  },

  updateProfile: async (userId, data) => {
    set({ isLoading: true, error: null });
    try {
      const profile = await usersApi.updateProfile(userId, data);
      set({ profile, isLoading: false });
    } catch (err: unknown) {
      set({ isLoading: false, error: err instanceof Error ? err.message : 'Failed to update profile' });
      throw err;
    }
  },

  fetchPreferences: async (userId) => {
    set({ isLoading: true, error: null });
    try {
      const preferences = await usersApi.getPreferences(userId);
      set({ preferences, isLoading: false });
    } catch (err: unknown) {
      set({ isLoading: false, error: err instanceof Error ? err.message : 'Failed to load preferences' });
    }
  },

  updatePreferences: async (userId, data) => {
    set({ isLoading: true, error: null });
    try {
      const preferences = await usersApi.updatePreferences(userId, data);
      set({ preferences, isLoading: false });
    } catch (err: unknown) {
      set({ isLoading: false, error: err instanceof Error ? err.message : 'Failed to update preferences' });
      throw err;
    }
  },

  fetchResume: async (userId) => {
    try {
      const info = await usersApi.getResume(userId);
      set({ resumeUrl: info.url });
    } catch {
      // No resume yet — not an error state
    }
  },

  uploadResume: async (userId, file) => {
    set({ isLoading: true, error: null });
    try {
      const info = await usersApi.uploadResume(userId, file);
      set({ resumeUrl: info.url, isLoading: false });
    } catch (err: unknown) {
      set({ isLoading: false, error: err instanceof Error ? err.message : 'Upload failed' });
      throw err;
    }
  },

  setupTelegram: async (userId, chatId) => {
    set({ isLoading: true, error: null });
    try {
      await usersApi.setupTelegram(userId, chatId);
      set({ isLoading: false });
    } catch (err: unknown) {
      set({ isLoading: false, error: err instanceof Error ? err.message : 'Telegram setup failed' });
      throw err;
    }
  },

  fetchLinkedInStatus: async (userId) => {
    try {
      const status = await usersApi.getLinkedInAuth(userId);
      set({ linkedInConnected: status.connected });
    } catch {
      set({ linkedInConnected: false });
    }
  },

  saveLinkedInAuth: async (userId, file) => {
    set({ isLoading: true, error: null });
    try {
      await usersApi.saveLinkedInAuth(userId, file);
      set({ linkedInConnected: true, isLoading: false });
    } catch (err: unknown) {
      set({ isLoading: false, error: err instanceof Error ? err.message : 'Failed to save LinkedIn auth' });
      throw err;
    }
  },

  clearLinkedInAuth: async (userId) => {
    set({ isLoading: true, error: null });
    try {
      await usersApi.clearLinkedInAuth(userId);
      set({ linkedInConnected: false, isLoading: false });
    } catch (err: unknown) {
      set({ isLoading: false, error: err instanceof Error ? err.message : 'Failed to clear LinkedIn auth' });
      throw err;
    }
  },
}));
