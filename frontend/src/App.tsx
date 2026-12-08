import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppLayout } from './components/AppLayout';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ApplicationsPage } from './pages/ApplicationsPage';
import { ATSAnalyzerPage } from './pages/ATSAnalyzerPage';
import { AuthPage } from './pages/AuthPage';
import { DashboardPage } from './pages/DashboardPage';
import { JobDetailPage } from './pages/JobDetailPage';
import { JobsPage } from './pages/JobsPage';
import { LandingPage } from './pages/LandingPage';
import { ProfilePage } from './pages/ProfilePage';
import { ResumeStudioPage } from './pages/ResumeStudioPage';
import { SettingsPage } from './pages/SettingsPage';
import { SkillGapPage } from './pages/SkillGapPage';

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { token, user, sessionReady } = useAuth();
  if (!sessionReady) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-cream-100 text-obsidian-700 text-sm">
        Initializing clean session...
      </div>
    );
  }
  if (!token) {
    return <Navigate to="/auth" replace />;
  }
  return <AppLayout key={user?.user_id ?? 'anon'}>{children}</AppLayout>;
};

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/auth" element={<AuthPage />} />
          <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
          <Route path="/profile" element={<ProtectedRoute><ProfilePage /></ProtectedRoute>} />
          <Route path="/jobs" element={<ProtectedRoute><JobsPage /></ProtectedRoute>} />
          <Route path="/jobs/:id" element={<ProtectedRoute><JobDetailPage /></ProtectedRoute>} />
          <Route path="/resume-studio" element={<ProtectedRoute><ResumeStudioPage /></ProtectedRoute>} />
          <Route path="/ats-analyzer" element={<ProtectedRoute><ATSAnalyzerPage /></ProtectedRoute>} />
          <Route path="/skill-gaps" element={<ProtectedRoute><SkillGapPage /></ProtectedRoute>} />
          <Route path="/applications" element={<ProtectedRoute><ApplicationsPage /></ProtectedRoute>} />
          <Route path="/settings" element={<ProtectedRoute><SettingsPage /></ProtectedRoute>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
