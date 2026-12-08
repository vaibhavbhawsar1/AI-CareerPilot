import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Briefcase,
  CheckCircle2,
  Compass,
  FileCheck2,
  FileText,
  GraduationCap,
  Layers,
  Target,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const MODULES = [
  {
    num: '01',
    title: 'AI Job Discovery',
    desc: 'Aggregate verified student internships & fresher roles from curated adapters and custom job descriptions.',
    icon: Briefcase,
  },
  {
    num: '02',
    title: 'Smart Job Matching',
    desc: 'Rank every opportunity using skill coverage, semantic similarity, project relevance, and eligibility.',
    icon: Target,
  },
  {
    num: '03',
    title: 'Resume Studio',
    desc: 'Generate job-specific resumes strictly grounded in your verified profile—never inventing skills—and export PDF/DOCX.',
    icon: FileText,
  },
  {
    num: '04',
    title: 'ATS Analyzer',
    desc: 'Evaluate keyword coverage, section structure, formatting, and readability with actionable improvement tips.',
    icon: FileCheck2,
  },
  {
    num: '05',
    title: 'Skill Gap Coach',
    desc: 'Identify missing skills for any role (G = R − C) and get curated free external learning resources.',
    icon: GraduationCap,
  },
  {
    num: '06',
    title: 'Application Tracker',
    desc: 'Track Saved, Applied, Interview, and Rejected stages, notes, dates, and original application URLs.',
    icon: CheckCircle2,
  },
  {
    num: '07',
    title: 'Candidate Profile & Integrations',
    desc: 'Parse PDF/DOCX resumes automatically, verify your details, and manage authorized GitHub/LinkedIn links.',
    icon: Layers,
  },
];

export const LandingPage: React.FC = () => {
  const { token } = useAuth();

  return (
    <div className="min-h-screen bg-white text-slate-900 flex flex-col">
      {/* Navbar */}
      <header className="sticky top-0 z-30 bg-white/90 backdrop-blur border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-brand-600 flex items-center justify-center text-white shadow-sm">
              <Compass className="h-5 w-5" />
            </div>
            <span className="font-bold text-lg tracking-tight">AI CareerPilot</span>
          </div>
          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-600">
            <a href="#how-it-works" className="hover:text-brand-600">How It Works</a>
            <a href="#features" className="hover:text-brand-600">Modules</a>
            <a href="#contact" className="hover:text-brand-600">Contact</a>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              to={token ? '/dashboard' : '/auth'}
              className="text-sm font-medium text-slate-700 hover:text-brand-600 px-3 py-2"
            >
              {token ? 'Open Dashboard' : 'Log In'}
            </Link>
            <Link
              to={token ? '/dashboard' : '/auth?mode=register'}
              className="inline-flex items-center gap-1.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold px-4 py-2.5 shadow-sm transition-colors"
            >
              Get Started
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden bg-gradient-to-b from-brand-50 via-white to-white pt-16 pb-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <div className="inline-flex items-center gap-2 rounded-full bg-slate-100 border border-slate-200 text-slate-700 px-4 py-1.5 text-xs font-semibold mb-6">
            <Compass className="h-3.5 w-3.5 text-brand-600" />
            Built for College Students & Freshers · AI + NLP Career Platform
          </div>
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-slate-900 max-w-4xl mx-auto leading-tight">
            Your Career Journey, <span className="text-brand-600">Powered by AI</span>
          </h1>
          <p className="mt-6 text-lg text-slate-600 max-w-2xl mx-auto">
            Discover suitable internships and fresher roles, understand your eligibility, generate
            job-specific resumes from verified facts, close missing skill gaps, and track every
            application in one unified workspace.
          </p>
          <div className="mt-9 flex flex-wrap justify-center gap-4">
            <Link
              to={token ? '/dashboard' : '/auth?mode=register'}
              className="inline-flex items-center gap-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold px-6 py-3.5 shadow-lg shadow-brand-600/20 transition-all"
            >
              Get Started Free
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/auth"
              className="inline-flex items-center gap-2 rounded-xl bg-white border border-slate-300 hover:border-brand-400 text-slate-800 font-semibold px-6 py-3.5 transition-all"
            >
              Sign In
            </Link>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-16 bg-slate-50 border-y border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-slate-900">How It Works</h2>
            <p className="mt-2 text-slate-600">From resume upload to verified job application in 4 guided steps.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
            {[
              { step: 'Step 1', title: 'Upload & Verify Profile', body: 'Upload PDF/DOCX resume; AI extracts skills, CGPA & projects for your verification.' },
              { step: 'Step 2', title: 'Discover & Match Jobs', body: 'AI computes compatibility M = 0.40K + 0.30S + 0.20P + 0.10E across curated roles.' },
              { step: 'Step 3', title: 'Tailor & Analyze ATS', body: 'Generate a factual, job-specific resume, run ATS compatibility checks, and export PDF/DOCX.' },
              { step: 'Step 4', title: 'Bridge Gaps & Apply', body: 'Close missing skills with free resources, apply on the official portal, and track progress.' },
            ].map((item) => (
              <div key={item.step} className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm">
                <div className="text-xs font-bold uppercase tracking-wider text-brand-600 mb-2">{item.step}</div>
                <h3 className="font-bold text-slate-900 text-lg mb-2">{item.title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{item.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features / 7 Modules */}
      <section id="features" className="py-20 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-slate-900">7 Integrated Platform Modules</h2>
            <p className="mt-2 text-slate-600">Everything a final-year student needs from discovery to offer tracking.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {MODULES.map(({ num, title, desc, icon: Icon }) => (
              <div key={num} className="rounded-2xl border border-slate-200 p-6 hover:border-brand-300 hover:shadow-md transition-all">
                <div className="flex items-center justify-between mb-4">
                  <div className="h-10 w-10 rounded-xl bg-brand-50 text-brand-600 flex items-center justify-center">
                    <Icon className="h-5 w-5" />
                  </div>
                  <span className="text-xs font-bold text-slate-400">{num}</span>
                </div>
                <h3 className="font-bold text-lg text-slate-900 mb-2">{title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer id="contact" className="mt-auto bg-slate-900 text-slate-300 py-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2 font-semibold text-white">
            <Compass className="h-5 w-5 text-brand-500" />
            <span>AI CareerPilot</span>
          </div>
          <p className="text-xs text-slate-400">
            Final-Year B.Tech CSE Project · AI + NLP + Full-Stack Development · Contact: support@careerpilot.ai
          </p>
        </div>
      </footer>
    </div>
  );
};
