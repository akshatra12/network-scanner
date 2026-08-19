import { useState } from 'react';
import { motion } from 'framer-motion';
import { User, Shield, Palette, Bell, Camera, Key, Monitor, Smartphone, Check } from 'lucide-react';
import { GlassCard } from '../components/ui/GlassCard';
import { Button } from '../components/ui/Button';
import { useAuthStore, useUIStore } from '../store';
import { cn } from '../utils/cn';

const TABS = [
  { id: 'profile', label: 'Profile', icon: User },
  { id: 'security', label: 'Security', icon: Shield },
  { id: 'appearance', label: 'Appearance', icon: Palette },
  { id: 'notifications', label: 'Notifications', icon: Bell },
];

const ACCENT_COLORS = [
  { name: 'Cyan', value: 'cyan', color: '#06b6d4' },
  { name: 'Purple', value: 'purple', color: '#8b5cf6' },
  { name: 'Blue', value: 'blue', color: '#3b82f6' },
  { name: 'Green', value: 'green', color: '#10b981' },
];

function ProfileTab({ user }) {
  const [form, setForm] = useState({ name: user?.name || '', email: user?.email || '', role: user?.role || '' });
  const [saved, setSaved] = useState(false);

  const handleSave = (e) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-6">
        <div className="relative">
          <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-cyber-cyan to-cyber-purple flex items-center justify-center text-2xl font-bold text-white">
            {user?.name?.[0] || 'A'}
          </div>
          <button className="absolute -bottom-2 -right-2 w-8 h-8 rounded-xl glass-strong border border-white/15 flex items-center justify-center text-gray-400 hover:text-white transition-all">
            <Camera size={14} />
          </button>
        </div>
        <div>
          <h3 className="text-xl font-bold text-white">{user?.name}</h3>
          <p className="text-gray-500">{user?.role}</p>
          <div className="flex items-center gap-1.5 mt-1">
            <div className="w-2 h-2 rounded-full bg-cyber-green" />
            <span className="text-xs text-green-400">Online</span>
          </div>
        </div>
      </div>

      <form onSubmit={handleSave} className="space-y-4 max-w-md">
        <div>
          <label className="block text-sm text-gray-400 mb-1.5">Full Name</label>
          <input className="input-base" value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} />
        </div>
        <div>
          <label className="block text-sm text-gray-400 mb-1.5">Email Address</label>
          <input type="email" className="input-base" value={form.email} onChange={e => setForm(f => ({ ...f, email: e.target.value }))} />
        </div>
        <div>
          <label className="block text-sm text-gray-400 mb-1.5">Role</label>
          <input className="input-base" value={form.role} onChange={e => setForm(f => ({ ...f, role: e.target.value }))} />
        </div>
        <Button type="submit" variant="primary" icon={saved ? Check : undefined} className="justify-center">
          {saved ? 'Saved!' : 'Save Changes'}
        </Button>
      </form>
    </div>
  );
}

function SecurityTab() {
  const [twoFactor, setTwoFactor] = useState(false);

  return (
    <div className="space-y-6 max-w-lg">
      <div>
        <h3 className="font-semibold text-white mb-4 flex items-center gap-2"><Key size={16} className="text-cyber-cyan" /> Change Password</h3>
        <div className="space-y-3">
          <div>
            <label className="block text-sm text-gray-400 mb-1.5">Current Password</label>
            <input type="password" className="input-base" placeholder="••••••••" />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1.5">New Password</label>
            <input type="password" className="input-base" placeholder="••••••••" />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1.5">Confirm New Password</label>
            <input type="password" className="input-base" placeholder="••••••••" />
          </div>
          <Button variant="primary">Update Password</Button>
        </div>
      </div>

      <div className="border-t border-white/10 pt-6">
        <h3 className="font-semibold text-white mb-4 flex items-center gap-2"><Smartphone size={16} className="text-cyber-cyan" /> Two-Factor Authentication</h3>
        <div className="flex items-center justify-between p-4 glass rounded-xl">
          <div>
            <p className="text-sm font-medium text-white">Authenticator App</p>
            <p className="text-xs text-gray-500">Use an authenticator app to generate codes</p>
          </div>
          <button
            onClick={() => setTwoFactor(!twoFactor)}
            className={cn(
              'relative w-12 h-6 rounded-full transition-colors duration-200',
              twoFactor ? 'bg-cyber-cyan' : 'bg-white/10'
            )}
          >
            <div className={cn(
              'absolute top-1 w-4 h-4 rounded-full bg-white transition-transform duration-200',
              twoFactor ? 'translate-x-7' : 'translate-x-1'
            )} />
          </button>
        </div>
      </div>

      <div className="border-t border-white/10 pt-6">
        <h3 className="font-semibold text-white mb-4 flex items-center gap-2"><Monitor size={16} className="text-cyber-cyan" /> Active Sessions</h3>
        <div className="space-y-2">
          {[
            { device: 'Chrome on Windows', ip: '10.0.0.50', time: 'Current session', current: true },
            { device: 'Firefox on Linux', ip: '192.168.1.5', time: '2 days ago', current: false },
          ].map((session, i) => (
            <div key={i} className="flex items-center justify-between p-3 glass rounded-xl">
              <div>
                <p className="text-sm text-white">{session.device}</p>
                <p className="text-xs text-gray-500">{session.ip} · {session.time}</p>
              </div>
              {session.current ? (
                <span className="text-xs text-green-400 font-medium">Current</span>
              ) : (
                <button className="text-xs text-red-400 hover:text-red-300 transition-colors">Revoke</button>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function AppearanceTab() {
  const { accentColor, setAccentColor, animationIntensity, setAnimationIntensity } = useUIStore();

  return (
    <div className="space-y-6 max-w-md">
      <div>
        <h3 className="font-semibold text-white mb-4">Accent Color</h3>
        <div className="flex gap-3">
          {ACCENT_COLORS.map(c => (
            <button
              key={c.value}
              onClick={() => setAccentColor(c.value)}
              className={cn(
                'flex flex-col items-center gap-2 p-3 rounded-xl border transition-all',
                accentColor === c.value ? 'border-white/30 bg-white/10' : 'border-white/8 hover:border-white/15'
              )}
            >
              <div className="w-6 h-6 rounded-full" style={{ backgroundColor: c.color, boxShadow: `0 0 10px ${c.color}60` }} />
              <span className="text-xs text-gray-400">{c.name}</span>
            </button>
          ))}
        </div>
      </div>

      <div>
        <h3 className="font-semibold text-white mb-4">Animation Intensity</h3>
        <div className="flex gap-2">
          {['Low', 'Medium', 'High'].map(i => (
            <button
              key={i}
              onClick={() => setAnimationIntensity(i.toLowerCase())}
              className={cn(
                'flex-1 py-2.5 rounded-xl text-sm font-medium border transition-all',
                animationIntensity === i.toLowerCase() ? 'border-cyber-cyan/50 bg-cyber-cyan/10 text-cyber-cyan' : 'border-white/10 text-gray-400'
              )}
            >
              {i}
            </button>
          ))}
        </div>
      </div>

      <div>
        <h3 className="font-semibold text-white mb-4">Theme</h3>
        <div className="flex gap-2">
          {['Dark', 'Darker', 'OLED'].map(t => (
            <button
              key={t}
              className={cn(
                'flex-1 py-2.5 rounded-xl text-sm font-medium border transition-all',
                t === 'Dark' ? 'border-cyber-cyan/50 bg-cyber-cyan/10 text-cyber-cyan' : 'border-white/10 text-gray-400'
              )}
            >
              {t}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

function NotificationsTab() {
  const [settings, setSettings] = useState({
    criticalAlerts: true, scanComplete: true, highFindings: true, weeklyReport: false, loginAlerts: true,
  });

  const toggle = key => setSettings(s => ({ ...s, [key]: !s[key] }));

  const items = [
    { key: 'criticalAlerts', label: 'Critical Security Alerts', desc: 'Immediate notification for critical vulnerabilities' },
    { key: 'scanComplete', label: 'Scan Completion', desc: 'When a security scan finishes' },
    { key: 'highFindings', label: 'High-Risk Findings', desc: 'New high or critical severity findings' },
    { key: 'weeklyReport', label: 'Weekly Reports', desc: 'Automated weekly security summary' },
    { key: 'loginAlerts', label: 'Login Alerts', desc: 'New session from unknown device' },
  ];

  return (
    <div className="space-y-4 max-w-lg">
      {items.map(item => (
        <div key={item.key} className="flex items-center justify-between p-4 glass rounded-xl">
          <div>
            <p className="text-sm font-medium text-white">{item.label}</p>
            <p className="text-xs text-gray-500">{item.desc}</p>
          </div>
          <button
            onClick={() => toggle(item.key)}
            className={cn(
              'relative w-12 h-6 rounded-full transition-colors duration-200',
              settings[item.key] ? 'bg-cyber-cyan' : 'bg-white/10'
            )}
          >
            <div className={cn(
              'absolute top-1 w-4 h-4 rounded-full bg-white transition-transform duration-200',
              settings[item.key] ? 'translate-x-7' : 'translate-x-1'
            )} />
          </button>
        </div>
      ))}
    </div>
  );
}

export default function Settings() {
  const [activeTab, setActiveTab] = useState('profile');
  const { user } = useAuthStore();

  const tabContent = {
    profile: <ProfileTab user={user} />,
    security: <SecurityTab />,
    appearance: <AppearanceTab />,
    notifications: <NotificationsTab />,
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h2 className="text-2xl font-bold text-white mb-1">Settings</h2>
        <p className="text-gray-500 text-sm">Manage your account preferences and platform configuration</p>
      </div>

      <div className="flex gap-6">
        {/* Tab list */}
        <div className="w-48 space-y-1 flex-shrink-0">
          {TABS.map(tab => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={cn('w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all text-left',
                  activeTab === tab.id ? 'bg-cyber-cyan/10 text-cyber-cyan border border-cyber-cyan/20' : 'text-gray-400 hover:text-white hover:bg-white/5'
                )}
              >
                <Icon size={16} />
                {tab.label}
              </button>
            );
          })}
        </div>

        {/* Tab content */}
        <GlassCard className="flex-1 p-6">
          <motion.div
            key={activeTab}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2 }}
          >
            {tabContent[activeTab]}
          </motion.div>
        </GlassCard>
      </div>
    </div>
  );
}
