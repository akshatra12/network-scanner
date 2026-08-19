import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Suspense, lazy } from 'react';
import { AnimatePresence } from 'framer-motion';
import DashboardLayout from './components/layout/DashboardLayout';
import { useAuthStore } from './store';
import { PageLoader } from './components/ui/StatusIndicator';

// Eager-loaded auth pages
import Login from './pages/Login';
import Register from './pages/Register';

// Lazy-loaded app pages for performance
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Targets = lazy(() => import('./pages/Targets'));
const Scans = lazy(() => import('./pages/Scans'));
const HostDiscovery = lazy(() => import('./pages/HostDiscovery'));
const Findings = lazy(() => import('./pages/Findings'));
const Network = lazy(() => import('./pages/Network'));
const Reports = lazy(() => import('./pages/Reports'));
const Activity = lazy(() => import('./pages/Activity'));
const Settings = lazy(() => import('./pages/Settings'));

// Protected route wrapper
function ProtectedRoute({ children }) {
  const { isAuthenticated } = useAuthStore();
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return children;
}

// Public route - redirect to dashboard if already logged in
function PublicRoute({ children }) {
  const { isAuthenticated } = useAuthStore();
  if (isAuthenticated) return <Navigate to="/" replace />;
  return children;
}

function AppRoutes() {
  return (
    <Suspense fallback={<PageLoader />}>
      <Routes>
        {/* Public routes */}
        <Route path="/login" element={<PublicRoute><Login /></PublicRoute>} />
        <Route path="/register" element={<PublicRoute><Register /></PublicRoute>} />

        {/* Protected dashboard routes */}
        <Route path="/*" element={
          <ProtectedRoute>
            <DashboardLayout>
              <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/targets" element={<Targets />} />
                <Route path="/scans" element={<Scans />} />
                <Route path="/host-discovery" element={<HostDiscovery />} />
                <Route path="/findings" element={<Findings />} />
                <Route path="/network" element={<Network />} />
                <Route path="/reports" element={<Reports />} />
                <Route path="/activity" element={<Activity />} />
                <Route path="/settings" element={<Settings />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </DashboardLayout>
          </ProtectedRoute>
        } />
      </Routes>
    </Suspense>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
