import { cn } from '../../utils/cn';

export function StatusIndicator({ status, label, size = 'sm', showLabel = true }) {
  const statusMap = {
    online: 'status-online',
    offline: 'status-offline',
    running: 'status-running',
    warning: 'status-warning',
    critical: 'status-critical',
    completed: 'status-online',
    failed: 'status-critical',
    pending: 'status-warning',
  };

  const sizeMap = {
    xs: 'w-1.5 h-1.5',
    sm: 'w-2 h-2',
    md: 'w-3 h-3',
  };

  return (
    <div className="flex items-center gap-2">
      <div className={cn('rounded-full flex-shrink-0', sizeMap[size], statusMap[status] || 'bg-gray-500')}>
        {(status === 'running' || status === 'online') && (
          <div className={cn('rounded-full animate-ping opacity-75', sizeMap[size], statusMap[status] || 'bg-gray-500')} />
        )}
      </div>
      {showLabel && label && <span className="text-xs text-gray-400">{label}</span>}
    </div>
  );
}

export function SystemStatus({ operational = true }) {
  return (
    <div className="flex items-center gap-2 glass px-3 py-1.5 rounded-full">
      <div className={cn('w-2 h-2 rounded-full', operational ? 'bg-cyber-green animate-pulse' : 'bg-cyber-red')}>
      </div>
      <span className={cn('text-xs font-medium', operational ? 'text-green-400' : 'text-red-400')}>
        {operational ? '● SYSTEM OPERATIONAL' : '● SYSTEM DEGRADED'}
      </span>
    </div>
  );
}

export function Loader({ size = 'md', color = 'cyan' }) {
  const sizeMap = { sm: 'h-4 w-4', md: 'h-8 w-8', lg: 'h-12 w-12', xl: 'h-16 w-16' };
  const colorMap = { cyan: 'border-cyber-cyan', purple: 'border-cyber-purple', white: 'border-white' };

  return (
    <div className={cn('rounded-full border-2 border-transparent animate-spin', sizeMap[size], colorMap[color])}
      style={{ borderTopColor: 'currentColor' }}
    />
  );
}

export function PageLoader() {
  return (
    <div className="flex items-center justify-center h-64">
      <div className="text-center">
        <Loader size="lg" />
        <p className="text-gray-500 text-sm mt-4">Loading...</p>
      </div>
    </div>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      {Icon && (
        <div className="w-16 h-16 rounded-2xl glass flex items-center justify-center mb-4">
          <Icon size={28} className="text-gray-500" />
        </div>
      )}
      <h3 className="text-lg font-semibold text-white mb-2">{title}</h3>
      <p className="text-gray-500 text-sm max-w-sm mb-6">{description}</p>
      {action}
    </div>
  );
}
