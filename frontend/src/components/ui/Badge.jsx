import { cn } from '../../utils/cn';

const severityConfig = {
  critical: { label: 'CRITICAL', class: 'badge-critical' },
  high: { label: 'HIGH', class: 'badge-high' },
  medium: { label: 'MEDIUM', class: 'badge-medium' },
  low: { label: 'LOW', class: 'badge-low' },
  info: { label: 'INFO', class: 'badge-info' },
  informational: { label: 'INFO', class: 'badge-info' },
};

const statusConfig = {
  online: { label: 'ONLINE', class: 'bg-green-500/20 text-green-400 border-green-500/30' },
  offline: { label: 'OFFLINE', class: 'bg-gray-500/20 text-gray-400 border-gray-500/30' },
  running: { label: 'RUNNING', class: 'bg-cyan-500/20 text-cyan-400 border-cyan-500/30' },
  completed: { label: 'COMPLETED', class: 'bg-green-500/20 text-green-400 border-green-500/30' },
  failed: { label: 'FAILED', class: 'bg-red-500/20 text-red-400 border-red-500/30' },
  pending: { label: 'PENDING', class: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30' },
  open: { label: 'OPEN', class: 'bg-red-500/20 text-red-400 border-red-500/30' },
  resolved: { label: 'RESOLVED', class: 'bg-green-500/20 text-green-400 border-green-500/30' },
  'in-review': { label: 'IN REVIEW', class: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30' },
  critical: { label: 'CRITICAL', class: 'bg-red-500/20 text-red-400 border-red-500/30' },
  high: { label: 'HIGH', class: 'bg-orange-500/20 text-orange-400 border-orange-500/30' },
  medium: { label: 'MEDIUM', class: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30' },
  low: { label: 'LOW', class: 'bg-blue-500/20 text-blue-400 border-blue-500/30' },
};

export function Badge({ type = 'status', value, className }) {
  const config = type === 'severity'
    ? (severityConfig[value] || severityConfig.info)
    : (statusConfig[value] || { label: value?.toUpperCase() || 'UNKNOWN', class: 'bg-gray-500/20 text-gray-400 border-gray-500/30' });

  return (
    <span className={cn(
      'inline-flex items-center px-2.5 py-0.5 rounded-lg text-xs font-bold uppercase tracking-wide border',
      config.class,
      className
    )}>
      {config.label}
    </span>
  );
}

export function SeverityBadge({ severity }) {
  return <Badge type="severity" value={severity} />;
}

export function StatusBadge({ status }) {
  return <Badge type="status" value={status} />;
}
