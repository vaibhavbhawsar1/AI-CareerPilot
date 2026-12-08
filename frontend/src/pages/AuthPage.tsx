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

  const { login, register, loading } = useAuth();
  const navigate = useNavigate();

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
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-brand-900 to-slate-900 flex items-center justify-center p-4">
      <div className="w-full max-w-4xl grid grid-cols-1 md:grid-cols-2 bg-white rounded-3xl overflow-hidden shadow-2xl">
        {/* Left panel */}
        <div className="bg-slate-900 text-white p-8 flex flex-col justify-between">
          <div>
            <Link to="/" className="inline-flex items-center gap-2 font-bold text-lg text-white mb-8">
              <Compass className="h-6 w-6 text-brand-500" />
              <span>AI CareerPilot</span>
            </Link>
            <h2 className="text-2xl font-bold leading-snug mb-3">
              Discover roles that fit your B.Tech profile—and tailor your resume honestly.
            </h2>
            <p className="text-sm text-slate-300 leading-relaxed">
              Upload your PDF or DOCX resume once, verify extracted skills, inspect AI compatibility
              scores, and track every application in one place.
            </p>
          </div>

          <div className="mt-8 rounded-2xl bg-slate-800/80 border border-slate-700 p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-emerald-400 uppercase tracking-wider mb-2">
              <ShieldCheck className="h-4 w-4" />
              Live End-to-End Workspace
            </div>
            <p className="text-xs text-slate-300 leading-relaxed">
              Create your account, upload your PDF/DOCX resume for instant NLP extraction, sync real
              live jobs from public job boards, and build tailored resumes grounded strictly in your verified skills.
            </p>
          </div>
        </div>

        {/* Right sliding/tabbed form */}
        <div className="p-8 flex flex-col justify-center">
          <div className="flex rounded-xl bg-slate-100 p-1 mb-6">
            <button
              type="button"
              onClick={() => {
                setMode('login');
                setError('');
              }}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg transition-all ${
                mode === 'login' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
              }`}
            >
              Log In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register');
                setError('');
              }}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg transition-all ${
                mode === 'register' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'
              }`}
            >
              Create Account
            </button>
          </div>

          <h3 className="text-xl font-bold text-slate-900 mb-1">
            {mode === 'login' && 'Welcome back'}
            {mode === 'register' && 'Create your student profile'}
            {mode === 'forgot' && 'Reset your password'}
          </h3>
          <p className="text-sm text-slate-500 mb-5">
            {mode === 'login' && 'Sign in to access your AI career dashboard.'}
            {mode === 'register' && 'Start matching with internships & fresher roles.'}
            {mode === 'forgot' && 'Enter your email and choose a new password.'}
          </p>

          {error && (
            <div className="mb-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm px-3.5 py-2.5">
              {error}
            </div>
          )}
          {info && (
            <div className="mb-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 text-sm px-3.5 py-2.5">
              {info}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
                <div className="relative">
                  <User className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
                  <input
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g., Priya Nair"
                    className="w-full rounded-xl border border-slate-300 pl-9 pr-3 py-2.5 text-sm focus:border-brand-500 focus:outline-none"
                    required
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Email Address</label>
              <div className="relative">
                <Mail className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="student@university.edu"
                  className="w-full rounded-xl border border-slate-300 pl-9 pr-3 py-2.5 text-sm focus:border-brand-500 focus:outline-none"
                  required
                />
              </div>
            </div>

            {mode !== 'forgot' ? (
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
                <div className="relative">
                  <Lock className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
                  <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 6 characters"
                    className="w-full rounded-xl border border-slate-300 pl-9 pr-3 py-2.5 text-sm focus:border-brand-500 focus:outline-none"
                    required
                  />
                </div>
              </div>
            ) : (
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">New Password</label>
                <div className="relative">
                  <KeyRound className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
                  <input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="Minimum 6 characters"
                    className="w-full rounded-xl border border-slate-300 pl-9 pr-3 py-2.5 text-sm focus:border-brand-500 focus:outline-none"
                    required
                  />
                </div>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold py-2.5 text-sm shadow-sm transition-colors disabled:opacity-60"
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
                className="text-xs font-medium text-brand-600 hover:underline"
              >
                Forgot password?
              </button>
            ) : (
              <button
                type="button"
                onClick={() => setMode('login')}
                className="text-xs font-medium text-slate-600 hover:underline"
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
