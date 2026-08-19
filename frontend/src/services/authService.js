import { api, delay, USE_MOCK } from './apiClient';

const MOCK_USER = {
  id: 1,
  name: 'Alex Chen',
  email: 'alex.chen@reconx.io',
  role: 'Senior Analyst',
  avatar: null,
  twoFactorEnabled: false,
};

export const authService = {
  async login(email, password) {
    if (USE_MOCK) {
      await delay(800);
      if (email && password) {
        const token = 'mock_jwt_token_' + Date.now();
        localStorage.setItem('reconx_token', token);
        localStorage.setItem('reconx_user', JSON.stringify(MOCK_USER));
        return { user: MOCK_USER, token };
      }
      throw new Error('Invalid credentials');
    }
    const response = await api.post('/auth/login/', { email, password });
    const { user, token } = response.data;
    localStorage.setItem('reconx_token', token);
    localStorage.setItem('reconx_user', JSON.stringify(user));
    return { user, token };
  },

  async register(name, email, password) {
    if (USE_MOCK) {
      await delay(800);
      const token = 'mock_jwt_token_' + Date.now();
      const user = { ...MOCK_USER, name, email };
      localStorage.setItem('reconx_token', token);
      localStorage.setItem('reconx_user', JSON.stringify(user));
      return { user, token };
    }
    const response = await api.post('/auth/register/', { name, email, password });
    return response.data;
  },

  async logout() {
    localStorage.removeItem('reconx_token');
    localStorage.removeItem('reconx_user');
    if (!USE_MOCK) {
      await api.post('/auth/logout/').catch(() => {});
    }
  },

  getCurrentUser() {
    const user = localStorage.getItem('reconx_user');
    return user ? JSON.parse(user) : null;
  },

  isAuthenticated() {
    return !!localStorage.getItem('reconx_token');
  },
};
