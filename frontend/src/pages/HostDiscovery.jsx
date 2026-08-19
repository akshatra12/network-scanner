import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Radio, Play, Square, Wifi, WifiOff, Monitor, Server, Globe,
  AlertTriangle, Clock, RefreshCw, Download, ChevronRight
} from 'lucide-react';
import { GlassCard } from '../components/ui/GlassCard';
import { Button } from '../components/ui/Button';
import { cn } from '../utils/cn';

// Simulate host discovery — generates realistic fake hosts for a subnet
function simulateHostDiscovery(range, onHost, onComplete) {
  const base = range.split('/')[0].split('.');
  const subnet = base.slice(0, 3).join('.');
  const totalHosts = 254;
  const activeCount = Math.floor(Math.random() * 12) + 4; // 4–16 active hosts

  // Pick random host IPs to be "active"
  const activeHostNums = new Set();
  while (activeHostNums.size < activeCount) {
    activeHostNums.add(Math.floor(Math.random() * 253) + 1);
  }

  const hostTypes = [
    { type: 'router', label: 'Router/Gateway', ports: [22, 23, 80, 443], ttl: 64 },
    { type: 'server', label: 'Linux Server', ports: [22, 80, 443], ttl: 64 },
    { type: 'server', label: 'Windows Server', ports: [445, 3389, 80], ttl: 128 },
    { type: 'workstation', label: 'Windows PC', ports: [445, 3389], ttl: 128 },
    { type: 'workstation', label: 'Linux Desktop', ports: [22], ttl: 64 },
    { type: 'device', label: 'Network Device', ports: [80, 161], ttl: 255 },
    { type: 'device', label: 'IoT Device', ports: [80, 8080], ttl: 64 },
    { type: 'printer', label: 'Printer', ports: [631, 9100], ttl: 64 },
  ];

  let scanned = 0;
  const activeHostArr = Array.from(activeHostNums);

  const interval = setInterval(() => {
    scanned += Math.floor(Math.random() * 8) + 3;
    const progress = Math.min((scanned / totalHosts) * 100, 100);

    // Check if any active host falls in this range
    activeHostArr.forEach(hostNum => {
      if (hostNum <= scanned && !window._discoveredHosts?.has(hostNum)) {
        if (!window._discoveredHosts) window._discoveredHosts = new Set();
        window._discoveredHosts.add(hostNum);
        const template = hostTypes[Math.floor(Math.random() * hostTypes.length)];
        const latency = Math.floor(Math.random() * 8) + 1;
        onHost({
          ip: `${subnet}.${hostNum}`,
          status: 'up',
          latency,
          ttl: template.ttl,
          type: template.type,
          label: template.label,
          openPorts: template.ports,
          macAddress: Array.from({ length: 6 }, () =>
            Math.floor(Math.random() * 256).toString(16).padStart(2, '0')
          ).join(':').toUpperCase(),
          discoveredAt: new Date().toLocaleTimeString(),
        });
      }
    });

    if (scanned >= totalHosts) {
      clearInterval(interval);
      window._discoveredHosts = null;
      onComplete(progress);
    } else {
      onComplete(progress, false);
    }
  }, 300);

  return () => { clearInterval(interval); window._discoveredHosts = null; };
}

const HOST_TYPE_ICONS = {
  router: Globe,
  server: Server,
  workstation: Monitor,
  device: Wifi,
  printer: Monitor,
};

const HOST_TYPE_COLORS = {
  router: '#f59e0b',
  server: '#06b6d4',
  workstation: '#8b5cf6',
  device: '#10b981',
  printer: '#6b7280',
};

function HostCard({ host, index }) {
  const Icon = HOST_TYPE_ICONS[host.type] || Monitor;
  const color = HOST_TYPE_COLORS[host.type] || '#06b6d4';

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.8, y: 20 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      transition={{ duration: 0.4, type: 'spring', bounce: 0.3 }}
    >
      <GlassCard className="p-4 border border-white/10 hover:border-white/20 transition-all">
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center gap-2">
            <div
              className="w-8 h-8 rounded-xl flex items-center justify-center"
              style={{ background: `${color}20`, border: `1px solid ${color}30` }}
            >
              <Icon size={15} style={{ color }} />
            </div>
            <div>
              <p className="font-mono text-sm font-bold text-white">{host.ip}</p>
              <p className="text-xs text-gray-500">{host.label}</p>
            </div>
          </div>
          {/* Alive indicator */}
          <div className="flex items-center gap-1.5 px-2 py-1 rounded-full bg-green-500/10 border border-green-500/20">
            <div className="w-1.5 h-1.5 rounded-full bg-green-400 animate-pulse" />
            <span className="text-xs text-green-400 font-medium">UP</span>
          </div>
        </div>

        <div className="space-y-1.5 text-xs">
          <div className="flex justify-between">
            <span className="text-gray-500">Latency</span>
            <span className="text-cyber-cyan font-mono">{host.latency}ms</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-500">TTL</span>
            <span className="text-gray-300 font-mono">{host.ttl}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-500">MAC</span>
            <span className="text-gray-400 font-mono text-xs">{host.macAddress}</span>
          </div>
          <div className="flex justify-between items-start">
            <span className="text-gray-500">Open Ports</span>
            <div className="flex gap-1 flex-wrap justify-end">
              {host.openPorts.map(p => (
                <span key={p} className="px-1.5 py-0.5 rounded bg-white/8 text-gray-300 font-mono">{p}</span>
              ))}
            </div>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-500">Found at</span>
            <span className="text-gray-400">{host.discoveredAt}</span>
          </div>
        </div>
      </GlassCard>
    </motion.div>
  );
}

const DISCOVERY_LOGS = [
  ip => `[INFO] Starting ICMP echo sweep on ${ip}`,
  ip => `[INFO] ARP scan enabled for local subnet`,
  ip => `[SEND] Sending probe packets...`,
  ip => `[INFO] TCP SYN probing ports 22, 80, 443`,
  ip => `[INFO] UDP probing port 53, 161`,
];

export default function HostDiscovery() {
  const [range, setRange] = useState('');
  const [scanning, setScanning] = useState(false);
  const [progress, setProgress] = useState(0);
  const [hosts, setHosts] = useState([]);
  const [logs, setLogs] = useState([]);
  const [scanComplete, setScanComplete] = useState(false);
  const [scanMethod, setScanMethod] = useState('ICMP+ARP');
  const termRef = useRef();
  const stopRef = useRef();

  useEffect(() => {
    if (termRef.current) {
      termRef.current.scrollTop = termRef.current.scrollHeight;
    }
  }, [logs]);

  const addLog = (msg, type = 'info') => {
    setLogs(prev => [...prev, { msg, type, time: new Date().toLocaleTimeString() }]);
  };

  const handleStart = (e) => {
    e.preventDefault();
    if (!range) return;

    // Reset state
    setHosts([]);
    setLogs([]);
    setProgress(0);
    setScanComplete(false);
    setScanning(true);

    addLog(`Starting host discovery on ${range}`, 'info');
    addLog(`Method: ${scanMethod}`, 'info');
    addLog(`Timeout: 2000ms per host`, 'info');

    // Add initial logs with small delays
    DISCOVERY_LOGS.forEach((logFn, i) => {
      setTimeout(() => addLog(logFn(range), 'info'), i * 400);
    });

    const stop = simulateHostDiscovery(
      range,
      (host) => {
        setHosts(prev => [...prev, host]);
        addLog(`[FOUND] ${host.ip} — ${host.label} (${host.latency}ms)`, 'found');
      },
      (pct, done = true) => {
        setProgress(pct);
        if (done) {
          setScanning(false);
          setScanComplete(true);
          addLog(`Scan complete. Discovery finished.`, 'complete');
        }
      }
    );

    stopRef.current = stop;
  };

  const handleStop = () => {
    if (stopRef.current) stopRef.current();
    setScanning(false);
    addLog('Scan stopped by user.', 'warn');
  };

  const handleReset = () => {
    setHosts([]);
    setLogs([]);
    setProgress(0);
    setScanComplete(false);
    setScanning(false);
  };

  const getLogColor = (type) => ({
    found: 'text-cyber-cyan',
    warn: 'text-yellow-400',
    complete: 'text-green-400',
    error: 'text-red-400',
    info: 'text-gray-400',
  }[type] || 'text-gray-400');

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white mb-1">Host Discovery</h2>
        <p className="text-gray-500 text-sm">
          Discover active hosts on a network range using ICMP, ARP, and TCP probes.
        </p>
      </div>

      {/* Scan Configuration */}
      <GlassCard className="p-6 border border-white/10">
        <h3 className="text-base font-semibold text-white mb-4 flex items-center gap-2">
          <Radio size={16} className="text-cyber-cyan" />
          Network Sweep Configuration
        </h3>
        <form onSubmit={handleStart}>
          <div className="flex flex-col sm:flex-row gap-3">
            <div className="flex-1">
              <label className="block text-xs text-gray-500 mb-1.5">Network Range (CIDR or subnet)</label>
              <input
                className="input-base font-mono"
                placeholder="e.g. 192.168.1.0/24  or  10.0.0.0/16"
                value={range}
                onChange={e => setRange(e.target.value)}
                disabled={scanning}
                required
              />
            </div>
            <div className="w-48">
              <label className="block text-xs text-gray-500 mb-1.5">Discovery Method</label>
              <select
                className="input-base"
                value={scanMethod}
                onChange={e => setScanMethod(e.target.value)}
                disabled={scanning}
              >
                <option>ICMP+ARP</option>
                <option>ICMP only</option>
                <option>ARP only</option>
                <option>TCP SYN</option>
                <option>Full (ICMP+ARP+TCP)</option>
              </select>
            </div>
            <div className="flex items-end gap-2">
              {!scanning ? (
                <Button
                  type="submit"
                  variant="primary"
                  size="lg"
                  icon={Play}
                  disabled={!range}
                >
                  Start Discovery
                </Button>
              ) : (
                <Button type="button" variant="danger" size="lg" icon={Square} onClick={handleStop}>
                  Stop
                </Button>
              )}
              {(scanComplete || hosts.length > 0) && !scanning && (
                <Button type="button" variant="ghost" icon={RefreshCw} onClick={handleReset}>
                  Reset
                </Button>
              )}
            </div>
          </div>
        </form>

        {/* Progress bar */}
        {(scanning || scanComplete) && (
          <div className="mt-5">
            <div className="flex items-center justify-between text-xs text-gray-400 mb-2">
              <span>{scanning ? 'Scanning...' : 'Scan complete'}</span>
              <span className="font-mono">{Math.round(progress)}%</span>
            </div>
            <div className="h-1.5 rounded-full bg-white/10">
              <motion.div
                className="h-full rounded-full bg-cyber-cyan"
                animate={{ width: `${progress}%` }}
                transition={{ duration: 0.3, ease: 'easeOut' }}
              />
            </div>
          </div>
        )}
      </GlassCard>

      {/* Empty state — before scan */}
      {!scanning && !scanComplete && hosts.length === 0 && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex flex-col items-center justify-center py-20 text-center"
        >
          <div className="w-20 h-20 rounded-3xl glass flex items-center justify-center mb-5"
            style={{ boxShadow: '0 0 30px rgba(6,182,212,0.1)' }}>
            <Radio size={32} className="text-gray-600" />
          </div>
          <h3 className="text-lg font-semibold text-white mb-2">No Scan Running</h3>
          <p className="text-gray-500 text-sm max-w-xs">
            Enter a network range above (e.g. <span className="font-mono text-gray-400">192.168.1.0/24</span>) and click Start Discovery to find active hosts.
          </p>
        </motion.div>
      )}

      {/* Results */}
      {(scanning || hosts.length > 0) && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Hosts Grid */}
          <div className="lg:col-span-2 space-y-4">
            {/* Summary bar */}
            {hosts.length > 0 && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="flex items-center gap-4"
              >
                <div className="glass rounded-xl px-4 py-2 flex items-center gap-2">
                  <div className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
                  <span className="text-sm font-semibold text-white font-mono">{hosts.length}</span>
                  <span className="text-sm text-gray-400">hosts up</span>
                </div>
                <div className="glass rounded-xl px-4 py-2 text-sm text-gray-400">
                  Range: <span className="text-white font-mono">{range}</span>
                </div>
                {scanComplete && (
                  <Button variant="ghost" icon={Download} className="ml-auto">Export</Button>
                )}
              </motion.div>
            )}

            {/* Scanning pulse while waiting for first result */}
            {scanning && hosts.length === 0 && (
              <div className="flex items-center justify-center py-12">
                <div className="relative">
                  <div className="w-16 h-16 rounded-full border-2 border-cyber-cyan/30 animate-ping absolute inset-0" />
                  <div className="w-16 h-16 rounded-full border-2 border-cyber-cyan/60 flex items-center justify-center">
                    <Radio size={24} className="text-cyber-cyan" />
                  </div>
                </div>
                <p className="ml-6 text-gray-400 text-sm">Probing network...</p>
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <AnimatePresence>
                {hosts.map((host, i) => (
                  <HostCard key={host.ip} host={host} index={i} />
                ))}
              </AnimatePresence>
            </div>
          </div>

          {/* Live Terminal */}
          <div>
            <GlassCard className="p-4 sticky top-4">
              <h4 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                <div className={cn('w-2 h-2 rounded-full', scanning ? 'bg-cyber-cyan animate-ping' : 'bg-gray-500')} />
                Live Output
              </h4>
              <div className="terminal h-96 text-xs" ref={termRef}>
                {logs.map((log, i) => (
                  <div key={i} className={cn('py-0.5 leading-relaxed', getLogColor(log.type))}>
                    <span className="text-gray-600 mr-2">{log.time}</span>
                    {log.msg}
                  </div>
                ))}
                {scanning && <span className="text-cyber-cyan animate-pulse">▋</span>}
                {logs.length === 0 && (
                  <span className="text-gray-600">Waiting for scan to start...</span>
                )}
              </div>
            </GlassCard>
          </div>
        </div>
      )}
    </div>
  );
}
