import { create } from 'zustand';
import { authService } from '../services/authService';

export const useAuthStore = create((set) => ({
  user: authService.getCurrentUser(),
  isAuthenticated: authService.isAuthenticated(),
  isLoading: false,
  error: null,

  login: async (email, password) => {
    set({ isLoading: true, error: null });
    try {
      const { user } = await authService.login(email, password);
      set({ user, isAuthenticated: true, isLoading: false });
      return true;
    } catch (err) {
      set({ error: err.message || 'Login failed', isLoading: false });
      return false;
    }
  },

  register: async (name, email, password) => {
    set({ isLoading: true, error: null });
    try {
      const { user } = await authService.register(name, email, password);
      set({ user, isAuthenticated: true, isLoading: false });
      return true;
    } catch (err) {
      set({ error: err.message || 'Registration failed', isLoading: false });
      return false;
    }
  },

  logout: async () => {
    await authService.logout();
    set({ user: null, isAuthenticated: false });
  },

  clearError: () => set({ error: null }),
}));

export const useUIStore = create((set) => ({
  sidebarOpen: true,
  notificationsOpen: false,
  theme: 'dark',
  accentColor: 'cyan',
  animationIntensity: 'medium',

  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
  toggleNotifications: () => set((s) => ({ notificationsOpen: !s.notificationsOpen })),
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
  setAccentColor: (color) => set({ accentColor: color }),
  setAnimationIntensity: (intensity) => set({ animationIntensity: intensity }),
}));
