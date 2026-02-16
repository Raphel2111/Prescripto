import { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Dashboard from './components/Dashboard';
import Login from './components/Login';
import Pricing from './components/Pricing';
import Settings from './components/Settings';
import Reports from './components/Reports';
import Inventory from './components/Inventory';
import Suppliers from './components/Suppliers';
import Integrations from './components/Integrations';
import Cashflow from './components/Cashflow';
import { Toaster } from 'sonner';

import Layout from './components/Layout';
import Marketing from './components/Marketing';
import SEOAudit from './components/SEO';
import UpgradePage from './pages/UpgradePage';
import OnboardingFlow from './components/OnboardingFlow';
import { PlanProvider } from './components/FeatureGate';
import AchievementsPanel from './components/AchievementsPanel';
import AdminDashboard from './components/AdminDashboard';

import { AuthProvider, useAuth } from './context/AuthContext';

function AppContent() {
  const { token, logout } = useAuth();

  if (!token) {
    return <Login />;
  }

  return (
    <PlanProvider>
      <Router>
        <Routes>
          <Route path="/onboarding" element={<OnboardingFlow onComplete={() => window.location.href = '/'} />} />
          <Route path="/upgrade" element={<UpgradePage />} />
          <Route element={<Layout onLogout={logout} />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/pricing" element={<Pricing />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/suppliers" element={<Suppliers />} />
            <Route path="/integrations" element={<Integrations />} />
            <Route path="/inventory" element={<Inventory />} />
            <Route path="/marketing" element={<Marketing />} />
            <Route path="/seo" element={<SEOAudit />} />
            <Route path="/cashflow" element={<Cashflow />} />
            <Route path="/achievements" element={<AchievementsPanel />} />
            <Route path="/admin" element={<AdminDashboard />} />
            <Route path="*" element={<Navigate to="/" />} />
          </Route>
        </Routes>
        <Toaster position="top-right" richColors />
      </Router>
    </PlanProvider>
  );
}

function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}

export default App;

