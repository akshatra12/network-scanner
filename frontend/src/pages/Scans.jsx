import { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Play, Square, Terminal, ChevronDown, ChevronUp, Zap } from 'lucide-react';
import { GlassCard } from '../components/ui/GlassCard';
import { Button } from '../components/ui/Button';
import { StatusBadge } from '../components/ui/Badge';
import { scanService } from '../services/scanService';
import { targetService } from '../services/targetService';
import { mockScanLogs } from '../services/mockData';
import { cn } from '../utils/cn';

const SCAN_TYPES = ['Port Scan', 'DNS Enumeration', 'Service Detection', 'Full Security Scan'];
const INTENSITIES = ['Stealth', 'Normal', 'Aggressive'];

function ScanProgress({ scan, onStop }) {
  const [logs, setLogs] = useState([]);
  const [logIdx, setLogIdx] = useState(0);
  const [progress, setProgress] = useState(0);
  const termRef = useRef();

  useEffect(() => {
    if (!scan) return;
    const interval = setInterval(() => {
      setProgress(p => Math.min(p + Math.random() * 3, 100));
      if (logIdx < mockScanLogs.length) {
        setLogs(prev => [...prev, mockScanLogs[logIdx]]);
        setLogIdx(i => i + 1);
      }
    }, 600);
    return () => clearInterval(interval);
  }, [scan, logIdx]);

  useEffect(() => {
    if (termRef.current) {
      termRef.current.scrollTop = termRef.current.scrollHeight;
    }
  }, [logs]);

  const getLogColor = (log) => {
    if (log.includes('[CRITICAL]') || log.includes('[FOUND]')) return 'text-cyber-cyan';
    if (log.includes('[WARN]')) return 'text-yellow-400';
    if (log.includes('[ERROR]')) return 'text-red-400';
    return 'text-gray-400';
  };

  return (
    <GlassCard className="p-6 border border-cyber-cyan/20">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-semibold text-white flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-cyber-cyan animate-ping" />
            Active Scan
          </h3>
          <p className="text-gray-500 text-sm font-mono">{scan.target}</p>
        </div>
        <Button variant="danger" icon={Square} onClick={onStop}>Stop</Button>
      </div>

      {/* Circular progress */}
      <div className="flex items-center justify-center mb-6">
        <div className="relative w-36 h-36">
          <svg className="w-full h-full -rotate-90" viewBox="0 0 36 36">
            <circle cx="18" cy="18" r="15.9" fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth="2" />
            <circle
              cx="18" cy="18" r="15.9" fill="none"
              stroke="#06b6d4" strokeWidth="2"
              strokeDasharray={`${progress} 100`}
              strokeLinecap="round"
            />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-3xl font-bold text-white font-mono">{Math.round(progress)}%</span>
            <span className="text-xs text-gray-500">{scan.type}</span>
          </div>
          {/* Scan ring */}
          <div className="absolute inset-2 rounded-full border border-cyber-cyan/20 animate-spin-slow" />
        </div>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        {[
          { label: 'Ports Found', value: Math.floor(progress / 7) },
          { label: 'Services', value: Math.floor(progress / 15) },
          { label: 'Findings', value: Math.floor(progress / 30) },
        ].map(stat => (
          <div key={stat.label} className="text-center glass rounded-xl p-3">
            <div className="text-xl font-bold text-cyber-cyan font-mono">{stat.value}</div>
            <div className="text-xs text-gray-500">{stat.label}</div>
          </div>
        ))}
      </div>

      {/* Terminal */}
      <div className="terminal h-44" ref={termRef}>
        {logs.map((log, i) => (
          <div key={i} className={cn('py-0.5', getLogColor(log))}>
            {log}
          </div>
        ))}
        {logs.length > 0 && <span className="text-cyber-cyan animate-pulse">▋</span>}
      </div>
    </GlassCard>
  );
}

export default function Scans() {
  const [scans, setScans] = useState([]);
  const [targets, setTargets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeScans, setActiveScans] = useState([]);
  const [form, setForm] = useState({ target: '', type: 'Port Scan', portRange: '1-65535', intensity: 'Normal', timeout: 30 });
  const [launching, setLaunching] = useState(false);

  useEffect(() => {
    Promise.all([scanService.getScans(), targetService.getTargets()]).then(([s, t]) => {
      setScans(s);
      setTargets(t);
      setLoading(false);
    });
  }, []);

  const handleLaunch = async (e) => {
    e.preventDefault();
    if (!form.target) return;
    setLaunching(true);
    const scan = await scanService.startScan(form);
    setLaunching(false);
    setActiveScans(prev => [...prev, scan]);
    setScans(prev => [scan, ...prev]);
  };

  const handleStop = (scanId) => {
    setActiveScans(prev => prev.filter(s => s.id !== scanId));
    setScans(prev => prev.map(s => s.id === scanId ? { ...s, status: 'completed' } : s));
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white mb-1">Security Scans</h2>
        <p className="text-gray-500 text-sm">Configure and launch security scans across your targets</p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Scan Configuration */}
        <GlassCard className="p-6">
          <h3 className="text-lg font-semibold text-white mb-5 flex items-center gap-2">
            <Zap size={18} className="text-cyber-cyan" />
            Launch Security Scan
          </h3>
          <form onSubmit={handleLaunch} className="space-y-4">
            <div>
              <label className="block text-sm text-gray-400 mb-1.5">Select Target</label>
              <select
                className="input-base"
                value={form.target}
                onChange={e => setForm(f => ({ ...f, target: e.target.value }))}
                required
              >
                <option value="">-- Select a target --</option>
                {targets.map(t => (
                  <option key={t.id} value={t.name}>{t.name} ({t.type})</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm text-gray-400 mb-1.5">Scan Type</label>
              <div className="grid grid-cols-2 gap-2">
                {SCAN_TYPES.map(type => (
                  <button
                    key={type} type="button"
                    onClick={() => setForm(f => ({ ...f, type }))}
                    className={cn(
                      'px-3 py-2.5 rounded-xl text-sm font-medium border transition-all text-left',
                      form.type === type
                        ? 'border-cyber-cyan/50 bg-cyber-cyan/10 text-cyber-cyan'
                        : 'border-white/10 text-gray-400 hover:border-white/20'
                    )}
                  >
                    {type}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1.5">Port Range</label>
                <input className="input-base" value={form.portRange} onChange={e => setForm(f => ({ ...f, portRange: e.target.value }))} placeholder="1-65535" />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1.5">Timeout (s)</label>
                <input type="number" className="input-base" value={form.timeout} onChange={e => setForm(f => ({ ...f, timeout: e.target.value }))} />
              </div>
            </div>

            <div>
              <label className="block text-sm text-gray-400 mb-1.5">Scan Intensity</label>
              <div className="flex gap-2">
                {INTENSITIES.map(i => (
                  <button
                    key={i} type="button"
                    onClick={() => setForm(f => ({ ...f, intensity: i }))}
                    className={cn(
                      'flex-1 py-2 rounded-xl text-xs font-medium border transition-all',
                      form.intensity === i ? 'border-cyber-cyan/50 bg-cyber-cyan/10 text-cyber-cyan' : 'border-white/10 text-gray-400'
                    )}
                  >
                    {i}
                  </button>
                ))}
              </div>
            </div>

            <motion.button
              type="submit"
              disabled={launching || !form.target}
              whileHover={{ scale: 1.01 }}
              whileTap={{ scale: 0.98 }}
              className="w-full py-4 rounded-xl font-bold text-base transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-3"
              style={{
                background: 'linear-gradient(135deg, rgba(6,182,212,0.2), rgba(139,92,246,0.2))',
                border: '1px solid rgba(6,182,212,0.4)',
                boxShadow: '0 0 30px rgba(6,182,212,0.3)',
                color: '#06b6d4',
              }}
            >
              {launching ? (
                <><div className="w-5 h-5 border-2 border-cyber-cyan border-t-transparent rounded-full animate-spin" /> INITIALIZING...</>
              ) : (
                <><Play size={18} /> START SCAN</>
              )}
            </motion.button>
          </form>
        </GlassCard>

        {/* Active Scan or Scan History */}
        <div className="space-y-4">
          {activeScans.length > 0 ? (
            activeScans.map(scan => (
              <ScanProgress key={scan.id} scan={scan} onStop={() => handleStop(scan.id)} />
            ))
          ) : (
            <GlassCard className="p-6">
              <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                <Terminal size={18} className="text-gray-400" />
                Recent Scans
              </h3>
              <div className="space-y-2">
                {loading ? Array(4).fill(0).map((_, i) => <div key={i} className="h-14 rounded-xl bg-white/3 animate-pulse" />) :
                  scans.slice(0, 6).map((scan, i) => (
                    <motion.div
                      key={scan.id}
                      initial={{ opacity: 0, x: 10 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: i * 0.07 }}
                      className="flex items-center gap-4 p-3 rounded-xl glass hover:bg-white/5 transition-colors"
                    >
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-white font-mono truncate">{scan.target}</p>
                        <p className="text-xs text-gray-500">{scan.type}</p>
                      </div>
                      {scan.status === 'running' && (
                        <div className="flex items-center gap-2">
                          <div className="w-16 h-1 rounded-full bg-white/10">
                            <div className="h-full rounded-full bg-cyber-cyan transition-all" style={{ width: `${scan.progress}%` }} />
                          </div>
                          <span className="text-xs text-gray-400">{scan.progress}%</span>
                        </div>
                      )}
                      <StatusBadge status={scan.status} />
                      {scan.findings > 0 && (
                        <span className="text-xs text-orange-400 font-mono">{scan.findings}</span>
                      )}
                    </motion.div>
                  ))
                }
              </div>
            </GlassCard>
          )}
        </div>
      </div>
    </div>
  );
}
