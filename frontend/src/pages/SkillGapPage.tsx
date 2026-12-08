import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertCircle, CheckCircle2, ExternalLink, GraduationCap } from 'lucide-react';
import { apiRequest } from '../api/client';
import { Job, SkillGapReport } from '../types';

export const SkillGapPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialJobId = searchParams.get('jobId');

  const [jobs, setJobs] = useState<Job[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<string>(initialJobId || '');
  const [report, setReport] = useState<SkillGapReport | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest<Job[]>('/jobs')
      .then((list) => {
        setJobs(list);
        if (!selectedJobId && list.length > 0) {
          setSelectedJobId(String(list[0].id));
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load jobs'));
  }, []);

  useEffect(() => {
    if (!selectedJobId) return;
    setError('');
    apiRequest<SkillGapReport>(`/jobs/${selectedJobId}/skill-gaps`)
      .then(setReport)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load skill gaps'));
  }, [selectedJobId]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Skill Gap Coach</h1>
          <p className="text-sm text-slate-600">
            Compares required job skills against your verified profile (G = R − C) and links free learning resources.
          </p>
        </div>

        <select
          value={selectedJobId}
          onChange={(e) => setSelectedJobId(e.target.value)}
          className="rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white w-full sm:w-96 min-w-0 truncate"
        >
          {jobs.map((j) => (
            <option key={j.id} value={j.id}>
              {j.title} — {j.company}
            </option>
          ))}
        </select>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 text-rose-700 px-4 py-2.5 text-sm">
          {error}
        </div>
      )}

      {report && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-5">
              <div className="text-xs font-semibold uppercase text-slate-500">Target Role</div>
              <div className="text-lg font-bold text-slate-900 mt-1">{report.job_title}</div>
              <div className="text-xs text-slate-500">{report.company}</div>
            </div>
            <div className="bg-emerald-50 rounded-2xl border border-emerald-200 p-5">
              <div className="text-xs font-semibold uppercase text-emerald-700">Matched Skills</div>
              <div className="text-3xl font-extrabold text-emerald-800 mt-1">{report.matched_skills.length}</div>
              <div className="text-xs text-emerald-700 mt-1">{report.matched_skills.join(', ') || 'None yet'}</div>
            </div>
            <div className="bg-amber-50 rounded-2xl border border-amber-200 p-5">
              <div className="text-xs font-semibold uppercase text-amber-700">Skills to Improve</div>
              <div className="text-3xl font-extrabold text-amber-800 mt-1">{report.missing_skills.length}</div>
              <div className="text-xs text-amber-700 mt-1">{report.missing_skills.join(', ') || 'All covered!'}</div>
            </div>
          </div>

          <div className="space-y-4">
            {report.items.map((item) => (
              <div
                key={item.skill}
                className={`rounded-2xl border p-5 bg-white ${
                  item.status === 'Missing' ? 'border-amber-200' : 'border-slate-200'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <div className="flex items-center gap-2.5">
                    <GraduationCap className="h-5 w-5 text-brand-600" />
                    <h3 className="text-lg font-bold text-slate-900">{item.skill}</h3>
                  </div>
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold ${
                      item.status === 'Missing'
                        ? 'bg-amber-100 text-amber-800'
                        : 'bg-emerald-100 text-emerald-800'
                    }`}
                  >
                    {item.status === 'Missing' ? (
                      <AlertCircle className="h-3.5 w-3.5" />
                    ) : (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    )}
                    {item.status}
                  </span>
                </div>
                <p className="text-sm text-slate-600 mb-3">{item.message}</p>

                {item.resources.length > 0 && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {item.resources.map((res) => (
                      <a
                        key={res.id}
                        href={res.url}
                        target="_blank"
                        rel="noreferrer"
                        className="rounded-xl border border-slate-200 hover:border-brand-400 p-3.5 flex items-start justify-between gap-3 transition-all bg-slate-50/70"
                      >
                        <div>
                          <div className="text-sm font-semibold text-brand-700">{res.title}</div>
                          <div className="text-xs text-slate-500 mt-0.5">
                            {res.provider} · {res.resource_type} · {res.is_free ? 'Free' : 'External'}
                          </div>
                          <p className="text-xs text-slate-600 mt-1">{res.description}</p>
                        </div>
                        <ExternalLink className="h-4 w-4 text-slate-400 shrink-0 mt-1" />
                      </a>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
};
