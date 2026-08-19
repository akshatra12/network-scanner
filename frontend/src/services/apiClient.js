import axios from 'axios';

const BASE_URL = import.meta.env.VITE_API_URL || '/api';
const USE_MOCK = true; // Toggle to false when Django backend is ready

const delay = (ms) => new Promise(resolve => setTimeout(resolve, ms));

const api = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 10000,
});

// Request interceptor — attach token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('reconx_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Response interceptor — handle 401
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('reconx_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export { api, delay, USE_MOCK };
