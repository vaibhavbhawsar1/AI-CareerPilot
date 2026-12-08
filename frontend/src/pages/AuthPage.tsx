import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Compass, KeyRound, Lock, Mail, ShieldCheck, User } from 'lucide-react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';

export const AuthPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialMode = searchParams.get('mode') === 'register' ? 'register' : 'login';
  const [mode, setMode] = useState<'login' | 'register' | 'forgot'>(initialMode);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');

  const { token, login, register, logout, loading } = useAuth();
  const navigate = useNavigate();

  const switchMode = (nextMode: 'login' | 'register' | 'forgot') => {
    setMode(nextMode);
    setFullName('');
    setEmail('');
    setPassword('');
    setNewPassword('');
    setError('');
    setInfo('');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setInfo('');

    try {
      if (mode === 'login') {
        if (!email.includes('@') || password.length < 6) {
          setError('Please enter a valid email and a password of at least 6 characters.');
          return;
        }
        await login(email, password);
        navigate('/dashboard');
      } else if (mode === 'register') {
        if (fullName.trim().length < 2) {
          setError('Please enter your full name.');
          return;
        }
        if (!email.includes('@') || password.length < 6) {
          setError('Enter a valid email and a password of at least 6 characters.');
          return;
        }
        await register(fullName, email, password);
        navigate('/profile');
      } else {
        if (!email.includes('@') || newPassword.length < 6) {
          setError('Enter your registered email and a new password (min 6 chars).');
          return;
        }
        const res = await apiRequest<{ message: string }>('/auth/forgot-password', {
          method: 'POST',
          body: JSON.stringify({ email, new_password: newPassword }),
        });
        setInfo(res.message);
        setMode('login');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed');
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-obsidian-950 via-obsidian-900 to-oak-900 flex items-center justify-center p-4">
      <div className="w-full max-w-4xl grid grid-cols-1 md:grid-cols-2 bg-cream-50 rounded-3xl overflow-hidden shadow-2xl border border-oak-400/20">
        {/* Left panel */}
        <div className="bg-obsidian-900 text-cream-50 p-8 flex flex-col justify-between border-r border-obsidian-700">
          <div>
            <Link to="/" className="inline-flex items-center gap-2 font-bold text-lg text-cream-50 mb-8">
              <Compass className="h-6 w-6 text-oak-400" />
              <span>AI CareerPilot</span>
            </Link>
            <h2 className="text-2xl font-bold leading-snug mb-3 text-cream-50">
              Discover roles that fit your B.Tech profile—and tailor your resume honestly.
            </h2>
            <p className="text-sm text-cream-200/80 leading-relaxed">
              Upload your PDF or DOCX resume once, verify extracted skills, inspect compatibility
              scores, and track every application in one place.
            </p>
          </div>

          <div className="mt-8 rounded-2xl bg-obsidian-800 border border-oak-400/25 p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-oak-300 uppercase tracking-wider mb-2">
              <ShieldCheck className="h-4 w-4 text-oak-400" />
              Live End-to-End Workspace
            </div>
            <p className="text-xs text-cream-200/80 leading-relaxed">
              Create your account, upload your PDF/DOCX resume for instant NLP extraction, sync real
              live jobs from public job boards, and export job-ready LaTeX resumes grounded strictly in verified skills.
            </p>
          </div>
        </div>

        {/* Right sliding/tabbed form */}
        <div className="p-8 flex flex-col justify-center bg-cream-50">
          <div className="flex rounded-xl bg-cream-200/70 p-1 mb-6">
            <button
              type="button"
              onClick={() => switchMode('login')}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg transition-all ${
                mode === 'login' ? 'bg-obsidian-900 text-oak-200 shadow-sm' : 'text-obsidian-700'
              }`}
            >
              Log In
            </button>
            <button
              type="button"
              onClick={() => switchMode('register')}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg transition-all ${
                mode === 'register' ? 'bg-obsidian-900 text-oak-200 shadow-sm' : 'text-obsidian-700'
              }`}
            >
              Create Account
            </button>
          </div>

          {token && (
            <div className="mb-4 rounded-xl bg-oak-100 border border-oak-300 px-3.5 py-2.5 text-xs text-obsidian-800 flex items-center justify-between gap-2">
              <span>You are currently signed in. Start a fresh session for a new person?</span>
              <button
                type="button"
                onClick={logout}
                className="shrink-0 font-bold text-obsidian-900 underline hover:text-oak-800"
              >
                Clear Session
              </button>
            </div>
          )}

          <h3 className="text-xl font-bold text-obsidian-900 mb-1">
            {mode === 'login' && 'Welcome back'}
            {mode === 'register' && 'Create your student profile'}
            {mode === 'forgot' && 'Reset your password'}
          </h3>
          <p className="text-sm text-obsidian-600 mb-5">
            {mode === 'login' && 'Sign in to access your career dashboard.'}
            {mode === 'register' && 'Start matching with internships & fresher roles.'}
            {mode === 'forgot' && 'Enter your email and choose a new password.'}
          </p>

          {error && (
            <div className="mb-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm px-3.5 py-2.5">
              {error}
            </div>
          )}
          {info && (
            <div className="mb-4 rounded-xl bg-oak-100 border border-oak-300 text-oak-900 text-sm px-3.5 py-2.5">
              {info}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <div>
                <label className="block text-xs font-semibold text-obsidian-700 mb-1">Full Name</label>
                <div className="relative">
                  <User className="h-4 w-4 text-oak-500 absolute left-3 top-3" />
                  <input
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g., Priya Nair"
                    className="w-full rounded-xl border border-cream-300 bg-white pl-9 pr-3 py-2.5 text-sm focus:border-oak-500 focus:outline-none"
                    required
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-obsidian-700 mb-1">Email Address</label>
              <div className="relative">
                <Mail className="h-4 w-4 text-oak-500 absolute left-3 top-3" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="student@university.edu"
                  className="w-full rounded-xl border border-cream-300 bg-white pl-9 pr-3 py-2.5 text-sm focus:border-oak-500 focus:outline-none"
                  required
                />
              </div>
            </div>

            {mode !== 'forgot' ? (
              <div>
                <label className="block text-xs font-semibold text-obsidian-700 mb-1">Password</label>
                <div className="relative">
                  <Lock className="h-4 w-4 text-oak-500 absolute left-3 top-3" />
                  <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 6 characters"
                    className="w-full rounded-xl border border-cream-300 bg-white pl-9 pr-3 py-2.5 text-sm focus:border-oak-500 focus:outline-none"
                    required
                  />
                </div>
              </div>
            ) : (
              <div>
                <label className="block text-xs font-semibold text-obsidian-700 mb-1">New Password</label>
                <div className="relative">
                  <KeyRound className="h-4 w-4 text-oak-500 absolute left-3 top-3" />
                  <input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="Minimum 6 characters"
                    className="w-full rounded-xl border border-cream-300 bg-white pl-9 pr-3 py-2.5 text-sm focus:border-oak-500 focus:outline-none"
                    required
                  />
                </div>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 font-semibold py-2.5 text-sm shadow-sm border border-oak-400/25 transition-colors disabled:opacity-60"
            >
              {loading
                ? 'Please wait...'
                : mode === 'login'
                  ? 'Log In'
                  : mode === 'register'
                    ? 'Create Account'
                    : 'Update Password'}
            </button>
          </form>

          <div className="mt-4 text-center">
            {mode !== 'forgot' ? (
              <button
                type="button"
                onClick={() => {
                  setMode('forgot');
                  setError('');
                }}
                className="text-xs font-medium text-oak-700 hover:underline"
              >
                Forgot password?
              </button>
            ) : (
              <button
                type="button"
                onClick={() => setMode('login')}
                className="text-xs font-medium text-obsidian-700 hover:underline"
              >
                Back to Log In
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
