import { motion } from 'framer-motion';
import { TrendingUp, TrendingDown, Shield, Scan, AlertTriangle, Target } from 'lucide-react';
import { GlassCard } from '../ui/GlassCard';
import { useCountUp } from '../../hooks/useCountUp';
import { cn } from '../../utils/cn';

const iconMap = {
  targets: Target,
  scans: Scan,
  findings: Shield,
  threats: AlertTriangle,
};

export function KPICard({ title, value, subtitle, change, changeLabel, icon, color = 'cyan', index = 0 }) {
  const count = useCountUp(value, 1200);
  const Icon = iconMap[icon] || Shield;

  const colorConfig = {
    cyan: { text: 'text-cyber-cyan', bg: 'bg-cyber-cyan/10', border: 'border-cyber-cyan/20', glow: 'shadow-neon-cyan' },
    purple: { text: 'text-purple-400', bg: 'bg-purple-500/10', border: 'border-purple-500/20', glow: 'shadow-neon-purple' },
    red: { text: 'text-red-400', bg: 'bg-red-500/10', border: 'border-red-500/20', glow: 'shadow-neon-red' },
    green: { text: 'text-green-400', bg: 'bg-green-500/10', border: 'border-green-500/20', glow: 'shadow-neon-green' },
  };

  const c = colorConfig[color];
  const isPositive = change > 0;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.1, duration: 0.5 }}
      whileHover={{ y: -4, transition: { duration: 0.2 } }}
    >
      <GlassCard className={cn('p-6 border', c.border, 'hover:' + c.glow, 'transition-shadow duration-300')}>
        <div className="flex items-start justify-between mb-4">
          <div className={cn('p-2.5 rounded-xl', c.bg)}>
            <Icon size={20} className={c.text} />
          </div>
          {change !== undefined && (
            <div className={cn(
              'flex items-center gap-1 text-xs font-medium px-2 py-1 rounded-lg',
              isPositive ? 'text-green-400 bg-green-500/10' : 'text-red-400 bg-red-500/10'
            )}>
              {isPositive ? <TrendingUp size={12} /> : <TrendingDown size={12} />}
              {Math.abs(change)}%
            </div>
          )}
        </div>

        <div className="mb-1">
          <span className={cn('text-4xl font-bold font-mono', c.text)}>{count.toString().padStart(2, '0')}</span>
        </div>

        {subtitle && <p className="text-gray-400 text-sm mb-1">{subtitle}</p>}
        <p className="text-gray-500 text-xs">{title}</p>

        {changeLabel && (
          <p className="text-xs text-gray-500 mt-2">{changeLabel}</p>
        )}
      </GlassCard>
    </motion.div>
  );
}
