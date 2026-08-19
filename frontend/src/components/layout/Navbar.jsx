import { useState } from 'react';
import { useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Search, Bell, Menu, X } from 'lucide-react';
import { useUIStore } from '../../store';
import { mockActivityLogs } from '../../services/mockData';
import { cn } from '../../utils/cn';

const PAGE_TITLES = {
  '/': 'Dashboard',
  '/targets': 'Targets',
  '/scans': 'Scans',
  '/host-discovery': 'Host Discovery',
  '/findings': 'Findings',
  '/network': 'Network Map',
  '/reports': 'Reports',
  '/activity': 'Activity Logs',
  '/settings': 'Settings',
};

const NOTIFICATIONS = [
  { id: 1, type: 'critical', message: 'Critical vulnerability detected on 192.168.1.20', time: '2m ago' },
  { id: 2, type: 'high', message: 'New high-risk finding: SMB exposed on 10.0.0.25', time: '15m ago' },
  { id: 3, type: 'info', message: 'Scan completed on example.com — 2 findings', time: '1h ago' },
  { id: 4, type: 'success', message: 'Target 10.0.0.15 successfully added', time: '2h ago' },
];

const notifColors = {
  critical: 'text-red-400',
  high: 'text-orange-400',
  info: 'text-blue-400',
  success: 'text-green-400',
};

const notifDots = {
  critical: 'bg-red-400',
  high: 'bg-orange-400',
  info: 'bg-blue-400',
  success: 'bg-green-400',
};

export default function Navbar() {
  const location = useLocation();
  const { toggleSidebar } = useUIStore();
  const [searchOpen, setSearchOpen] = useState(false);
  const [notifsOpen, setNotifsOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const title = PAGE_TITLES[location.pathname] || 'ReconX';

  return (
    <header className="h-16 glass-strong border-b border-white/8 flex items-center px-4 gap-4 z-10 flex-shrink-0">
      {/* Mobile menu */}
      <button
        onClick={toggleSidebar}
        className="lg:hidden p-2 rounded-xl text-gray-400 hover:text-white hover:bg-white/10 transition-all"
      >
        <Menu size={18} />
      </button>

      {/* Page title */}
      <h1 className="text-base font-semibold text-white flex-shrink-0">{title}</h1>

      <div className="flex-1" />

      {/* Search */}
      <div className="relative">
        <AnimatePresence>
          {searchOpen ? (
            <motion.div
              initial={{ width: 0, opacity: 0 }}
              animate={{ width: 240, opacity: 1 }}
              exit={{ width: 0, opacity: 0 }}
              className="overflow-hidden"
            >
              <input
                autoFocus
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                placeholder="Search targets, findings..."
                className="input-base pr-8 py-2"
                onBlur={() => { if (!searchQuery) setSearchOpen(false); }}
                onKeyDown={e => e.key === 'Escape' && setSearchOpen(false)}
              />
              <button
                className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-500"
                onClick={() => { setSearchOpen(false); setSearchQuery(''); }}
              >
                <X size={14} />
              </button>
            </motion.div>
          ) : (
            <button
              onClick={() => setSearchOpen(true)}
              className="p-2 rounded-xl text-gray-400 hover:text-white hover:bg-white/10 transition-all"
            >
              <Search size={18} />
            </button>
          )}
        </AnimatePresence>
      </div>

      {/* Notifications */}
      <div className="relative">
        <button
          id="notifications-btn"
          onClick={() => setNotifsOpen(!notifsOpen)}
          className="relative p-2 rounded-xl text-gray-400 hover:text-white hover:bg-white/10 transition-all"
        >
          <Bell size={18} />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-red-400" />
        </button>

        <AnimatePresence>
          {notifsOpen && (
            <>
              <div className="fixed inset-0 z-30" onClick={() => setNotifsOpen(false)} />
              <motion.div
                initial={{ opacity: 0, y: -10, scale: 0.95 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0, y: -10, scale: 0.95 }}
                transition={{ duration: 0.15 }}
                className="absolute right-0 top-full mt-2 w-80 glass-strong rounded-2xl border border-white/10 z-40 overflow-hidden"
              >
                <div className="p-4 border-b border-white/10 flex items-center justify-between">
                  <h3 className="font-semibold text-white text-sm">Notifications</h3>
                  <span className="text-xs text-gray-500">{NOTIFICATIONS.length} new</span>
                </div>
                <div className="divide-y divide-white/5 max-h-80 overflow-y-auto">
                  {NOTIFICATIONS.map(n => (
                    <div key={n.id} className="p-4 hover:bg-white/5 transition-colors cursor-pointer">
                      <div className="flex gap-3">
                        <div className={cn('w-2 h-2 rounded-full mt-1.5 flex-shrink-0', notifDots[n.type])} />
                        <div>
                          <p className={cn('text-sm font-medium', notifColors[n.type])}>{n.message}</p>
                          <p className="text-xs text-gray-500 mt-1">{n.time}</p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="p-3 border-t border-white/10">
                  <button className="w-full text-center text-xs text-cyber-cyan hover:text-cyber-cyan/80 transition-colors">
                    View all notifications
                  </button>
                </div>
              </motion.div>
            </>
          )}
        </AnimatePresence>
      </div>
    </header>
  );
}
