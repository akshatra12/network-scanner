import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { scanService } from '../../services/scanService';
import { StatusBadge } from '../ui/Badge';

export default function RecentScans() {
  const [scans, setScans] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    scanService.getScans().then(d => { setScans(d.slice(0, 5)); setLoading(false); });
  }, []);

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-white">Recent Scans</h3>
        <Link to="/scans" className="text-cyber-cyan text-sm flex items-center gap-1 hover:gap-2 transition-all">
          View all <ArrowRight size={14} />
        </Link>
      </div>

      <div className="space-y-2">
        {loading ? (
          Array(4).fill(0).map((_, i) => (
            <div key={i} className="h-14 rounded-xl bg-white/3 animate-pulse" />
          ))
        ) : scans.map((scan, i) => (
          <motion.div
            key={scan.id}
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: i * 0.08 }}
            className="flex items-center gap-4 p-3 rounded-xl hover:bg-white/5 transition-colors group"
          >
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium text-white truncate font-mono">{scan.target}</span>
                {scan.status === 'running' && (
                  <span className="w-2 h-2 rounded-full bg-cyber-cyan animate-ping" />
                )}
              </div>
              <span className="text-xs text-gray-500">{scan.type}</span>
            </div>
            <div className="flex items-center gap-3">
              {scan.status === 'running' && (
                <div className="flex items-center gap-2">
                  <div className="w-16 h-1 rounded-full bg-white/10">
                    <div className="h-full rounded-full bg-cyber-cyan" style={{ width: `${scan.progress}%` }} />
                  </div>
                  <span className="text-xs text-gray-400">{scan.progress}%</span>
                </div>
              )}
              <StatusBadge status={scan.status} />
              {scan.findings > 0 && (
                <span className="text-xs text-gray-400">{scan.findings} findings</span>
              )}
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  );
}
