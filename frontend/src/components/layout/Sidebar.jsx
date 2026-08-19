import { NavLink, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard, Target, Scan, Shield, Map, FileText, Activity, Settings,
  ChevronLeft, ChevronRight, Wifi, LogOut, Crosshair, Radio
} from 'lucide-react';
import { useAuthStore, useUIStore } from '../../store';
import { cn } from '../../utils/cn';

const NAV_ITEMS = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/targets', icon: Target, label: 'Targets' },
  { to: '/scans', icon: Scan, label: 'Scans' },
  { to: '/host-discovery', icon: Radio, label: 'Host Discovery' },
  { to: '/findings', icon: Shield, label: 'Findings' },
  { to: '/network', icon: Map, label: 'Network Map' },
  { to: '/reports', icon: FileText, label: 'Reports' },
  { to: '/activity', icon: Activity, label: 'Activity' },
];

export default function Sidebar() {
  const { sidebarOpen, toggleSidebar } = useUIStore();
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <motion.div
      animate={{ width: sidebarOpen ? 240 : 68 }}
      transition={{ duration: 0.3, ease: 'easeInOut' }}
      className="relative flex-shrink-0 h-screen glass-strong border-r border-white/8 flex flex-col z-20 overflow-hidden"
    >
      {/* Logo */}
      <div className="flex items-center gap-3 p-4 border-b border-white/8">
        <div className="w-9 h-9 rounded-xl bg-cyber-cyan/20 border border-cyber-cyan/30 flex items-center justify-center flex-shrink-0">
          <Crosshair size={18} className="text-cyber-cyan" />
        </div>
        <AnimatePresence>
          {sidebarOpen && (
            <motion.div
              initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -10 }}
              transition={{ duration: 0.2 }}
            >
              <span className="font-bold text-white text-lg tracking-tight font-mono">
                Recon<span className="text-cyber-cyan">X</span>
              </span>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-3 space-y-1 overflow-y-auto no-scrollbar">
        {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) => cn('nav-item', isActive && 'active')}
          >
            <Icon size={18} className="flex-shrink-0" />
            <AnimatePresence>
              {sidebarOpen && (
                <motion.span
                  initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
                  transition={{ duration: 0.15 }}
                  className="whitespace-nowrap text-sm"
                >
                  {label}
                </motion.span>
              )}
            </AnimatePresence>
          </NavLink>
        ))}

        <div className="pt-2 border-t border-white/8 mt-2">
          <NavLink
            to="/settings"
            className={({ isActive }) => cn('nav-item', isActive && 'active')}
          >
            <Settings size={18} className="flex-shrink-0" />
            <AnimatePresence>
              {sidebarOpen && (
                <motion.span
                  initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
                  className="whitespace-nowrap text-sm"
                >
                  Settings
                </motion.span>
              )}
            </AnimatePresence>
          </NavLink>
        </div>
      </nav>

      {/* User Profile */}
      <div className="p-3 border-t border-white/8">
        <div className={cn('flex items-center gap-3 p-2.5 rounded-xl hover:bg-white/5 transition-all', !sidebarOpen && 'justify-center')}>
          {/* Avatar */}
          <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-cyber-cyan to-cyber-purple flex items-center justify-center flex-shrink-0 text-xs font-bold text-white">
            {user?.name?.[0] || 'A'}
          </div>
          <AnimatePresence>
            {sidebarOpen && (
              <motion.div
                initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
                className="flex-1 min-w-0"
              >
                <p className="text-sm font-medium text-white truncate">{user?.name || 'Analyst'}</p>
                <div className="flex items-center gap-1.5">
                  <Wifi size={10} className="text-cyber-green" />
                  <p className="text-xs text-gray-500 truncate">{user?.role || 'SOC Analyst'}</p>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
          {sidebarOpen && (
            <button
              onClick={handleLogout}
              className="p-1.5 rounded-lg text-gray-500 hover:text-red-400 hover:bg-red-500/10 transition-all"
              title="Logout"
            >
              <LogOut size={14} />
            </button>
          )}
        </div>
      </div>

      {/* Collapse toggle */}
      <button
        onClick={toggleSidebar}
        className="absolute -right-3 top-16 w-6 h-6 rounded-full glass border border-white/15 flex items-center justify-center text-gray-400 hover:text-white hover:border-cyber-cyan/40 transition-all z-30"
      >
        {sidebarOpen ? <ChevronLeft size={12} /> : <ChevronRight size={12} />}
      </button>
    </motion.div>
  );
}
