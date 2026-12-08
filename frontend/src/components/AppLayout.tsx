import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Briefcase,
  CheckSquare,
  Compass,
  FileCheck2,
  FileText,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  UserCircle,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ClassicAmbientBackground } from './ClassicAmbientBackground';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/jobs', label: 'Find Jobs', icon: Briefcase },
  { to: '/profile', label: 'My Profile', icon: UserCircle },
  { to: '/resume-studio', label: 'Resume Studio', icon: FileText },
  { to: '/ats-analyzer', label: 'ATS Analyzer', icon: FileCheck2 },
  { to: '/skill-gaps', label: 'Skill Gap Coach', icon: GraduationCap },
  { to: '/applications', label: 'My Applications', icon: CheckSquare },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const AppLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const navContent = (
    <div className="flex h-full flex-col justify-between bg-obsidian-900 text-cream-50 w-64 p-4 border-r border-obsidian-700">
      <div>
        <Link to="/dashboard" className="flex items-center gap-2.5 px-2 py-3 mb-6">
          <div className="h-9 w-9 rounded-xl bg-oak-500/20 border border-oak-400/50 flex items-center justify-center">
            <Compass className="h-5 w-5 text-oak-300" />
          </div>
          <div>
            <div className="font-bold text-base tracking-tight text-cream-50">AI CareerPilot</div>
            <div className="text-[11px] text-oak-300">Student Career Copilot</div>
          </div>
        </Link>

        <nav className="space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-oak-400 text-obsidian-950 font-semibold shadow-sm'
                    : 'text-cream-200/80 hover:bg-obsidian-800 hover:text-oak-200'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="border-t border-obsidian-700 pt-4 mt-4">
        <div className="px-3 mb-3">
          <div className="text-sm font-semibold text-cream-50 truncate">{user?.full_name}</div>
          <div className="text-xs text-oak-300/80 truncate">{user?.email}</div>
        </div>
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm text-cream-200/80 hover:bg-obsidian-800 hover:text-oak-300 transition-colors"
        >
          <LogOut className="h-4 w-4" />
          <span>Sign Out / Switch User</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen lg:h-screen lg:overflow-hidden flex bg-cream-100 text-obsidian-900">
      <aside className="hidden lg:block shrink-0 h-screen sticky top-0 z-20">{navContent}</aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="relative z-10 h-full">{navContent}</div>
          <div className="flex-1 bg-obsidian-950/70" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      <div className="relative flex-1 flex flex-col min-w-0 lg:h-screen lg:overflow-y-auto overflow-x-hidden">
        <div className="pointer-events-none fixed inset-y-0 right-0 left-0 lg:left-64 overflow-hidden z-0">
          <ClassicAmbientBackground variant="workspace" />
        </div>

        <header className="relative z-10 lg:hidden sticky top-0 flex items-center justify-between bg-cream-50/90 backdrop-blur border-b border-cream-200 px-4 py-3">
          <Link to="/dashboard" className="flex items-center gap-2 font-bold text-obsidian-900">
            <Compass className="h-5 w-5 text-oak-600" />
            <span>AI CareerPilot</span>
          </Link>
          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="p-2 rounded-lg text-obsidian-700 hover:bg-cream-200"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </header>

        <main className="relative z-10 flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto min-w-0">{children}</main>
      </div>
    </div>
  );
};
