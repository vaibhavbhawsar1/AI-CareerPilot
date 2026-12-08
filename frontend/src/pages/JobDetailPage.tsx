import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  Bookmark,
  CheckCircle2,
  ExternalLink,
  FileText,
  GraduationCap,
  Info,
} from 'lucide-react';
import { apiRequest } from '../api/client';
import { Job } from '../types';

export const JobDetailPage: React.FC = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [job, setJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const loadJob = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiRequest<Job>(`/jobs/${id}`);
      setJob(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load job details');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadJob();
  }, [id]);

  const handleGenerateResume = async () => {
    if (!job) return;
    setBusy(true);
    setError('');
    try {
      const created = await apiRequest<{ id: number }>('/resumes/generate', {
        method: 'POST',
        body: JSON.stringify({ job_id: job.id, template: 'latex-classic' }),
      });
      navigate(`/resume-studio?resumeId=${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate resume');
    } finally {
      setBusy(false);
    }
  };

  const handleSaveJob = async () => {
    if (!job) return;
    setError('');
    try {
      if (job.is_saved && job.application_status === 'Saved') {
        await apiRequest(`/applications/by-job/${job.id}`, { method: 'DELETE' });
        setJob({ ...job, is_saved: false, application_status: null, application_id: null });
        return;
      }
      if (job.is_saved && job.application_status !== 'Saved') {
        setError(
          `This job is currently tracked as ${job.application_status}. Update or remove it from My Applications.`,
        );
        return;
      }
      const created = await apiRequest<{ id: number; status: string }>('/applications', {
        method: 'POST',
        body: JSON.stringify({ job_id: job.id, status: 'Saved', original_url: job.original_url }),
      });
      setJob({ ...job, is_saved: true, application_status: created.status, application_id: created.id });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update saved job');
    }
  };

  if (loading) {
    return <div className="p-8 text-obsidian-600">Loading job match report...</div>;
  }
  if (!job) {
    return <div className="p-8 text-rose-600">{error || 'Job not found.'}</div>;
  }

  const m = job.match;

  return (
    <div className="space-y-6">
      <Link to="/jobs" className="inline-flex items-center gap-1.5 text-sm font-semibold text-obsidian-700 hover:text-oak-700">
        <ArrowLeft className="h-4 w-4" /> Back to Job Explorer
      </Link>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 text-rose-700 px-4 py-2.5 text-sm">
          {error}
        </div>
      )}

      {/* Header card */}
      <div className="bg-cream-50 rounded-2xl border border-cream-200 p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-6 shadow-sm">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold bg-oak-100 text-oak-800 px-2.5 py-0.5 rounded-md">
              {job.job_type}
            </span>
            <span className="text-xs text-obsidian-600">{job.source}</span>
          </div>
          <h1 className="mt-2 text-2xl font-extrabold text-obsidian-900">{job.title}</h1>
          <p className="text-sm text-obsidian-600 mt-0.5">
            {job.company} · {job.location} ({job.work_mode}) · {job.experience_level} · {job.salary_or_stipend}
          </p>

          <div className="mt-5 flex flex-wrap gap-3">
            <button
              onClick={handleGenerateResume}
              disabled={busy}
              className="inline-flex items-center gap-2 rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 text-sm font-semibold px-4 py-2.5 border border-oak-400/25 shadow-sm"
            >
              <FileText className="h-4 w-4 text-oak-400" />
              {busy ? 'Generating...' : 'Generate Resume'}
            </button>
            <Link
              to={`/skill-gaps?jobId=${job.id}`}
              className="inline-flex items-center gap-2 rounded-xl bg-oak-500 hover:bg-oak-600 text-obsidian-950 text-sm font-semibold px-4 py-2.5"
            >
              <GraduationCap className="h-4 w-4" />
              View Skill Gaps
            </Link>
            <button
              type="button"
              onClick={handleSaveJob}
              title={job.is_saved && job.application_status === 'Saved' ? 'Click to unsave job' : undefined}
              className={`inline-flex items-center gap-2 rounded-xl border text-sm font-semibold px-4 py-2.5 transition-colors ${
                job.is_saved && job.application_status === 'Saved'
                  ? 'bg-oak-100 border-oak-300 text-oak-900 hover:bg-rose-50 hover:border-rose-200 hover:text-rose-700'
                  : 'border-cream-300 bg-white hover:bg-oak-50 text-obsidian-800'
              }`}
            >
              <Bookmark className={`h-4 w-4 text-oak-600 ${job.is_saved ? 'fill-current' : ''}`} />
              {job.is_saved
                ? job.application_status === 'Saved'
                  ? 'Saved (Unsave)'
                  : `Tracked (${job.application_status})`
                : 'Save Job'}
            </button>
            <a
              href={job.original_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 rounded-xl border border-cream-300 bg-white hover:bg-oak-50 text-obsidian-800 text-sm font-semibold px-4 py-2.5"
            >
              View Original Job <ExternalLink className="h-4 w-4" />
            </a>
          </div>
        </div>

        {/* Compatibility Score Badge */}
        {m && (
          <div className="rounded-xl bg-obsidian-900 text-cream-50 p-6 min-w-[220px] text-center border border-oak-400/30 shadow-md">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-oak-300">Compatibility Estimate</div>
            <div className="text-4xl font-extrabold mt-1 tabular-nums text-oak-200">{m.overall_score}%</div>
            <div className="text-[11px] text-cream-200/75 mt-2">{m.disclaimer}</div>
          </div>
        )}
      </div>

      {m && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-6">
            <div className="bg-cream-50 rounded-2xl border border-cream-200 p-6 space-y-4">
              <h2 className="font-bold text-obsidian-900 text-lg">Skill Match Breakdown</h2>
              <div>
                <div className="text-xs font-semibold uppercase text-obsidian-700 mb-2">Matching Skills</div>
                <div className="flex flex-wrap gap-2">
                  {m.matching_skills.length === 0 ? (
                    <span className="text-sm text-obsidian-600">No direct required skills matched yet.</span>
                  ) : (
                    m.matching_skills.map((s) => (
                      <span key={s} className="inline-flex items-center gap-1.5 rounded-full bg-obsidian-900 text-oak-200 px-3 py-1 text-xs font-semibold">
                        <CheckCircle2 className="h-3.5 w-3.5 text-oak-400" /> {s}
                      </span>
                    ))
                  )}
                </div>
              </div>

              <div>
                <div className="text-xs font-semibold uppercase text-oak-700 mb-2">Missing Skills</div>
                <div className="flex flex-wrap gap-2">
                  {m.missing_skills.length === 0 ? (
                    <span className="text-sm text-oak-700 font-medium">Zero required skill gaps!</span>
                  ) : (
                    m.missing_skills.map((s) => (
                      <span key={s} className="inline-flex items-center gap-1.5 rounded-full bg-oak-100 border border-oak-300 text-oak-900 px-3 py-1 text-xs font-semibold">
                        <AlertCircle className="h-3.5 w-3.5 text-oak-600" /> {s}
                      </span>
                    ))
                  )}
                </div>
              </div>
            </div>

            <div className="bg-cream-50 rounded-2xl border border-cream-200 p-6">
              <h2 className="font-bold text-obsidian-900 text-lg mb-3">Why This Job Matches</h2>
              <ul className="space-y-2">
                {m.why_matches.map((reason, idx) => (
                  <li key={idx} className="flex items-start gap-2.5 text-sm text-obsidian-800">
                    <CheckCircle2 className="h-4 w-4 text-oak-600 mt-0.5 shrink-0" />
                    <span>{reason}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="bg-cream-50 rounded-2xl border border-cream-200 p-6">
              <h2 className="font-bold text-obsidian-900 text-lg mb-2">Job Description</h2>
              <p className="text-sm text-obsidian-800 leading-relaxed whitespace-pre-line">{job.description}</p>
            </div>
          </div>

          <div className="bg-cream-50 rounded-2xl border border-cream-200 p-6 h-fit space-y-4">
            <h2 className="font-bold text-obsidian-900">Scoring Components</h2>
            <p className="text-xs text-obsidian-600">Formula: M = 0.40K + 0.30S + 0.20P + 0.10E</p>

            {[
              { label: 'Skill Coverage (K · 40%)', val: m.skill_coverage_k },
              { label: 'Semantic Similarity (S · 30%)', val: m.semantic_similarity_s },
              { label: 'Project & Exp Relevance (P · 20%)', val: m.project_relevance_p },
              { label: 'Eligibility Compatibility (E · 10%)', val: m.eligibility_e },
            ].map((bar) => (
              <div key={bar.label}>
                <div className="flex justify-between text-xs font-semibold text-obsidian-800 mb-1">
                  <span>{bar.label}</span>
                  <span className="tabular-nums">{bar.val}%</span>
                </div>
                <div className="h-1.5 rounded-sm bg-cream-200 overflow-hidden">
                  <div className="h-full bg-obsidian-900 rounded-sm" style={{ width: `${bar.val}%` }} />
                </div>
              </div>
            ))}

            <div className="rounded-xl bg-oak-100/70 border border-oak-200 p-3 text-xs text-obsidian-700 flex items-start gap-2">
              <Info className="h-4 w-4 text-oak-700 shrink-0 mt-0.5" />
              <span>
                You submit applications yourself on the employer's original portal. AI CareerPilot never applies without your action.
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
