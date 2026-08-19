import { api, delay, USE_MOCK } from './apiClient';
import { mockScans } from './mockData';

let scans = [...mockScans];

export const scanService = {
  async getScans() {
    if (USE_MOCK) { await delay(400); return [...scans]; }
    const response = await api.get('/scans/');
    return response.data;
  },

  async getScan(id) {
    if (USE_MOCK) { await delay(200); return scans.find(s => s.id === id); }
    const response = await api.get(`/scans/${id}/`);
    return response.data;
  },

  async startScan(data) {
    if (USE_MOCK) {
      await delay(800);
      const newScan = {
        id: scans.length + 1, target: data.target, type: data.type,
        status: 'running', findings: 0, startedAt: new Date().toISOString(), duration: null, progress: 0,
      };
      scans.push(newScan);
      return newScan;
    }
    const response = await api.post('/scans/', data);
    return response.data;
  },

  async stopScan(id) {
    if (USE_MOCK) {
      await delay(400);
      scans = scans.map(s => s.id === id ? { ...s, status: 'stopped' } : s);
      return scans.find(s => s.id === id);
    }
    const response = await api.post(`/scans/${id}/stop/`);
    return response.data;
  },
};
