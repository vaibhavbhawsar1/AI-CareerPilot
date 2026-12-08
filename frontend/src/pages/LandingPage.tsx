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
import { ClassicAmbientBackground } from '../components/ClassicAmbientBackground';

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
    desc: 'Generate job-specific LaTeX & ATS resumes grounded strictly in your verified profile—export PDF, .TEX, or DOCX.',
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
    <div className="min-h-screen bg-cream-100 text-obsidian-900 flex flex-col">
      {/* Navbar */}
      <header className="sticky top-0 z-30 bg-cream-50/95 backdrop-blur border-b border-cream-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-obsidian-900 border border-oak-400/40 flex items-center justify-center text-oak-300 shadow-sm">
              <Compass className="h-5 w-5" />
            </div>
            <span className="font-bold text-lg tracking-tight text-obsidian-900">AI CareerPilot</span>
          </div>
          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-obsidian-700">
            <a href="#how-it-works" className="hover:text-oak-600 transition-colors">How It Works</a>
            <a href="#features" className="hover:text-oak-600 transition-colors">Modules</a>
            <a href="#contact" className="hover:text-oak-600 transition-colors">Contact</a>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              to={token ? '/dashboard' : '/auth'}
              className="text-sm font-medium text-obsidian-800 hover:text-oak-600 px-3 py-2 transition-colors"
            >
              {token ? 'Open Dashboard' : 'Log In'}
            </Link>
            <Link
              to={token ? '/dashboard' : '/auth?mode=register'}
              className="inline-flex items-center gap-1.5 rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 text-sm font-semibold px-4 py-2.5 border border-oak-400/30 shadow-sm transition-colors"
            >
              Get Started
              <ArrowRight className="h-4 w-4 text-oak-400" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden bg-gradient-to-b from-cream-50 via-cream-100 to-cream-100 pt-16 pb-20">
        <ClassicAmbientBackground variant="hero" />
        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <div className="inline-flex items-center gap-2 rounded-full bg-oak-100 border border-oak-300/70 text-oak-800 px-4 py-1.5 text-xs font-semibold mb-6">
            <Compass className="h-3.5 w-3.5 text-oak-600" />
            Built for College Students & Freshers · AI + NLP Career Platform
          </div>
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-obsidian-900 max-w-4xl mx-auto leading-tight">
            Your Career Journey, <span className="text-oak-600">Powered by AI</span>
          </h1>
          <p className="mt-6 text-lg text-obsidian-700/85 max-w-2xl mx-auto">
            Discover suitable internships and fresher roles, understand your eligibility, generate
            job-specific LaTeX resumes from verified facts, close missing skill gaps, and track every
            application in one unified workspace.
          </p>
          <div className="mt-9 flex flex-wrap justify-center gap-4">
            <Link
              to={token ? '/dashboard' : '/auth?mode=register'}
              className="inline-flex items-center gap-2 rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-cream-50 font-semibold px-6 py-3.5 border border-oak-400/35 shadow-lg transition-all"
            >
              Get Started Free
              <ArrowRight className="h-4 w-4 text-oak-400" />
            </Link>
            <Link
              to="/auth"
              className="inline-flex items-center gap-2 rounded-xl bg-cream-50 border border-oak-300 hover:border-oak-500 text-obsidian-900 font-semibold px-6 py-3.5 transition-all"
            >
              {token ? 'Switch Account / Sign In' : 'Sign In'}
            </Link>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-16 bg-cream-50 border-y border-cream-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-obsidian-900">How It Works</h2>
            <p className="mt-2 text-obsidian-700/80">From resume upload to verified job application in 4 guided steps.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
            {[
              { step: 'Step 1', title: 'Upload & Verify Profile', body: 'Upload PDF/DOCX resume; AI extracts skills, summary, CGPA & projects for your verification.' },
              { step: 'Step 2', title: 'Discover & Match Jobs', body: 'AI computes compatibility M = 0.40K + 0.30S + 0.20P + 0.10E across live listings.' },
              { step: 'Step 3', title: 'Tailor & Analyze ATS', body: 'Generate a factual, job-ready LaTeX resume, run ATS checks, and export PDF, .TEX, or DOCX.' },
              { step: 'Step 4', title: 'Bridge Gaps & Apply', body: 'Close missing skills with free resources, apply on the official portal, and track progress.' },
            ].map((item) => (
              <div key={item.step} className="bg-cream-100/70 rounded-2xl p-6 border border-cream-200 shadow-sm">
                <div className="text-xs font-bold uppercase tracking-wider text-oak-600 mb-2">{item.step}</div>
                <h3 className="font-bold text-obsidian-900 text-lg mb-2">{item.title}</h3>
                <p className="text-sm text-obsidian-700/85 leading-relaxed">{item.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features / 7 Modules */}
      <section id="features" className="py-20 bg-cream-100">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-obsidian-900">7 Integrated Platform Modules</h2>
            <p className="mt-2 text-obsidian-700/80">Everything a final-year student needs from discovery to offer tracking.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {MODULES.map(({ num, title, desc, icon: Icon }) => (
              <div key={num} className="rounded-2xl bg-cream-50 border border-cream-200 p-6 hover:border-oak-400 hover:shadow-md transition-all">
                <div className="flex items-center justify-between mb-4">
                  <div className="h-10 w-10 rounded-xl bg-obsidian-900 text-oak-300 flex items-center justify-center">
                    <Icon className="h-5 w-5" />
                  </div>
                  <span className="text-xs font-bold text-oak-600">{num}</span>
                </div>
                <h3 className="font-bold text-lg text-obsidian-900 mb-2">{title}</h3>
                <p className="text-sm text-obsidian-700/85 leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer id="contact" className="mt-auto bg-obsidian-900 text-cream-200 py-10 border-t border-obsidian-700">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2 font-semibold text-cream-50">
            <Compass className="h-5 w-5 text-oak-400" />
            <span>AI CareerPilot</span>
          </div>
          <p className="text-xs text-oak-300/80">
            Final-Year B.Tech CSE Project · AI + NLP + Full-Stack Development · Contact: support@careerpilot.ai
          </p>
        </div>
      </footer>
    </div>
  );
};
