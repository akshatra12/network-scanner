import { api, delay, USE_MOCK } from './apiClient';
import { mockTargets } from './mockData';

let targets = [...mockTargets];

export const targetService = {
  async getTargets(filters = {}) {
    if (USE_MOCK) {
      await delay(400);
      let result = [...targets];
      if (filters.status) result = result.filter(t => t.status === filters.status);
      if (filters.risk) result = result.filter(t => t.risk === filters.risk);
      if (filters.search) result = result.filter(t => t.name.includes(filters.search) || t.description?.includes(filters.search));
      return result;
    }
    const response = await api.get('/targets/', { params: filters });
    return response.data;
  },

  async getTarget(id) {
    if (USE_MOCK) {
      await delay(200);
      return targets.find(t => t.id === id);
    }
    const response = await api.get(`/targets/${id}/`);
    return response.data;
  },

  async createTarget(data) {
    if (USE_MOCK) {
      await delay(600);
      const newTarget = {
        id: targets.length + 1,
        ...data,
        status: 'online',
        lastScan: 'Never',
        findings: 0,
        risk: 'unknown',
      };
      targets.push(newTarget);
      return newTarget;
    }
    const response = await api.post('/targets/', data);
    return response.data;
  },

  async updateTarget(id, data) {
    if (USE_MOCK) {
      await delay(400);
      targets = targets.map(t => t.id === id ? { ...t, ...data } : t);
      return targets.find(t => t.id === id);
    }
    const response = await api.patch(`/targets/${id}/`, data);
    return response.data;
  },

  async deleteTarget(id) {
    if (USE_MOCK) {
      await delay(400);
      targets = targets.filter(t => t.id !== id);
      return { success: true };
    }
    await api.delete(`/targets/${id}/`);
  },
};
