import { useEffect, useState, Suspense, lazy } from 'react';
import { motion } from 'framer-motion';
import { GlassCard } from '../components/ui/GlassCard';
import { SystemStatus } from '../components/ui/StatusIndicator';
import { KPICard } from '../components/dashboard/KPICard';
import NetworkChart from '../components/dashboard/NetworkChart';
import RecentScans from '../components/dashboard/RecentScans';
import { dashboardService } from '../services/reportService';
import { mockThreatEvents } from '../services/mockData';

const ThreatGlobe = lazy(() => import('../components/dashboard/ThreatGlobe'));

export default function Dashboard() {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    dashboardService.getStats().then(setStats);
  }, []);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white mb-1">Security Overview</h2>
          <p className="text-gray-500 text-sm">Real-time visibility across your monitored infrastructure.</p>
        </div>
        <SystemStatus operational={true} />
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KPICard
          title="Monitored Targets"
          value={stats?.totalTargets || 24}
          change={stats?.targetsChange}
          icon="targets"
          color="cyan"
          index={0}
        />
        <KPICard
          title="Active Security Scans"
          value={stats?.activeScans || 7}
          subtitle={`${stats?.runningScans || 3} Running`}
          icon="scans"
          color="purple"
          index={1}
        />
        <KPICard
          title="Total Findings"
          value={stats?.totalFindings || 42}
          change={stats?.findingsChange}
          icon="findings"
          color="green"
          index={2}
        />
        <KPICard
          title="Critical Findings"
          value={stats?.criticalThreats || 5}
          subtitle="Requires Attention"
          icon="threats"
          color="red"
          index={3}
        />
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Threat Intelligence Globe */}
        <GlassCard className="xl:col-span-2 p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-lg font-semibold text-white">Threat Intelligence</h3>
              <p className="text-gray-500 text-sm">Global attack surface and active threat vectors</p>
            </div>
            <div className="flex gap-2">
              {mockThreatEvents.map(e => (
                <div key={e.region} className="text-center">
                  <div className="text-xs font-bold text-white">{e.events}</div>
                  <div className="text-xs text-gray-500 whitespace-nowrap">{e.region}</div>
                </div>
              ))}
            </div>
          </div>
          <Suspense fallback={<div className="h-64 flex items-center justify-center text-gray-500">Loading 3D...</div>}>
            <ThreatGlobe height={320} />
          </Suspense>
        </GlassCard>

        {/* Recent Scans */}
        <GlassCard className="p-6">
          <RecentScans />
        </GlassCard>
      </div>

      {/* Network Activity Chart */}
      <GlassCard className="p-6">
        <NetworkChart />
      </GlassCard>

      {/* Threat Event Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {mockThreatEvents.map((event, i) => (
          <motion.div
            key={event.region}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.1 + 0.5 }}
          >
            <GlassCard className="p-4 border border-white/8">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-gray-400 font-mono">{event.region}</span>
                <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                  event.severity === 'critical' ? 'bg-red-500/20 text-red-400' :
                  event.severity === 'high' ? 'bg-orange-500/20 text-orange-400' : 'bg-yellow-500/20 text-yellow-400'
                }`}>
                  {event.severity.toUpperCase()}
                </span>
              </div>
              <div className="text-2xl font-bold text-white font-mono">{event.events}</div>
              <div className="text-xs text-gray-500">Active Events</div>
            </GlassCard>
          </motion.div>
        ))}
      </div>
    </div>
  );
}
