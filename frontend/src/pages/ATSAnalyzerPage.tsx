import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, FileCheck2, Info, ScanSearch } from 'lucide-react';
import { apiRequest } from '../api/client';
import { ATSAnalysis, Job, ResumeRecord } from '../types';

export const ATSAnalyzerPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialResumeId = searchParams.get('resumeId');

  const [resumes, setResumes] = useState<ResumeRecord[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [resumeId, setResumeId] = useState<string>(initialResumeId || '');
  const [jobId, setJobId] = useState<string>('');
  const [report, setReport] = useState<ATSAnalysis | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([apiRequest<ResumeRecord[]>('/resumes'), apiRequest<Job[]>('/jobs?matched_only=false')])
      .then(([rData, jData]) => {
        setResumes(rData);
        setJobs(jData);
        if (!resumeId && rData.length > 0) setResumeId(String(rData[0].id));
        if (jData.length > 0) setJobId(String(jData[0].id));
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load resumes or jobs'));
  }, []);

  const runAnalysis = async () => {
    if (!resumeId) return;
    setRunning(true);
    setError('');
    try {
      const data = await apiRequest<ATSAnalysis>(`/resumes/${resumeId}/analyze`, {
        method: 'POST',
        body: JSON.stringify({ job_id: jobId ? Number(jobId) : null }),
      });
      setReport(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'ATS analysis failed');
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-obsidian-900">ATS Compatibility Analyzer</h1>
        <p className="text-sm text-obsidian-600">
          Rule-based & NLP checks for keyword coverage, section structure, contact details, formatting, and readability.
        </p>
      </div>

      {/* Controls */}
      <div className="bg-cream-50 rounded-2xl border border-cream-200 p-4 flex flex-col lg:flex-row gap-3">
        <select
          value={resumeId}
          onChange={(e) => setResumeId(e.target.value)}
          className="flex-1 min-w-0 w-full rounded-xl border border-cream-300 px-3 py-2.5 text-sm bg-white truncate"
        >
          {resumes.length === 0 && <option value="">No resumes yet — generate one in Resume Studio</option>}
          {resumes.map((r) => (
            <option key={r.id} value={r.id}>
              {r.title}
            </option>
          ))}
        </select>

        <select
          value={jobId}
          onChange={(e) => setJobId(e.target.value)}
          className="flex-1 min-w-0 w-full rounded-xl border border-cream-300 px-3 py-2.5 text-sm bg-white truncate"
        >
          <option value="">General Check (No Specific Job)</option>
          {jobs.map((j) => (
            <option key={j.id} value={j.id}>
              Target: {j.title} — {j.company}
            </option>
          ))}
        </select>

        <button
          type="button"
          onClick={runAnalysis}
          disabled={!resumeId || running}
          className="shrink-0 whitespace-nowrap inline-flex items-center justify-center gap-2 rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 text-sm font-semibold px-5 py-2.5 border border-oak-400/25 disabled:opacity-50"
        >
          <ScanSearch className="h-4 w-4 shrink-0 text-oak-400" />
          {running ? 'Analyzing...' : 'Run ATS Analysis'}
        </button>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 text-rose-700 px-4 py-2.5 text-sm">
          {error}
        </div>
      )}

      {report && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="bg-obsidian-900 text-cream-50 rounded-2xl border border-oak-400/25 p-6 flex flex-col items-center justify-center text-center">
            <FileCheck2 className="h-8 w-8 text-oak-400 mb-2" />
            <div className="text-xs font-semibold uppercase tracking-wider text-oak-300">
              Overall Estimated Compatibility
            </div>
            <div className="text-5xl font-extrabold text-cream-50 mt-2 tabular-nums">
              {report.overall_score}
              <span className="text-xl text-oak-300 font-semibold">/100</span>
            </div>
            <div className="mt-4 w-full rounded-xl bg-obsidian-800 border border-oak-400/20 p-3 text-xs text-cream-200/85 flex items-start gap-2 text-left">
              <Info className="h-4 w-4 text-oak-400 shrink-0 mt-0.5" />
              <span>{report.disclaimer}</span>
            </div>
          </div>

          <div className="lg:col-span-2 bg-cream-50 rounded-2xl border border-cream-200 p-6 space-y-5">
            <h2 className="font-bold text-obsidian-900 text-lg">Diagnostic Breakdown</h2>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              {[
                { label: 'Keyword coverage', value: `${report.keyword_coverage}%` },
                { label: 'Section structure', value: report.section_structure },
                { label: 'Contact information', value: report.contact_info_status },
                { label: 'Formatting', value: report.formatting_status },
                { label: 'Text readability', value: report.readability_status },
              ].map((row) => (
                <div key={row.label} className="rounded-xl bg-white border border-cream-200 p-3.5">
                  <div className="text-xs text-obsidian-600">{row.label}</div>
                  <div className="text-base font-bold text-obsidian-900 mt-1">{row.value}</div>
                </div>
              ))}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <div className="text-xs font-semibold uppercase text-obsidian-700 mb-2">Matched Keywords</div>
                <div className="flex flex-wrap gap-1.5">
                  {report.matched_keywords.map((k) => (
                    <span key={k} className="text-xs bg-obsidian-900 text-oak-200 px-2.5 py-1 rounded-full">
                      ✓ {k}
                    </span>
                  ))}
                </div>
              </div>
              <div>
                <div className="text-xs font-semibold uppercase text-oak-700 mb-2">Missing Keywords</div>
                <div className="flex flex-wrap gap-1.5">
                  {report.missing_keywords.length === 0 ? (
                    <span className="text-xs text-oak-700 font-medium">All target keywords covered!</span>
                  ) : (
                    report.missing_keywords.map((k) => (
                      <span key={k} className="text-xs bg-oak-100 text-oak-900 border border-oak-300 px-2.5 py-1 rounded-full">
                        {k}
                      </span>
                    ))
                  )}
                </div>
              </div>
            </div>

            <div>
              <h3 className="text-sm font-bold text-obsidian-900 mb-2">Recommendations</h3>
              <ul className="space-y-2">
                {report.recommendations.map((rec, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-obsidian-800">
                    {rec.toLowerCase().includes('missing') || rec.toLowerCase().includes('add') ? (
                      <AlertTriangle className="h-4 w-4 text-oak-600 shrink-0 mt-0.5" />
                    ) : (
                      <CheckCircle2 className="h-4 w-4 text-obsidian-800 shrink-0 mt-0.5" />
                    )}
                    <span>{rec}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
