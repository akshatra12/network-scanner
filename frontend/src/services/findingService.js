import { api, delay, USE_MOCK } from './apiClient';
import { mockFindings } from './mockData';

let findings = [...mockFindings];

export const findingService = {
  async getFindings(filters = {}) {
    if (USE_MOCK) {
      await delay(400);
      let result = [...findings];
      if (filters.severity) result = result.filter(f => f.severity === filters.severity);
      if (filters.status) result = result.filter(f => f.status === filters.status);
      if (filters.target) result = result.filter(f => f.target === filters.target);
      return result;
    }
    const response = await api.get('/findings/', { params: filters });
    return response.data;
  },

  async getFinding(id) {
    if (USE_MOCK) { await delay(200); return findings.find(f => f.id === id); }
    const response = await api.get(`/findings/${id}/`);
    return response.data;
  },

  async updateFinding(id, data) {
    if (USE_MOCK) {
      await delay(400);
      findings = findings.map(f => f.id === id ? { ...f, ...data } : f);
      return findings.find(f => f.id === id);
    }
    const response = await api.patch(`/findings/${id}/`, data);
    return response.data;
  },

  async resolveFinding(id) {
    return this.updateFinding(id, { status: 'resolved' });
  },
};
