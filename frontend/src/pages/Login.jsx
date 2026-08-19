import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Eye, EyeOff, Crosshair, Shield, Globe, Activity } from 'lucide-react';
import { Canvas } from '@react-three/fiber';
import { OrbitControls, Sphere } from '@react-three/drei';
import { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { useAuthStore } from '../store';
import { Button } from '../components/ui/Button';

function LoginGlobe() {
  const meshRef = useRef();
  const gridRef = useRef();
  useFrame((state) => {
    if (meshRef.current) meshRef.current.rotation.y = state.clock.elapsedTime * 0.08;
    if (gridRef.current) gridRef.current.rotation.y = state.clock.elapsedTime * 0.12;
  });

  return (
    <group>
      <mesh ref={meshRef}>
        <sphereGeometry args={[2.5, 48, 48]} />
        <meshStandardMaterial color="#0a0f1e" roughness={0.8} metalness={0.3} />
      </mesh>
      <mesh ref={gridRef}>
        <sphereGeometry args={[2.51, 20, 20]} />
        <meshBasicMaterial color="#06b6d4" wireframe transparent opacity={0.15} />
      </mesh>
      <Sphere args={[2.7, 32, 32]}>
        <meshBasicMaterial color="#06b6d4" transparent opacity={0.04} side={2} />
      </Sphere>
      {/* Orbit ring */}
      <mesh rotation={[Math.PI / 3, 0, 0]}>
        <torusGeometry args={[3.2, 0.02, 8, 80]} />
        <meshBasicMaterial color="#8b5cf6" transparent opacity={0.4} />
      </mesh>
    </group>
  );
}

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPass, setShowPass] = useState(false);
  const [remember, setRemember] = useState(false);
  const { login, isLoading, error } = useAuthStore();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    const success = await login(email, password);
    if (success) navigate('/');
  };

  return (
    <div className="min-h-screen bg-cyber-black flex overflow-hidden relative">
      {/* Background grid */}
      <div className="absolute inset-0 bg-grid-pattern bg-grid opacity-50" />

      {/* Left Panel — Branding */}
      <div className="hidden lg:flex flex-1 flex-col items-center justify-center relative p-12">
        {/* 3D Globe */}
        <div className="w-full max-w-md h-80 mb-8">
          <Canvas camera={{ position: [0, 0, 6], fov: 50 }} gl={{ antialias: true, alpha: true }}>
            <ambientLight intensity={0.4} />
            <pointLight position={[5, 5, 5]} color="#06b6d4" intensity={1} />
            <pointLight position={[-5, -5, -3]} color="#8b5cf6" intensity={0.5} />
            <LoginGlobe />
            <OrbitControls enableZoom={false} enablePan={false} autoRotate autoRotateSpeed={0.8} />
          </Canvas>
        </div>

        {/* Branding */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="text-center"
        >
          <div className="flex items-center justify-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-2xl bg-cyber-cyan/20 border border-cyber-cyan/30 flex items-center justify-center">
              <Crosshair size={20} className="text-cyber-cyan" />
            </div>
            <span className="text-3xl font-bold font-mono">Recon<span className="text-cyber-cyan">X</span></span>
          </div>
          <p className="text-xl text-gray-300 font-medium mb-3">
            Security starts with visibility.
          </p>
          <p className="text-gray-500 text-sm max-w-sm">
            Advanced security operations platform for real-time network monitoring, vulnerability assessment, and threat intelligence.
          </p>

          <div className="flex items-center justify-center gap-8 mt-8">
            {[
              { icon: Shield, label: 'Threat Detection' },
              { icon: Globe, label: 'Network Mapping' },
              { icon: Activity, label: 'Real-time Monitoring' },
            ].map(({ icon: Icon, label }) => (
              <div key={label} className="flex flex-col items-center gap-2 text-center">
                <div className="w-10 h-10 rounded-xl glass flex items-center justify-center">
                  <Icon size={16} className="text-cyber-cyan" />
                </div>
                <span className="text-xs text-gray-500">{label}</span>
              </div>
            ))}
          </div>
        </motion.div>
      </div>

      {/* Right Panel — Login Form */}
      <div className="flex-1 lg:max-w-md flex items-center justify-center p-6 relative">
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5 }}
          className="w-full max-w-sm"
        >
          {/* Mobile logo */}
          <div className="flex items-center gap-2 mb-8 lg:hidden">
            <Crosshair size={20} className="text-cyber-cyan" />
            <span className="text-xl font-bold font-mono">Recon<span className="text-cyber-cyan">X</span></span>
          </div>

          <div className="glass-strong rounded-3xl p-8 border border-white/10"
            style={{ boxShadow: '0 0 60px rgba(6,182,212,0.1), 0 25px 50px rgba(0,0,0,0.5)' }}
          >
            <div className="mb-8">
              <h2 className="text-2xl font-bold text-white mb-1">Welcome back</h2>
              <p className="text-gray-500 text-sm">Sign in to your SOC dashboard</p>
            </div>

            {error && (
              <motion.div
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                className="mb-4 p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-sm"
              >
                {error}
              </motion.div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm text-gray-400 mb-1.5">Email address</label>
                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  placeholder="analyst@reconx.io"
                  className="input-base"
                  required
                />
              </div>

              <div>
                <label className="block text-sm text-gray-400 mb-1.5">Password</label>
                <div className="relative">
                  <input
                    id="password"
                    type={showPass ? 'text' : 'password'}
                    value={password}
                    onChange={e => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="input-base pr-10"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPass(!showPass)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-500 hover:text-white transition-colors"
                  >
                    {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={remember}
                    onChange={e => setRemember(e.target.checked)}
                    className="w-4 h-4 rounded accent-cyber-cyan"
                  />
                  <span className="text-sm text-gray-400">Remember me</span>
                </label>
                <button type="button" className="text-sm text-cyber-cyan hover:text-cyber-cyan/80 transition-colors">
                  Forgot password?
                </button>
              </div>

              <Button
                type="submit"
                variant="primary"
                size="lg"
                loading={isLoading}
                className="w-full justify-center"
              >
                Sign In
              </Button>

              <div className="relative flex items-center gap-3">
                <div className="flex-1 border-t border-white/10" />
                <span className="text-xs text-gray-500">or</span>
                <div className="flex-1 border-t border-white/10" />
              </div>

              <button
                type="button"
                className="w-full flex items-center justify-center gap-3 py-3 px-4 rounded-xl border border-white/10 text-gray-300 hover:bg-white/5 hover:border-white/20 transition-all text-sm font-medium"
              >
                <svg viewBox="0 0 24 24" width="16" height="16">
                  <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                  <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                  <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
                  <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
                </svg>
                Continue with Google
              </button>
            </form>

            <p className="text-center text-sm text-gray-500 mt-6">
              Don't have an account?{' '}
              <Link to="/register" className="text-cyber-cyan hover:text-cyber-cyan/80 transition-colors font-medium">
                Create account
              </Link>
            </p>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
