import { motion } from 'framer-motion';
import { GlassCard } from '../components/ui/GlassCard';
import { mockActivityLogs } from '../services/mockData';
import { cn } from '../utils/cn';
import { Shield, Scan, Target, User, FileText, AlertTriangle, CheckCircle, XCircle } from 'lucide-react';

const logConfig = {
  scan_complete: { icon: CheckCircle, color: 'text-green-400', dotColor: 'bg-green-400', label: 'SCAN COMPLETE' },
  finding_critical: { icon: AlertTriangle, color: 'text-red-400', dotColor: 'bg-red-400', label: 'CRITICAL FINDING' },
  finding_medium: { icon: AlertTriangle, color: 'text-yellow-400', dotColor: 'bg-yellow-400', label: 'MEDIUM FINDING' },
  target_added: { icon: Target, color: 'text-cyber-cyan', dotColor: 'bg-cyber-cyan', label: 'TARGET ADDED' },
  user_login: { icon: User, color: 'text-purple-400', dotColor: 'bg-purple-400', label: 'USER LOGIN' },
  scan_started: { icon: Scan, color: 'text-blue-400', dotColor: 'bg-blue-400', label: 'SCAN STARTED' },
  report_generated: { icon: FileText, color: 'text-gray-400', dotColor: 'bg-gray-400', label: 'REPORT GENERATED' },
  scan_failed: { icon: XCircle, color: 'text-orange-400', dotColor: 'bg-orange-400', label: 'SCAN FAILED' },
};

export default function Activity() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white mb-1">Activity Logs</h2>
        <p className="text-gray-500 text-sm">Real-time SOC event timeline and audit trail</p>
      </div>

      <div className="flex gap-6">
        {/* Timeline */}
        <div className="flex-1">
          <GlassCard className="p-6">
            <div className="relative">
              {/* Vertical line */}
              <div className="absolute left-4 top-2 bottom-2 w-px bg-white/10" />

              <div className="space-y-1">
                {mockActivityLogs.map((log, i) => {
                  const config = logConfig[log.type] || logConfig.scan_complete;
                  const Icon = config.icon;

                  return (
                    <motion.div
                      key={log.id}
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: i * 0.06 }}
                      className="flex gap-4 pl-0 hover:bg-white/3 rounded-xl p-3 transition-colors group"
                    >
                      {/* Node */}
                      <div className="relative flex-shrink-0 mt-1">
                        <div className={cn('w-8 h-8 rounded-xl flex items-center justify-center z-10 relative', config.dotColor + '/20')}>
                          <Icon size={14} className={config.color} />
                        </div>
                      </div>

                      {/* Content */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-3 mb-0.5">
                          <span className={cn('text-xs font-bold tracking-wide', config.color)}>{config.label}</span>
                          <span className="text-xs text-gray-600 font-mono">{log.time}</span>
                        </div>
                        <p className="text-sm text-gray-300">{log.message}</p>
                      </div>
                    </motion.div>
                  );
                })}
              </div>
            </div>
          </GlassCard>
        </div>

        {/* Stats sidebar */}
        <div className="w-64 space-y-4">
          <GlassCard className="p-4">
            <h3 className="text-sm font-semibold text-white mb-3">Event Summary</h3>
            <div className="space-y-3">
              {[
                { label: 'Scans Completed', value: 4, color: 'text-green-400' },
                { label: 'Critical Findings', value: 2, color: 'text-red-400' },
                { label: 'Targets Added', value: 1, color: 'text-cyber-cyan' },
                { label: 'Scans Failed', value: 1, color: 'text-orange-400' },
                { label: 'User Events', value: 1, color: 'text-purple-400' },
                { label: 'Reports', value: 1, color: 'text-gray-400' },
              ].map(s => (
                <div key={s.label} className="flex items-center justify-between">
                  <span className="text-xs text-gray-500">{s.label}</span>
                  <span className={cn('text-sm font-bold font-mono', s.color)}>{s.value}</span>
                </div>
              ))}
            </div>
          </GlassCard>

          <GlassCard className="p-4">
            <h3 className="text-sm font-semibold text-white mb-3">Today's Activity</h3>
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-gray-500">Events</span>
                <span className="text-white font-mono">{mockActivityLogs.length}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-500">Alerts</span>
                <span className="text-red-400 font-mono">3</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-gray-500">Analyst</span>
                <span className="text-white">Alex Chen</span>
              </div>
            </div>
          </GlassCard>
        </div>
      </div>
    </div>
  );
}
