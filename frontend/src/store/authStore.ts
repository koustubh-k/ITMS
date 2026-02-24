import { create } from "zustand";
import { authApi } from "@/lib/api";

interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  avatar_url?: string;
  is_active: boolean;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (
    email: string,
    password: string,
    fullName: string,
    role: string,
  ) => Promise<void>;
  logout: () => Promise<void>;
  fetchUser: (force?: boolean) => Promise<void>;
}

let fetchUserPromise: Promise<void> | null = null;
let authBootstrapped = false;

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: false,
  isLoading: true,

  login: async (email: string, password: string) => {
    try {
      await authApi.login(email, password);
      const { data } = await authApi.me();
      set({ user: data, isAuthenticated: true });
    } catch (error) {
      throw error;
    }
  },

  register: async (
    email: string,
    password: string,
    fullName: string,
    role: string,
  ) => {
    try {
      await authApi.register({ email, password, full_name: fullName, role });
      // Auto-login after registration
      await authApi.login(email, password);
      const { data } = await authApi.me();
      set({ user: data, isAuthenticated: true });
    } catch (error) {
      throw error;
    }
  },

  logout: async () => {
    try {
      await authApi.logout();
    } catch (error) {
      console.error("Logout error:", error);
    } finally {
      authBootstrapped = true;
      set({ user: null, isAuthenticated: false });
    }
  },

  fetchUser: async (force = false) => {
    if (!force && authBootstrapped) {
      set({ isLoading: false });
      return;
    }

    if (fetchUserPromise) {
      await fetchUserPromise;
      return;
    }

    fetchUserPromise = (async () => {
      try {
        const { data } = await authApi.me();
        set({ user: data, isAuthenticated: true });
      } catch (error) {
        set({ user: null, isAuthenticated: false });
      } finally {
        authBootstrapped = true;
        set({ isLoading: false });
      }
    })();

    try {
      await fetchUserPromise;
    } finally {
      fetchUserPromise = null;
    }
  },
}));
