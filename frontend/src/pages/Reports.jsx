import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Download, Eye, Plus, FileText, Calendar } from 'lucide-react';
import { GlassCard } from '../components/ui/GlassCard';
import { Button } from '../components/ui/Button';
import { Modal } from '../components/ui/Modal';
import { reportService } from '../services/reportService';
import { targetService } from '../services/targetService';
import { cn } from '../utils/cn';

const riskColors = {
  critical: 'text-red-400 bg-red-500/10 border-red-500/20',
  high: 'text-orange-400 bg-orange-500/10 border-orange-500/20',
  medium: 'text-yellow-400 bg-yellow-500/10 border-yellow-500/20',
  low: 'text-green-400 bg-green-500/10 border-green-500/20',
};

function GenerateReportModal({ isOpen, onClose, onGenerate, targets }) {
  const [form, setForm] = useState({ name: '', target: '', type: 'Full Assessment' });
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    const report = await reportService.generateReport(form);
    setLoading(false);
    onGenerate(report);
    onClose();
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Generate Security Report">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-sm text-gray-400 mb-1.5">Report Name</label>
          <input className="input-base" value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} placeholder="Weekly Security Assessment" required />
        </div>
        <div>
          <label className="block text-sm text-gray-400 mb-1.5">Target / Scope</label>
          <select className="input-base" value={form.target} onChange={e => setForm(f => ({ ...f, target: e.target.value }))} required>
            <option value="">Select target</option>
            {targets.map(t => <option key={t.id} value={t.name}>{t.name}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-sm text-gray-400 mb-1.5">Report Type</label>
          <select className="input-base" value={form.type} onChange={e => setForm(f => ({ ...f, type: e.target.value }))}>
            <option>Full Assessment</option>
            <option>Vulnerability Report</option>
            <option>Executive Summary</option>
            <option>Compliance Report</option>
          </select>
        </div>
        <div className="flex gap-3 pt-2">
          <Button type="button" variant="ghost" onClick={onClose} className="flex-1 justify-center">Cancel</Button>
          <Button type="submit" variant="primary" loading={loading} className="flex-1 justify-center">Generate Report</Button>
        </div>
      </form>
    </Modal>
  );
}

export default function Reports() {
  const [reports, setReports] = useState([]);
  const [targets, setTargets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);

  useEffect(() => {
    Promise.all([reportService.getReports(), targetService.getTargets()]).then(([r, t]) => {
      setReports(r);
      setTargets(t);
      setLoading(false);
    });
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white mb-1">Security Reports</h2>
          <p className="text-gray-500 text-sm">Generated assessment and compliance reports</p>
        </div>
        <Button variant="primary" icon={Plus} onClick={() => setShowModal(true)}>Generate Report</Button>
      </div>

      <GlassCard className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-white/8">
                {['Report Name', 'Target', 'Generated', 'Risk Level', 'Findings', 'Actions'].map(h => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wide whitespace-nowrap">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {loading ? (
                Array(4).fill(0).map((_, i) => (
                  <tr key={i}><td colSpan={6} className="px-4 py-3"><div className="h-4 bg-white/5 rounded animate-pulse" /></td></tr>
                ))
              ) : reports.map((report, i) => (
                <motion.tr
                  key={report.id}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: i * 0.07 }}
                  className="table-row-hover"
                >
                  <td className="px-4 py-4">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-lg bg-white/5 border border-white/10 flex items-center justify-center">
                        <FileText size={14} className="text-gray-400" />
                      </div>
                      <span className="text-sm font-medium text-white">{report.name}</span>
                    </div>
                  </td>
                  <td className="px-4 py-4 font-mono text-sm text-gray-400">{report.target}</td>
                  <td className="px-4 py-4">
                    <div className="flex items-center gap-2 text-sm text-gray-400">
                      <Calendar size={12} />
                      {report.generatedAt}
                    </div>
                  </td>
                  <td className="px-4 py-4">
                    <span className={cn('px-2.5 py-1 rounded-lg text-xs font-bold uppercase border', riskColors[report.risk])}>
                      {report.risk}
                    </span>
                  </td>
                  <td className="px-4 py-4 font-mono text-sm text-gray-300">{report.findings}</td>
                  <td className="px-4 py-4">
                    <div className="flex items-center gap-2">
                      <button className="flex items-center gap-1 text-xs text-cyber-cyan hover:text-cyber-cyan/70 transition-colors">
                        <Eye size={12} /> View
                      </button>
                      <button className="flex items-center gap-1 text-xs text-gray-400 hover:text-white transition-colors">
                        <Download size={12} /> Download
                      </button>
                    </div>
                  </td>
                </motion.tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>

      <GenerateReportModal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        onGenerate={r => setReports(prev => [r, ...prev])}
        targets={targets}
      />
    </div>
  );
}
