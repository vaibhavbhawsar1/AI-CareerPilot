import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Check, Code2, Copy, Download, Eye, FileCheck2, FileText, Save, ShieldCheck } from 'lucide-react';
import { apiRequest, downloadResumeFile } from '../api/client';
import { Job, ResumeRecord } from '../types';

export const ResumeStudioPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialResumeId = searchParams.get('resumeId');

  const [jobs, setJobs] = useState<Job[]>([]);
  const [resumes, setResumes] = useState<ResumeRecord[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<string>('');
  const [activeResume, setActiveResume] = useState<ResumeRecord | null>(null);
  const [template, setTemplate] = useState('latex-classic');
  const [previewMode, setPreviewMode] = useState<'preview' | 'latex'>('preview');
  const [latexSource, setLatexSource] = useState('');
  const [copiedLatex, setCopiedLatex] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const loadLatex = async (resumeId: number) => {
    try {
      const res = await apiRequest<{ latex: string }>(`/resumes/${resumeId}/latex`);
      setLatexSource(res.latex);
    } catch {
      setLatexSource('');
    }
  };

  const loadAll = async () => {
    setError('');
    try {
      const [jobsData, resumesData] = await Promise.all([
        apiRequest<Job[]>('/jobs'),
        apiRequest<ResumeRecord[]>('/resumes'),
      ]);
      setJobs(jobsData);
      setResumes(resumesData);
      if (jobsData.length && !selectedJobId) {
        setSelectedJobId(String(jobsData[0].id));
      }
      if (initialResumeId) {
        const found = resumesData.find((r) => String(r.id) === initialResumeId);
        if (found) {
          setActiveResume(found);
          setTemplate(found.template);
          loadLatex(found.id);
          return;
        }
      }
      if (!activeResume && resumesData.length > 0) {
        setActiveResume(resumesData[0]);
        setTemplate(resumesData[0].template);
        loadLatex(resumesData[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load resumes and jobs');
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleGenerate = async () => {
    setGenerating(true);
    setMessage('');
    setError('');
    try {
      const created = await apiRequest<ResumeRecord>('/resumes/generate', {
        method: 'POST',
        body: JSON.stringify({
          job_id: selectedJobId ? Number(selectedJobId) : null,
          template,
        }),
      });
      setResumes((prev) => [created, ...prev]);
      setActiveResume(created);
      loadLatex(created.id);
      setMessage('Job-ready LaTeX resume generated strictly from your verified profile facts!');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate resume');
    } finally {
      setGenerating(false);
    }
  };

  const handleSaveEdits = async () => {
    if (!activeResume) return;
    setSaving(true);
    setMessage('');
    setError('');
    try {
      const updated = await apiRequest<ResumeRecord>(`/resumes/${activeResume.id}`, {
        method: 'PUT',
        body: JSON.stringify({
          title: activeResume.title,
          template,
          content_json: activeResume.content_json,
        }),
      });
      setActiveResume(updated);
      setResumes((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
      loadLatex(updated.id);
      setMessage('Resume edits and LaTeX source updated.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save resume edits');
    } finally {
      setSaving(false);
    }
  };

  const handleExport = async (format: 'pdf' | 'docx' | 'tex') => {
    if (!activeResume) return;
    setError('');
    try {
      await downloadResumeFile(activeResume.id, format, activeResume.title.replace(/[^a-zA-Z0-9_-]/g, '_'));
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to export ${format.toUpperCase()}`);
    }
  };

  const handleCopyLatex = async () => {
    if (!latexSource) return;
    await navigator.clipboard.writeText(latexSource);
    setCopiedLatex(true);
    setTimeout(() => setCopiedLatex(false), 2000);
  };

  const isLatexLayout = template === 'latex-classic' || template === 'ats-classic';

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Resume Studio</h1>
          <p className="text-sm text-slate-600">
            Generate job-ready LaTeX resumes grounded strictly in verified profile facts. Export PDF, Overleaf .TEX, or DOCX.
          </p>
        </div>
        <div className="inline-flex items-center gap-2 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 px-3.5 py-2 text-xs font-semibold">
          <ShieldCheck className="h-4 w-4 text-emerald-600" />
          Zero-Hallucination Guard: Never invents skills or experience
        </div>
      </div>

      {/* Generator Bar */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-col lg:flex-row items-stretch lg:items-center gap-3">
        <select
          value={selectedJobId}
          onChange={(e) => setSelectedJobId(e.target.value)}
          className="flex-1 min-w-0 w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm bg-white truncate"
        >
          <option value="">General Tailored Resume</option>
          {jobs.map((j) => (
            <option key={j.id} value={j.id}>
              {j.title} — {j.company} ({j.match?.overall_score ?? 0}% match)
            </option>
          ))}
        </select>
        <select
          value={template}
          onChange={(e) => setTemplate(e.target.value)}
          className="shrink-0 rounded-xl border border-slate-300 px-3 py-2.5 text-sm bg-white"
        >
          <option value="latex-classic">Template: LaTeX Job-Ready (Jake's Style)</option>
          <option value="modern-clean">Template: Modern Clean</option>
          <option value="ats-classic">Template: ATS Classic</option>
          <option value="tech-compact">Template: Technical Compact</option>
        </select>
        <button
          type="button"
          onClick={handleGenerate}
          disabled={generating}
          className="shrink-0 whitespace-nowrap inline-flex items-center justify-center gap-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold px-5 py-2.5 disabled:opacity-60"
        >
          <FileText className="h-4 w-4 shrink-0" />
          {generating ? 'Generating...' : 'Generate Tailored Resume'}
        </button>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 text-rose-700 px-4 py-2.5 text-sm">
          {error}
        </div>
      )}
      {message && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 px-4 py-2.5 text-sm">
          {message}
        </div>
      )}

      {/* Saved Versions + Editor + Live Preview / LaTeX Source */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Saved versions */}
        <div className="lg:col-span-3 bg-white rounded-2xl border border-slate-200 p-4 space-y-2 h-fit">
          <div className="text-xs font-bold uppercase text-slate-400 px-1 mb-2">Saved Versions ({resumes.length})</div>
          {resumes.length === 0 ? (
            <p className="text-xs text-slate-500 px-1">Generate your first tailored resume above.</p>
          ) : (
            resumes.map((r) => (
              <button
                key={r.id}
                type="button"
                onClick={() => {
                  setActiveResume(r);
                  setTemplate(r.template);
                  loadLatex(r.id);
                }}
                className={`w-full text-left rounded-xl p-3 border text-xs transition-all ${
                  activeResume?.id === r.id
                    ? 'bg-brand-50 border-brand-300 text-brand-900'
                    : 'bg-white border-slate-200 hover:bg-slate-50 text-slate-700'
                }`}
              >
                <div className="font-bold truncate">{r.title}</div>
                <div className="text-[11px] text-slate-500 mt-0.5">v{r.version} · {r.template}</div>
              </button>
            ))
          )}
        </div>

        {/* Editor & Live Preview */}
        {activeResume ? (
          <>
            <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200 p-5 space-y-4 h-fit">
              <div className="flex items-center justify-between">
                <h2 className="font-bold text-slate-900 flex items-center gap-2">
                  <FileText className="h-4 w-4 text-brand-600" /> Edit Content
                </h2>
                <button
                  type="button"
                  onClick={handleSaveEdits}
                  disabled={saving}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 text-white px-3 py-1.5 text-xs font-semibold"
                >
                  <Save className="h-3.5 w-3.5" /> {saving ? 'Saving...' : 'Save'}
                </button>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Resume Title</label>
                <input
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  value={activeResume.title}
                  onChange={(e) => setActiveResume({ ...activeResume, title: e.target.value })}
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Tailored Summary</label>
                <textarea
                  rows={4}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  value={activeResume.content_json.summary}
                  onChange={(e) =>
                    setActiveResume({
                      ...activeResume,
                      content_json: { ...activeResume.content_json, summary: e.target.value },
                    })
                  }
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Skills (comma separated)</label>
                <input
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  value={(activeResume.content_json.skills || []).join(', ')}
                  onChange={(e) =>
                    setActiveResume({
                      ...activeResume,
                      content_json: {
                        ...activeResume.content_json,
                        skills: e.target.value.split(',').map((s) => s.trim()).filter(Boolean),
                      },
                    })
                  }
                />
              </div>

              <div className="pt-2 grid grid-cols-3 gap-2">
                <button
                  type="button"
                  onClick={() => handleExport('pdf')}
                  className="inline-flex items-center justify-center gap-1 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold py-2.5"
                >
                  <Download className="h-3.5 w-3.5" /> PDF
                </button>
                <button
                  type="button"
                  onClick={() => handleExport('tex')}
                  className="inline-flex items-center justify-center gap-1 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold py-2.5"
                >
                  <Code2 className="h-3.5 w-3.5" /> .TEX
                </button>
                <button
                  type="button"
                  onClick={() => handleExport('docx')}
                  className="inline-flex items-center justify-center gap-1 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 text-xs font-semibold py-2.5"
                >
                  <Download className="h-3.5 w-3.5" /> DOCX
                </button>
              </div>
              <Link
                to={`/ats-analyzer?resumeId=${activeResume.id}`}
                className="w-full inline-flex items-center justify-center gap-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold py-2"
              >
                <FileCheck2 className="h-3.5 w-3.5" /> Send to ATS Analyzer
              </Link>
            </div>

            {/* Live Preview / LaTeX Source Toggle */}
            <div className="lg:col-span-5 space-y-3">
              <div className="flex items-center justify-between bg-white rounded-xl border border-slate-200 p-1.5">
                <div className="flex gap-1">
                  <button
                    type="button"
                    onClick={() => setPreviewMode('preview')}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold ${
                      previewMode === 'preview' ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'
                    }`}
                  >
                    <Eye className="h-3.5 w-3.5" /> Job-Ready Preview
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setPreviewMode('latex');
                      if (!latexSource) loadLatex(activeResume.id);
                    }}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold ${
                      previewMode === 'latex' ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'
                    }`}
                  >
                    <Code2 className="h-3.5 w-3.5" /> LaTeX (.tex) Source
                  </button>
                </div>
                {previewMode === 'latex' && (
                  <button
                    type="button"
                    onClick={handleCopyLatex}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-brand-50 text-brand-700 hover:bg-brand-100"
                  >
                    {copiedLatex ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                    {copiedLatex ? 'Copied!' : 'Copy LaTeX'}
                  </button>
                )}
              </div>

              {previewMode === 'latex' ? (
                <pre className="bg-slate-900 text-slate-100 rounded-2xl p-5 text-[11px] leading-relaxed overflow-auto max-h-[680px] font-mono border border-slate-800">
                  {latexSource || 'Loading LaTeX source...'}
                </pre>
              ) : (
                <div
                  className={`bg-white rounded-2xl border border-slate-200 p-7 shadow-sm space-y-3.5 ${
                    isLatexLayout ? 'font-serif text-slate-900' : 'text-slate-800'
                  }`}
                >
                  {/* Header */}
                  <div className={isLatexLayout ? 'text-center pb-2' : 'border-b pb-3'}>
                    <h3
                      className={`text-2xl font-bold tracking-tight ${
                        isLatexLayout ? 'uppercase text-slate-950' : 'text-brand-700'
                      }`}
                    >
                      {activeResume.content_json.contact.full_name}
                    </h3>
                    <p className="text-[11px] text-slate-600 mt-1">
                      {[
                        activeResume.content_json.contact.location,
                        activeResume.content_json.contact.phone,
                        activeResume.content_json.contact.email,
                        activeResume.content_json.contact.github ? 'GitHub' : '',
                        activeResume.content_json.contact.linkedin ? 'LinkedIn' : '',
                        activeResume.content_json.contact.portfolio ? 'Portfolio' : '',
                      ]
                        .filter(Boolean)
                        .join('  |  ')}
                    </p>
                  </div>

                  {/* Summary */}
                  <div>
                    <h4
                      className={`text-[11px] font-bold uppercase tracking-wider pb-0.5 mb-1.5 ${
                        isLatexLayout
                          ? 'text-slate-950 border-b border-slate-800'
                          : 'text-brand-700 border-b border-brand-200'
                      }`}
                    >
                      Professional Summary
                    </h4>
                    <p className="text-[11.5px] text-slate-800 leading-relaxed">
                      {activeResume.content_json.summary}
                    </p>
                  </div>

                  {/* Education */}
                  {(activeResume.content_json.education || []).length > 0 && (
                    <div>
                      <h4
                        className={`text-[11px] font-bold uppercase tracking-wider pb-0.5 mb-1.5 ${
                          isLatexLayout
                            ? 'text-slate-950 border-b border-slate-800'
                            : 'text-brand-700 border-b border-brand-200'
                        }`}
                      >
                        Education
                      </h4>
                      {(activeResume.content_json.education || []).map((edu, i) => (
                        <div key={i} className="text-[11.5px] mb-1">
                          <div className="flex justify-between gap-2 font-bold text-slate-900">
                            <span>{edu.institution}</span>
                            <span className="font-normal text-slate-600 shrink-0">
                              {[edu.start_year, edu.end_year].filter(Boolean).join(' – ')}
                            </span>
                          </div>
                          <div className="flex justify-between gap-2 italic text-slate-700">
                            <span>
                              {edu.degree} {edu.field_of_study}
                            </span>
                            {edu.cgpa !== null && <span>CGPA: {edu.cgpa}</span>}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Technical Skills */}
                  <div>
                    <h4
                      className={`text-[11px] font-bold uppercase tracking-wider pb-0.5 mb-1.5 ${
                        isLatexLayout
                          ? 'text-slate-950 border-b border-slate-800'
                          : 'text-brand-700 border-b border-brand-200'
                      }`}
                    >
                      Technical Skills
                    </h4>
                    {activeResume.content_json.skill_groups ? (
                      <div className="space-y-0.5 text-[11.5px]">
                        {Object.entries(activeResume.content_json.skill_groups).map(([cat, list]) => (
                          <div key={cat}>
                            <strong className="text-slate-900">{cat}:</strong>{' '}
                            <span className="text-slate-700">{list.join(', ')}</span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-[11.5px] text-slate-700">
                        {(activeResume.content_json.skills || []).join(', ')}
                      </p>
                    )}
                  </div>

                  {/* Experience */}
                  {(activeResume.content_json.experiences || []).length > 0 && (
                    <div>
                      <h4
                        className={`text-[11px] font-bold uppercase tracking-wider pb-0.5 mb-1.5 ${
                          isLatexLayout
                            ? 'text-slate-950 border-b border-slate-800'
                            : 'text-brand-700 border-b border-brand-200'
                        }`}
                      >
                        Experience
                      </h4>
                      {(activeResume.content_json.experiences || []).map((exp, i) => {
                        const bullets = Array.from(
                          new Set([exp.description, ...(exp.highlights || [])].filter(Boolean)),
                        );
                        return (
                          <div key={i} className="mb-2 text-[11.5px]">
                            <div className="flex justify-between font-bold text-slate-900">
                              <span>
                                {exp.role} — {exp.company}
                              </span>
                              <span className="font-normal text-slate-600">
                                {[exp.start_date, exp.end_date].filter(Boolean).join(' – ')}
                              </span>
                            </div>
                            <ul className="list-disc pl-4 mt-0.5 space-y-0.5 text-slate-700">
                              {bullets.map((b, bi) => (
                                <li key={bi}>{b}</li>
                              ))}
                            </ul>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {/* Projects */}
                  {(activeResume.content_json.projects || []).length > 0 && (
                    <div>
                      <h4
                        className={`text-[11px] font-bold uppercase tracking-wider pb-0.5 mb-1.5 ${
                          isLatexLayout
                            ? 'text-slate-950 border-b border-slate-800'
                            : 'text-brand-700 border-b border-brand-200'
                        }`}
                      >
                        Projects
                      </h4>
                      {(activeResume.content_json.projects || []).map((proj, i) => {
                        const bullets = Array.from(
                          new Set([proj.description, ...(proj.highlights || [])].filter(Boolean)),
                        );
                        return (
                          <div key={i} className="mb-2 text-[11.5px]">
                            <div className="font-bold text-slate-900">
                              {proj.title}{' '}
                              {(proj.tech_stack || []).length > 0 && (
                                <span className="font-normal italic text-slate-600">
                                  | {(proj.tech_stack || []).join(', ')}
                                </span>
                              )}
                            </div>
                            <ul className="list-disc pl-4 mt-0.5 space-y-0.5 text-slate-700">
                              {bullets.map((b, bi) => (
                                <li key={bi}>{b}</li>
                              ))}
                            </ul>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {/* Certifications & Achievements */}
                  {((activeResume.content_json.certifications || []).length > 0 ||
                    (activeResume.content_json.achievements || []).length > 0) && (
                    <div>
                      <h4
                        className={`text-[11px] font-bold uppercase tracking-wider pb-0.5 mb-1.5 ${
                          isLatexLayout
                            ? 'text-slate-950 border-b border-slate-800'
                            : 'text-brand-700 border-b border-brand-200'
                        }`}
                      >
                        Certifications & Achievements
                      </h4>
                      <ul className="list-disc pl-4 text-[11.5px] space-y-0.5 text-slate-700">
                        {[
                          ...(activeResume.content_json.certifications || []),
                          ...(activeResume.content_json.achievements || []),
                        ].map((item, idx) => (
                          <li key={idx}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          </>
        ) : (
          <div className="lg:col-span-9 bg-white rounded-2xl border border-slate-200 p-12 text-center text-slate-500">
            Select a job above and click <strong>Generate Tailored Resume</strong> to build your job-ready LaTeX resume.
          </div>
        )}
      </div>
    </div>
  );
};
