import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Eye, EyeOff, Crosshair } from 'lucide-react';
import { useAuthStore } from '../store';
import { Button } from '../components/ui/Button';

export default function Register() {
  const [form, setForm] = useState({ name: '', email: '', password: '', confirm: '' });
  const [showPass, setShowPass] = useState(false);
  const { register, isLoading, error } = useAuthStore();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (form.password !== form.confirm) return;
    const success = await register(form.name, form.email, form.password);
    if (success) navigate('/');
  };

  const update = (field) => (e) => setForm(f => ({ ...f, [field]: e.target.value }));

  return (
    <div className="min-h-screen bg-cyber-black flex items-center justify-center p-6 relative">
      <div className="absolute inset-0 bg-grid-pattern bg-grid opacity-50" />
      <div className="absolute inset-0 bg-radial-glow opacity-30" />

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-sm relative z-10"
      >
        <div className="flex items-center gap-2 mb-8 justify-center">
          <Crosshair size={22} className="text-cyber-cyan" />
          <span className="text-2xl font-bold font-mono">Recon<span className="text-cyber-cyan">X</span></span>
        </div>

        <div className="glass-strong rounded-3xl p-8 border border-white/10">
          <div className="mb-6">
            <h2 className="text-2xl font-bold text-white mb-1">Create account</h2>
            <p className="text-gray-500 text-sm">Join the ReconX security platform</p>
          </div>

          {error && (
            <div className="mb-4 p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-sm">{error}</div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm text-gray-400 mb-1.5">Full Name</label>
              <input id="name" type="text" value={form.name} onChange={update('name')} placeholder="Alex Chen" className="input-base" required />
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1.5">Email address</label>
              <input id="reg-email" type="email" value={form.email} onChange={update('email')} placeholder="analyst@reconx.io" className="input-base" required />
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1.5">Password</label>
              <div className="relative">
                <input id="reg-password" type={showPass ? 'text' : 'password'} value={form.password} onChange={update('password')} placeholder="••••••••" className="input-base pr-10" required />
                <button type="button" onClick={() => setShowPass(!showPass)} className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-white">
                  {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1.5">Confirm Password</label>
              <input id="confirm-password" type="password" value={form.confirm} onChange={update('confirm')} placeholder="••••••••" className="input-base" required />
              {form.confirm && form.password !== form.confirm && (
                <p className="text-red-400 text-xs mt-1">Passwords don't match</p>
              )}
            </div>

            <Button type="submit" variant="primary" size="lg" loading={isLoading} className="w-full justify-center">
              Create Account
            </Button>
          </form>

          <p className="text-center text-sm text-gray-500 mt-6">
            Already have an account?{' '}
            <Link to="/login" className="text-cyber-cyan hover:text-cyber-cyan/80 transition-colors font-medium">Sign in</Link>
          </p>
        </div>
      </motion.div>
    </div>
  );
}
