import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Plus, Upload, Search, Filter, Globe, Cpu, Monitor, MoreVertical, Trash2, Scan } from 'lucide-react';
import { GlassCard } from '../components/ui/GlassCard';
import { Button } from '../components/ui/Button';
import { Modal } from '../components/ui/Modal';
import { StatusBadge } from '../components/ui/Badge';
import { targetService } from '../services/targetService';
import { cn } from '../utils/cn';

const FILTERS = ['All', 'Online', 'Offline', 'Critical', 'Recently Scanned'];

const typeIcons = { IP: Cpu, Domain: Globe, Subnet: Monitor };

const riskColors = {
  critical: 'border-red-500/30 bg-red-500/5',
  high: 'border-orange-500/30 bg-orange-500/5',
  medium: 'border-yellow-500/20',
  low: 'border-white/8',
  unknown: 'border-white/8',
};

function AddTargetModal({ isOpen, onClose, onAdd }) {
  const [form, setForm] = useState({ name: '', address: '', type: 'IP', description: '', tags: '' });
  const [loading, setLoading] = useState(false);

  const update = f => e => setForm(p => ({ ...p, [f]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    const target = await targetService.createTarget({
      name: form.address || form.name,
      type: form.type,
      description: form.description,
      tags: form.tags.split(',').map(t => t.trim()).filter(Boolean),
    });
    setLoading(false);
    onAdd(target);
    onClose();
    setForm({ name: '', address: '', type: 'IP', description: '', tags: '' });
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Add New Target">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-sm text-gray-400 mb-1.5">Target Name</label>
          <input className="input-base" value={form.name} onChange={update('name')} placeholder="Production Web Server" />
        </div>
        <div>
          <label className="block text-sm text-gray-400 mb-1.5">IP Address / Domain *</label>
          <input className="input-base" value={form.address} onChange={update('address')} placeholder="192.168.1.10 or example.com" required />
        </div>
        <div>
          <label className="block text-sm text-gray-400 mb-1.5">Target Type</label>
          <select className="input-base" value={form.type} onChange={update('type')}>
            <option value="IP">IP Address</option>
            <option value="Domain">Domain</option>
            <option value="Subnet">Subnet</option>
          </select>
        </div>
        <div>
          <label className="block text-sm text-gray-400 mb-1.5">Description</label>
          <textarea className="input-base resize-none" rows={3} value={form.description} onChange={update('description')} placeholder="Brief description of this target..." />
        </div>
        <div>
          <label className="block text-sm text-gray-400 mb-1.5">Tags (comma-separated)</label>
          <input className="input-base" value={form.tags} onChange={update('tags')} placeholder="production, web, critical" />
        </div>
        <div className="flex gap-3 pt-2">
          <Button type="button" variant="ghost" onClick={onClose} className="flex-1 justify-center">Cancel</Button>
          <Button type="submit" variant="primary" loading={loading} className="flex-1 justify-center">Add Target</Button>
        </div>
      </form>
    </Modal>
  );
}

function TargetCard({ target, onDelete }) {
  const Icon = typeIcons[target.type] || Globe;

  return (
    <motion.div
      layout
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.95 }}
      whileHover={{ y: -3, transition: { duration: 0.2 } }}
    >
      <GlassCard className={cn('p-5 border', riskColors[target.risk] || riskColors.unknown)}>
        <div className="flex items-start justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-white/5 border border-white/10 flex items-center justify-center">
              <Icon size={16} className="text-gray-400" />
            </div>
            <div>
              <p className="font-mono text-sm font-semibold text-white">{target.name}</p>
              <p className="text-xs text-gray-500">Type: {target.type}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge status={target.status} />
            <button
              onClick={() => onDelete(target.id)}
              className="p-1 rounded-lg text-gray-600 hover:text-red-400 hover:bg-red-500/10 transition-all opacity-0 group-hover:opacity-100"
            >
              <Trash2 size={14} />
            </button>
          </div>
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-500">Last Scan</span>
            <span className="text-gray-300 text-xs">{target.lastScan}</span>
          </div>
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-500">Findings</span>
            <span className={cn('font-mono font-bold text-sm', target.findings > 0 ? 'text-orange-400' : 'text-green-400')}>
              {target.findings}
            </span>
          </div>
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-500">Risk</span>
            <span className={cn('text-xs font-bold uppercase', {
              critical: 'text-red-400', high: 'text-orange-400',
              medium: 'text-yellow-400', low: 'text-green-400', unknown: 'text-gray-400',
            }[target.risk])}>
              {target.risk}
            </span>
          </div>
        </div>

        {target.tags?.length > 0 && (
          <div className="flex flex-wrap gap-1 mt-3">
            {target.tags.map(tag => (
              <span key={tag} className="px-2 py-0.5 rounded-full text-xs bg-white/5 text-gray-500 border border-white/8">{tag}</span>
            ))}
          </div>
        )}
      </GlassCard>
    </motion.div>
  );
}

export default function Targets() {
  const [targets, setTargets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('All');
  const [search, setSearch] = useState('');
  const [showModal, setShowModal] = useState(false);

  useEffect(() => {
    targetService.getTargets().then(d => { setTargets(d); setLoading(false); });
  }, []);

  const filtered = targets.filter(t => {
    const matchSearch = !search || t.name.toLowerCase().includes(search.toLowerCase());
    const matchFilter = filter === 'All' || 
      (filter === 'Online' && t.status === 'online') ||
      (filter === 'Offline' && t.status === 'offline') ||
      (filter === 'Critical' && t.risk === 'critical') ||
      (filter === 'Recently Scanned' && t.lastScan.includes('minutes'));
    return matchSearch && matchFilter;
  });

  const handleDelete = async (id) => {
    await targetService.deleteTarget(id);
    setTargets(prev => prev.filter(t => t.id !== id));
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white mb-1">Monitored Targets</h2>
          <p className="text-gray-500 text-sm">{targets.length} targets under active monitoring</p>
        </div>
        <div className="flex gap-3">
          <Button variant="ghost" icon={Upload}>Import Targets</Button>
          <Button variant="primary" icon={Plus} onClick={() => setShowModal(true)}>Add Target</Button>
        </div>
      </div>

      {/* Search & Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
          <input
            className="input-base pl-9"
            placeholder="Search targets..."
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
        </div>
        <div className="flex gap-1 glass rounded-xl p-1">
          {FILTERS.map(f => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={cn('px-3 py-1.5 rounded-lg text-xs font-medium transition-all whitespace-nowrap', 
                filter === f ? 'bg-cyber-cyan text-cyber-black' : 'text-gray-400 hover:text-white'
              )}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      {/* Target Grid */}
      <motion.div layout className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        <AnimatePresence mode="popLayout">
          {loading ? (
            Array(6).fill(0).map((_, i) => (
              <div key={i} className="h-44 glass rounded-2xl animate-pulse" />
            ))
          ) : filtered.map(target => (
            <TargetCard key={target.id} target={target} onDelete={handleDelete} />
          ))}
        </AnimatePresence>
      </motion.div>

      {!loading && filtered.length === 0 && (
        <div className="text-center py-16 text-gray-500">No targets match your filters.</div>
      )}

      <AddTargetModal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        onAdd={t => setTargets(prev => [...prev, t])}
      />
    </div>
  );
}
