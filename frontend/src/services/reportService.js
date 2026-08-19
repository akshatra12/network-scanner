import { api, delay, USE_MOCK } from './apiClient';
import { mockReports } from './mockData';
import { mockDashboardStats, mockNetworkData } from './mockData';

let reports = [...mockReports];

export const reportService = {
  async getReports() {
    if (USE_MOCK) { await delay(400); return [...reports]; }
    const response = await api.get('/reports/');
    return response.data;
  },
  async generateReport(data) {
    if (USE_MOCK) {
      await delay(1200);
      const newReport = {
        id: reports.length + 1, name: data.name || 'Security Assessment',
        target: data.target, generatedAt: new Date().toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }),
        risk: 'medium', summary: 'Newly generated report', findings: 0,
      };
      reports.push(newReport);
      return newReport;
    }
    const response = await api.post('/reports/', data);
    return response.data;
  },
};

export const dashboardService = {
  async getStats() {
    if (USE_MOCK) { await delay(300); return mockDashboardStats; }
    const response = await api.get('/dashboard/stats/');
    return response.data;
  },
  async getNetworkData(timeframe = '24H') {
    if (USE_MOCK) { await delay(300); return mockNetworkData[timeframe] || mockNetworkData['24H']; }
    const response = await api.get('/dashboard/network/', { params: { timeframe } });
    return response.data;
  },
};
