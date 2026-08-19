import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Search, CheckCircle, AlertTriangle, Info, ExternalLink,
  Shield, Globe, Cpu, ChevronRight, ArrowRight, Clock, Loader2
} from 'lucide-react';
import { GlassCard } from '../components/ui/GlassCard';
import { Button } from '../components/ui/Button';
import { SeverityBadge, StatusBadge } from '../components/ui/Badge';
import { Drawer } from '../components/ui/Modal';
import { mockFindings } from '../services/mockData';
import { cn } from '../utils/cn';

const SEVERITY_ORDER = { critical: 0, high: 1, medium: 2, low: 3, info: 4, informational: 5 };
const SEVERITIES = ['All', 'Critical', 'High', 'Medium', 'Low'];

// Simulate fetching findings for a target
async function fetchFindingsForTarget(target) {
  await new Promise(r => setTimeout(r, 1200 + Math.random() * 800));
  // Return findings that match this target, or generate sample ones
  const matching = mockFindings.filter(f =>
    f.target === target ||
    target.includes(f.target.split('.')[0]) ||
    f.target.includes(target.split('.')[0])
  );
  // If no exact match, return a subset with the target replaced
  if (matching.length === 0) {
    const count = Math.floor(Math.random() * 4) + 1;
    return mockFindings.slice(0, count).map(f => ({ ...f, target }));
  }
  return matching;
}

function FindingDetail({ finding, onClose, onResolve }) {
  if (!finding) return null;
  return (
    <Drawer isOpen={!!finding} onClose={onClose} title="Finding Details">
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-start gap-4">
          <SeverityBadge severity={finding.severity} />
          <div>
            <h3 className="text-xl font-bold text-white">{finding.title}</h3>
            <div className="flex flex-wrap items-center gap-4 mt-2 text-sm text-gray-400">
              <span>Target: <span className="text-white font-mono">{finding.target}</span></span>
              <span>Port: <span className="text-white font-mono">{finding.port}</span></span>
              <span>Service: <span className="text-white">{finding.service}</span></span>
            </div>
          </div>
        </div>

        {/* Risk Score */}
        <div className="glass rounded-2xl p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-gray-400">Risk Score</span>
            <span className="text-2xl font-bold text-white font-mono">
              {finding.riskScore}<span className="text-gray-500 text-sm"> / 10</span>
            </span>
          </div>
          <div className="h-2 rounded-full bg-white/10">
            <div
              className="h-full rounded-full transition-all duration-700"
              style={{
                width: `${finding.riskScore * 10}%`,
                background: finding.riskScore >= 9 ? '#ef4444'
                  : finding.riskScore >= 7 ? '#f97316'
                  : finding.riskScore >= 5 ? '#f59e0b' : '#10b981',
              }}
            />
          </div>
        </div>

        {/* Description */}
        <div>
          <h4 className="font-semibold text-white mb-2 flex items-center gap-2">
            <Info size={16} className="text-blue-400" /> Description
          </h4>
          <p className="text-gray-400 text-sm leading-relaxed">{finding.description}</p>
        </div>

        {/* Evidence */}
        {finding.evidence && (
          <div>
            <h4 className="font-semibold text-white mb-2">Evidence</h4>
            <div className="terminal text-xs">
              {finding.evidence.split('\n').map((line, i) => (
                <div key={i} className={cn(
                  line.includes('[CRITICAL]') ? 'text-red-400' :
                  line.includes('[WARN]') ? 'text-yellow-400' :
                  line.includes('[FOUND]') ? 'text-cyber-cyan' :
                  line.includes('[DATA]') ? 'text-purple-400' :
                  'text-gray-400'
                )}>
                  {line}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Impact */}
        {finding.impact && (
          <div>
            <h4 className="font-semibold text-white mb-2 flex items-center gap-2">
              <AlertTriangle size={16} className="text-orange-400" /> Impact
            </h4>
            <p className="text-gray-400 text-sm leading-relaxed">{finding.impact}</p>
          </div>
        )}

        {/* Recommendation */}
        {finding.recommendation && (
          <div>
            <h4 className="font-semibold text-white mb-2 flex items-center gap-2">
              <CheckCircle size={16} className="text-green-400" /> Recommendation
            </h4>
            <div className="glass rounded-xl p-4 text-sm text-gray-300 leading-relaxed whitespace-pre-line">
              {finding.recommendation}
            </div>
          </div>
        )}

        {/* Actions */}
        <div className="flex gap-3 pt-2">
          <Button
            variant="success"
            icon={CheckCircle}
            onClick={() => onResolve(finding.id)}
            className="flex-1 justify-center"
          >
            Mark Resolved
          </Button>
          <Button variant="ghost" icon={ExternalLink} className="flex-1 justify-center">
            Export Finding
          </Button>
        </div>
      </div>
    </Drawer>
  );
}

export default function Findings() {
  const [targetInput, setTargetInput] = useState('');
  const [activeTarget, setActiveTarget] = useState('');
  const [findings, setFindings] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedFinding, setSelectedFinding] = useState(null);
  const [severityFilter, setSeverityFilter] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [scanHistory, setScanHistory] = useState([]); // recent targets searched
  const inputRef = useRef();

  const handleSearch = async (e) => {
    e?.preventDefault();
    const trimmed = targetInput.trim();
    if (!trimmed) return;

    setActiveTarget(trimmed);
    setFindings([]);
    setLoading(true);
    setSeverityFilter('All');
    setSearchQuery('');

    // Add to history
    setScanHistory(prev => [trimmed, ...prev.filter(h => h !== trimmed)].slice(0, 5));

    try {
      const results = await fetchFindingsForTarget(trimmed);
      // Sort by severity
      const sorted = results.sort(
        (a, b) => (SEVERITY_ORDER[a.severity] ?? 9) - (SEVERITY_ORDER[b.severity] ?? 9)
      );
      setFindings(sorted);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleResolve = (id) => {
    setFindings(prev => prev.map(f => f.id === id ? { ...f, status: 'resolved' } : f));
    setSelectedFinding(null);
  };

  // Live-add a finding (for demo button)
  const handleAddFinding = () => {
    const sample = mockFindings[Math.floor(Math.random() * mockFindings.length)];
    const newFinding = {
      ...sample,
      id: Date.now(),
      target: activeTarget || sample.target,
      detectedAt: 'Just now',
      status: 'open',
    };
    setFindings(prev => {
      const sorted = [newFinding, ...prev].sort(
        (a, b) => (SEVERITY_ORDER[a.severity] ?? 9) - (SEVERITY_ORDER[b.severity] ?? 9)
      );
      return sorted;
    });
  };

  const filtered = findings.filter(f => {
    const matchSev = severityFilter === 'All' || f.severity === severityFilter.toLowerCase();
    const matchSearch = !searchQuery ||
      f.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      f.target.includes(searchQuery) ||
      f.service?.toLowerCase().includes(searchQuery.toLowerCase());
    return matchSev && matchSearch;
  });

  const counts = {
    critical: findings.filter(f => f.severity === 'critical').length,
    high: findings.filter(f => f.severity === 'high').length,
    medium: findings.filter(f => f.severity === 'medium').length,
    low: findings.filter(f => f.severity === 'low').length,
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white mb-1">Security Findings</h2>
        <p className="text-gray-500 text-sm">
          Enter an IP address or domain name below to investigate security findings.
        </p>
      </div>

      {/* ── TARGET INPUT (always visible, prominent) ── */}
      <GlassCard className="p-6 border border-cyber-cyan/15"
        style={{ boxShadow: '0 0 40px rgba(6,182,212,0.06)' }}>
        <form onSubmit={handleSearch}>
          <label className="block text-sm font-medium text-gray-300 mb-3">
            Target IP Address or Domain
          </label>
          <div className="flex gap-3">
            <div className="relative flex-1">
              {/* Icon */}
              <div className="absolute left-4 top-1/2 -translate-y-1/2 pointer-events-none">
                {targetInput.match(/^\d/) ? (
                  <Cpu size={17} className="text-cyber-cyan" />
                ) : (
                  <Globe size={17} className="text-cyber-cyan" />
                )}
              </div>
              <input
                ref={inputRef}
                type="text"
                value={targetInput}
                onChange={e => setTargetInput(e.target.value)}
                placeholder="192.168.1.20  or  example.com  or  api.mysite.io"
                className="input-base pl-11 py-3.5 font-mono text-base"
                disabled={loading}
                autoFocus
              />
            </div>
            <Button
              type="submit"
              variant="primary"
              size="lg"
              loading={loading}
              icon={loading ? undefined : Search}
              disabled={!targetInput.trim() || loading}
              className="px-6 whitespace-nowrap"
            >
              {loading ? 'Scanning...' : 'Find Findings'}
            </Button>
          </div>

          {/* Recent targets */}
          {scanHistory.length > 0 && (
            <div className="flex items-center gap-2 mt-3 flex-wrap">
              <span className="text-xs text-gray-600">Recent:</span>
              {scanHistory.map(h => (
                <button
                  key={h}
                  type="button"
                  onClick={() => { setTargetInput(h); }}
                  className="px-2.5 py-1 rounded-lg text-xs font-mono bg-white/5 text-gray-400 hover:text-white hover:bg-white/10 border border-white/8 transition-all"
                >
                  {h}
                </button>
              ))}
            </div>
          )}
        </form>
      </GlassCard>

      {/* ── LOADING STATE ── */}
      {loading && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="flex flex-col items-center justify-center py-16"
        >
          <div className="relative mb-6">
            {/* Pulse rings */}
            <div className="absolute inset-0 rounded-full border-2 border-cyber-cyan/20 animate-ping scale-150" />
            <div className="absolute inset-0 rounded-full border-2 border-cyber-cyan/10 animate-ping scale-200" style={{ animationDelay: '0.3s' }} />
            <div className="w-16 h-16 rounded-full border-2 border-cyber-cyan/40 flex items-center justify-center">
              <Shield size={24} className="text-cyber-cyan" />
            </div>
          </div>
          <p className="text-white font-medium mb-1">Scanning <span className="font-mono text-cyber-cyan">{activeTarget}</span></p>
          <p className="text-gray-500 text-sm">Retrieving security findings...</p>
        </motion.div>
      )}

      {/* ── EMPTY STATE (before any search) ── */}
      {!loading && !activeTarget && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex flex-col items-center justify-center py-20 text-center"
        >
          <div
            className="w-20 h-20 rounded-3xl glass flex items-center justify-center mb-5"
            style={{ boxShadow: '0 0 30px rgba(6,182,212,0.08)' }}
          >
            <Shield size={32} className="text-gray-600" />
          </div>
          <h3 className="text-lg font-semibold text-white mb-2">No Target Selected</h3>
          <p className="text-gray-500 text-sm max-w-sm">
            Enter an IP address (e.g. <span className="font-mono text-gray-400">192.168.1.20</span>) or domain
            (e.g. <span className="font-mono text-gray-400">example.com</span>) above to investigate findings.
          </p>

          {/* Quick examples */}
          <div className="flex gap-2 mt-6 flex-wrap justify-center">
            {['192.168.1.10', '192.168.1.20', 'example.com', 'api.example.com', '10.0.0.25'].map(ex => (
              <button
                key={ex}
                onClick={() => { setTargetInput(ex); setTimeout(() => inputRef.current?.focus(), 100); }}
                className="px-3 py-1.5 rounded-xl text-sm font-mono glass border border-white/8 text-gray-400 hover:text-cyber-cyan hover:border-cyber-cyan/30 transition-all flex items-center gap-1.5"
              >
                {ex} <ArrowRight size={12} />
              </button>
            ))}
          </div>
        </motion.div>
      )}

      {/* ── RESULTS ── */}
      {!loading && activeTarget && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="space-y-5"
        >
          {/* Target banner */}
          <div className="flex items-center justify-between flex-wrap gap-3">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-xl bg-cyber-cyan/10 border border-cyber-cyan/20 flex items-center justify-center">
                {activeTarget.match(/^\d/) ? <Cpu size={15} className="text-cyber-cyan" /> : <Globe size={15} className="text-cyber-cyan" />}
              </div>
              <div>
                <p className="font-mono font-bold text-white">{activeTarget}</p>
                <p className="text-xs text-gray-500">{findings.length} finding{findings.length !== 1 ? 's' : ''} found</p>
              </div>
            </div>
            {/* Demo: add a live finding */}
            <button
              onClick={handleAddFinding}
              className="text-xs text-gray-500 hover:text-cyber-cyan transition-colors border border-white/8 hover:border-cyber-cyan/30 px-3 py-1.5 rounded-xl"
            >
              + Simulate new finding
            </button>
          </div>

          {/* Severity counts */}
          {findings.length > 0 && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {[
                { label: 'Critical', count: counts.critical, color: 'text-red-400', bg: 'border-red-500/20 bg-red-500/5' },
                { label: 'High', count: counts.high, color: 'text-orange-400', bg: 'border-orange-500/20 bg-orange-500/5' },
                { label: 'Medium', count: counts.medium, color: 'text-yellow-400', bg: 'border-yellow-500/20 bg-yellow-500/5' },
                { label: 'Low', count: counts.low, color: 'text-blue-400', bg: 'border-blue-500/20 bg-blue-500/5' },
              ].map(({ label, count, color, bg }) => (
                <motion.div
                  key={label}
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  className={cn('glass rounded-2xl p-4 border', bg)}
                >
                  <div className={cn('text-2xl font-bold font-mono', color)}>{count}</div>
                  <div className="text-xs text-gray-500 mt-1">{label}</div>
                </motion.div>
              ))}
            </div>
          )}

          {/* Filters (only show when there are findings) */}
          {findings.length > 0 && (
            <div className="flex flex-col sm:flex-row gap-3">
              <div className="relative flex-1">
                <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
                <input
                  className="input-base pl-9 py-2.5 text-sm"
                  placeholder="Filter findings..."
                  value={searchQuery}
                  onChange={e => setSearchQuery(e.target.value)}
                />
              </div>
              <div className="flex gap-1 glass rounded-xl p-1">
                {SEVERITIES.map(s => (
                  <button
                    key={s}
                    onClick={() => setSeverityFilter(s)}
                    className={cn(
                      'px-3 py-1.5 rounded-lg text-xs font-medium transition-all',
                      severityFilter === s ? 'bg-cyber-cyan text-cyber-black' : 'text-gray-400 hover:text-white'
                    )}
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* No findings after scan */}
          {findings.length === 0 && !loading && (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <div className="w-14 h-14 rounded-2xl glass flex items-center justify-center mb-4">
                <CheckCircle size={24} className="text-green-400" />
              </div>
              <h3 className="text-lg font-semibold text-white mb-2">No Findings</h3>
              <p className="text-gray-500 text-sm">
                No security issues detected for <span className="font-mono text-gray-300">{activeTarget}</span>
              </p>
            </div>
          )}

          {/* Findings Table */}
          {filtered.length > 0 && (
            <GlassCard className="overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/8">
                      {['Severity', 'Finding', 'Port', 'Service', 'Detected', 'Status', ''].map(h => (
                        <th key={h} className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wide whitespace-nowrap">
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    <AnimatePresence>
                      {filtered.map((f, i) => (
                        <motion.tr
                          key={f.id}
                          initial={{ opacity: 0, x: -10 }}
                          animate={{ opacity: 1, x: 0 }}
                          exit={{ opacity: 0, x: 10 }}
                          transition={{ delay: i * 0.04 }}
                          onClick={() => setSelectedFinding(f)}
                          className="table-row-hover"
                        >
                          <td className="px-4 py-4">
                            <SeverityBadge severity={f.severity} />
                          </td>
                          <td className="px-4 py-4">
                            <div className="text-sm font-medium text-white">{f.title}</div>
                          </td>
                          <td className="px-4 py-4 font-mono text-sm text-gray-400">{f.port}</td>
                          <td className="px-4 py-4 text-sm text-gray-400">{f.service}</td>
                          <td className="px-4 py-4">
                            <div className="flex items-center gap-1 text-xs text-gray-500">
                              <Clock size={11} />
                              {f.detectedAt}
                            </div>
                          </td>
                          <td className="px-4 py-4">
                            <StatusBadge status={f.status} />
                          </td>
                          <td className="px-4 py-4">
                            <ChevronRight size={16} className="text-gray-600 group-hover:text-gray-400" />
                          </td>
                        </motion.tr>
                      ))}
                    </AnimatePresence>
                  </tbody>
                </table>
              </div>

              {filtered.length === 0 && findings.length > 0 && (
                <div className="text-center py-8 text-gray-500 text-sm">
                  No findings match your filters.
                </div>
              )}
            </GlassCard>
          )}
        </motion.div>
      )}

      <FindingDetail
        finding={selectedFinding}
        onClose={() => setSelectedFinding(null)}
        onResolve={handleResolve}
      />
    </div>
  );
}
