import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Check,
  Code2,
  Copy,
  Download,
  Eye,
  FileCheck2,
  FileText,
  Github,
  Globe,
  Link2,
  Linkedin,
  Mail,
  Plus,
  RefreshCw,
  Save,
  ShieldCheck,
  Trash2,
} from 'lucide-react';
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
  const [syncingProfile, setSyncingProfile] = useState(false);
  const [copiedLatex, setCopiedLatex] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [newOtherLabel, setNewOtherLabel] = useState('');
  const [newOtherUrl, setNewOtherUrl] = useState('');

  const toHref = (raw: string) => {
    const trimmed = (raw || '').trim();
    if (!trimmed) return '#';
    return trimmed.startsWith('http://') || trimmed.startsWith('https://') || trimmed.startsWith('mailto:')
      ? trimmed
      : `https://${trimmed}`;
  };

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
        apiRequest<Job[]>('/jobs?matched_only=false'),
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
          content_json: {
            ...activeResume.content_json,
            certifications: (activeResume.content_json.certifications || []).map((s) => s.trim()).filter(Boolean),
            achievements: (activeResume.content_json.achievements || []).map((s) => s.trim()).filter(Boolean),
          },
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

  const handleSyncFromProfile = async () => {
    if (!activeResume) return;
    setSyncingProfile(true);
    setMessage('');
    setError('');
    try {
      const synced = await apiRequest<ResumeRecord>(`/resumes/${activeResume.id}/sync-profile`, {
        method: 'POST',
      });
      setActiveResume(synced);
      setResumes((prev) => prev.map((r) => (r.id === synced.id ? synced : r)));
      loadLatex(synced.id);
      setMessage('Synced resume content and header links with your verified profile!');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to sync from profile');
    } finally {
      setSyncingProfile(false);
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
          <h1 className="text-2xl font-bold text-obsidian-900">Resume Studio</h1>
          <p className="text-sm text-obsidian-600">
            Generate job-ready LaTeX resumes grounded strictly in verified profile facts. Export PDF, Overleaf .TEX, or DOCX.
          </p>
        </div>
        <div className="inline-flex items-center gap-2 rounded-xl bg-oak-100 border border-oak-300 text-oak-900 px-3.5 py-2 text-xs font-semibold">
          <ShieldCheck className="h-4 w-4 text-oak-700" />
          Zero-Hallucination Guard: Never invents skills or experience
        </div>
      </div>

      {/* Generator Bar */}
      <div className="bg-cream-50 rounded-2xl border border-cream-200 p-4 flex flex-col lg:flex-row items-stretch lg:items-center gap-3">
        <select
          value={selectedJobId}
          onChange={(e) => setSelectedJobId(e.target.value)}
          className="flex-1 min-w-0 w-full rounded-xl border border-cream-300 px-3 py-2.5 text-sm bg-white truncate"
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
          className="shrink-0 rounded-xl border border-cream-300 px-3 py-2.5 text-sm bg-white"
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
          className="shrink-0 whitespace-nowrap inline-flex items-center justify-center gap-2 rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 text-sm font-semibold px-5 py-2.5 border border-oak-400/25 disabled:opacity-60"
        >
          <FileText className="h-4 w-4 shrink-0 text-oak-400" />
          {generating ? 'Generating...' : 'Generate Tailored Resume'}
        </button>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 text-rose-700 px-4 py-2.5 text-sm">
          {error}
        </div>
      )}
      {message && (
        <div className="rounded-xl bg-obsidian-900 text-oak-200 px-4 py-2.5 text-sm border border-oak-400/25">
          {message}
        </div>
      )}

      {/* Saved Versions + Editor + Live Preview / LaTeX Source */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Saved versions */}
        <div className="xl:col-span-3 bg-cream-50 rounded-2xl border border-cream-200 p-4 space-y-2 h-fit min-w-0">
          <div className="text-xs font-bold uppercase text-oak-700 px-1 mb-2">Saved Versions ({resumes.length})</div>
          {resumes.length === 0 ? (
            <p className="text-xs text-obsidian-600 px-1">Generate your first tailored resume above.</p>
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
                    ? 'bg-obsidian-900 border-oak-400/40 text-oak-200'
                    : 'bg-white border-cream-200 hover:bg-oak-50 text-obsidian-800'
                }`}
              >
                <div className="font-bold truncate">{r.title}</div>
                <div className={`text-[11px] mt-0.5 ${activeResume?.id === r.id ? 'text-oak-300/80' : 'text-obsidian-500'}`}>
                  v{r.version} · {r.template}
                </div>
              </button>
            ))
          )}
        </div>

        {/* Editor & Live Preview */}
        {activeResume ? (
          <>
            <div className="xl:col-span-4 bg-cream-50 rounded-2xl border border-cream-200 p-5 space-y-4 h-fit min-w-0">
              <div className="flex items-center justify-between gap-2">
                <h2 className="font-bold text-obsidian-900 flex items-center gap-2">
                  <FileText className="h-4 w-4 text-oak-600" /> Edit Content
                </h2>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={handleSyncFromProfile}
                    disabled={syncingProfile}
                    title="Refresh contact details, links, skills, and projects from My Profile"
                    className="inline-flex items-center gap-1 rounded-lg bg-oak-100 hover:bg-oak-200 text-obsidian-900 border border-oak-300 px-2.5 py-1.5 text-xs font-semibold disabled:opacity-50"
                  >
                    <RefreshCw className={`h-3.5 w-3.5 text-oak-700 ${syncingProfile ? 'animate-spin' : ''}`} />
                    {syncingProfile ? 'Syncing...' : 'Sync Profile'}
                  </button>
                  <button
                    type="button"
                    onClick={handleSaveEdits}
                    disabled={saving}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-obsidian-900 text-oak-200 px-3 py-1.5 text-xs font-semibold"
                  >
                    <Save className="h-3.5 w-3.5 text-oak-400" /> {saving ? 'Saving...' : 'Save'}
                  </button>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-obsidian-700 mb-1">Resume Title</label>
                <input
                  className="w-full rounded-xl border border-cream-300 bg-white px-3 py-2 text-sm"
                  value={activeResume.title}
                  onChange={(e) => setActiveResume({ ...activeResume, title: e.target.value })}
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-obsidian-700 mb-1">Tailored Summary</label>
                <textarea
                  rows={4}
                  className="w-full rounded-xl border border-cream-300 bg-white px-3 py-2 text-sm"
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
                <label className="block text-xs font-semibold text-obsidian-700 mb-1">Skills (comma separated)</label>
                <input
                  className="w-full rounded-xl border border-cream-300 bg-white px-3 py-2 text-sm"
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

              <div>
                <label className="block text-xs font-semibold text-obsidian-700 mb-1">
                  Certifications (one per line)
                </label>
                <textarea
                  rows={2}
                  placeholder="DSA Certification in C/C++ — CodeBetter Institute"
                  className="w-full rounded-xl border border-cream-300 bg-white px-3 py-2 text-xs"
                  value={(activeResume.content_json.certifications || []).join('\n')}
                  onChange={(e) =>
                    setActiveResume({
                      ...activeResume,
                      content_json: {
                        ...activeResume.content_json,
                        certifications: e.target.value.split('\n'),
                      },
                    })
                  }
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-obsidian-700 mb-1">
                  Achievements & Activities (one per line)
                </label>
                <textarea
                  rows={2}
                  placeholder="Sports Captain"
                  className="w-full rounded-xl border border-cream-300 bg-white px-3 py-2 text-xs"
                  value={(activeResume.content_json.achievements || []).join('\n')}
                  onChange={(e) =>
                    setActiveResume({
                      ...activeResume,
                      content_json: {
                        ...activeResume.content_json,
                        achievements: e.target.value.split('\n'),
                      },
                    })
                  }
                />
              </div>

              <div className="border-t border-cream-200 pt-3 space-y-2.5">
                <div className="text-xs font-bold uppercase tracking-wider text-oak-700">
                  Contact & Links (Header)
                </div>
                <input
                  placeholder="Email Address (e.g. you@example.com)"
                  className="w-full rounded-xl border border-cream-300 bg-white px-2.5 py-1.5 text-xs"
                  value={activeResume.content_json.contact.email || ''}
                  onChange={(e) =>
                    setActiveResume({
                      ...activeResume,
                      content_json: {
                        ...activeResume.content_json,
                        contact: { ...activeResume.content_json.contact, email: e.target.value },
                      },
                    })
                  }
                />
                <div className="grid grid-cols-2 gap-2">
                  <input
                    placeholder="Phone"
                    className="rounded-xl border border-cream-300 bg-white px-2.5 py-1.5 text-xs"
                    value={activeResume.content_json.contact.phone || ''}
                    onChange={(e) =>
                      setActiveResume({
                        ...activeResume,
                        content_json: {
                          ...activeResume.content_json,
                          contact: { ...activeResume.content_json.contact, phone: e.target.value },
                        },
                      })
                    }
                  />
                  <input
                    placeholder="Location"
                    className="rounded-xl border border-cream-300 bg-white px-2.5 py-1.5 text-xs"
                    value={activeResume.content_json.contact.location || ''}
                    onChange={(e) =>
                      setActiveResume({
                        ...activeResume,
                        content_json: {
                          ...activeResume.content_json,
                          contact: { ...activeResume.content_json.contact, location: e.target.value },
                        },
                      })
                    }
                  />
                </div>
                <input
                  placeholder="LinkedIn URL (e.g. https://linkedin.com/in/...)"
                  className="w-full rounded-xl border border-cream-300 bg-white px-2.5 py-1.5 text-xs"
                  value={activeResume.content_json.contact.linkedin || ''}
                  onChange={(e) =>
                    setActiveResume({
                      ...activeResume,
                      content_json: {
                        ...activeResume.content_json,
                        contact: { ...activeResume.content_json.contact, linkedin: e.target.value },
                      },
                    })
                  }
                />
                <input
                  placeholder="GitHub URL (e.g. https://github.com/...)"
                  className="w-full rounded-xl border border-cream-300 bg-white px-2.5 py-1.5 text-xs"
                  value={activeResume.content_json.contact.github || ''}
                  onChange={(e) =>
                    setActiveResume({
                      ...activeResume,
                      content_json: {
                        ...activeResume.content_json,
                        contact: { ...activeResume.content_json.contact, github: e.target.value },
                      },
                    })
                  }
                />
                <input
                  placeholder="Portfolio URL (e.g. https://yourdomain.dev)"
                  className="w-full rounded-xl border border-cream-300 bg-white px-2.5 py-1.5 text-xs"
                  value={activeResume.content_json.contact.portfolio || ''}
                  onChange={(e) =>
                    setActiveResume({
                      ...activeResume,
                      content_json: {
                        ...activeResume.content_json,
                        contact: { ...activeResume.content_json.contact, portfolio: e.target.value },
                      },
                    })
                  }
                />

                {(activeResume.content_json.contact.other_links || []).map((lnk, idx) => (
                  <div key={idx} className="flex items-center gap-1.5">
                    <input
                      className="w-24 rounded-lg border border-cream-300 bg-white px-2 py-1 text-xs"
                      value={lnk.label}
                      onChange={(e) => {
                        const next = [...(activeResume.content_json.contact.other_links || [])];
                        next[idx] = { ...lnk, label: e.target.value };
                        setActiveResume({
                          ...activeResume,
                          content_json: {
                            ...activeResume.content_json,
                            contact: { ...activeResume.content_json.contact, other_links: next },
                          },
                        });
                      }}
                    />
                    <input
                      className="flex-1 min-w-0 rounded-lg border border-cream-300 bg-white px-2 py-1 text-xs"
                      value={lnk.url}
                      onChange={(e) => {
                        const next = [...(activeResume.content_json.contact.other_links || [])];
                        next[idx] = { ...lnk, url: e.target.value };
                        setActiveResume({
                          ...activeResume,
                          content_json: {
                            ...activeResume.content_json,
                            contact: { ...activeResume.content_json.contact, other_links: next },
                          },
                        });
                      }}
                    />
                    <button
                      type="button"
                      onClick={() =>
                        setActiveResume({
                          ...activeResume,
                          content_json: {
                            ...activeResume.content_json,
                            contact: {
                              ...activeResume.content_json.contact,
                              other_links: (activeResume.content_json.contact.other_links || []).filter(
                                (_, i) => i !== idx,
                              ),
                            },
                          },
                        })
                      }
                      className="p-1 text-rose-600 hover:bg-rose-50 rounded"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}

                <div className="flex items-center gap-1.5">
                  <input
                    placeholder="LeetCode"
                    className="w-24 rounded-lg border border-cream-300 bg-white px-2 py-1 text-xs"
                    value={newOtherLabel}
                    onChange={(e) => setNewOtherLabel(e.target.value)}
                  />
                  <input
                    placeholder="https://leetcode.com/..."
                    className="flex-1 min-w-0 rounded-lg border border-cream-300 bg-white px-2 py-1 text-xs"
                    value={newOtherUrl}
                    onChange={(e) => setNewOtherUrl(e.target.value)}
                  />
                  <button
                    type="button"
                    onClick={() => {
                      if (!newOtherLabel.trim() || !newOtherUrl.trim()) return;
                      setActiveResume({
                        ...activeResume,
                        content_json: {
                          ...activeResume.content_json,
                          contact: {
                            ...activeResume.content_json.contact,
                            other_links: [
                              ...(activeResume.content_json.contact.other_links || []),
                              { label: newOtherLabel.trim(), url: newOtherUrl.trim() },
                            ],
                          },
                        },
                      });
                      setNewOtherLabel('');
                      setNewOtherUrl('');
                    }}
                    className="p-1.5 rounded-lg bg-obsidian-900 text-oak-200 hover:bg-obsidian-800"
                    title="Add link"
                  >
                    <Plus className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              <div className="pt-2 grid grid-cols-3 gap-2">
                <button
                  type="button"
                  onClick={() => handleExport('pdf')}
                  className="inline-flex items-center justify-center gap-1 rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 text-xs font-semibold py-2.5 border border-oak-400/20"
                >
                  <Download className="h-3.5 w-3.5 text-oak-400" /> PDF
                </button>
                <button
                  type="button"
                  onClick={() => handleExport('tex')}
                  className="inline-flex items-center justify-center gap-1 rounded-xl bg-oak-500 hover:bg-oak-600 text-obsidian-950 text-xs font-semibold py-2.5"
                >
                  <Code2 className="h-3.5 w-3.5" /> .TEX
                </button>
                <button
                  type="button"
                  onClick={() => handleExport('docx')}
                  className="inline-flex items-center justify-center gap-1 rounded-xl border border-cream-300 bg-white hover:bg-oak-50 text-obsidian-800 text-xs font-semibold py-2.5"
                >
                  <Download className="h-3.5 w-3.5 text-oak-600" /> DOCX
                </button>
              </div>
              <Link
                to={`/ats-analyzer?resumeId=${activeResume.id}`}
                className="w-full inline-flex items-center justify-center gap-1.5 rounded-xl bg-oak-100 hover:bg-oak-200 text-oak-900 text-xs font-semibold py-2"
              >
                <FileCheck2 className="h-3.5 w-3.5" /> Send to ATS Analyzer
              </Link>
            </div>

            {/* Live Preview / LaTeX Source Toggle */}
            <div className="xl:col-span-5 space-y-3 min-w-0">
              <div className="flex items-center justify-between bg-cream-50 rounded-xl border border-cream-200 p-1.5">
                <div className="flex gap-1">
                  <button
                    type="button"
                    onClick={() => setPreviewMode('preview')}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold ${
                      previewMode === 'preview' ? 'bg-obsidian-900 text-oak-200' : 'text-obsidian-700 hover:bg-oak-50'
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
                      previewMode === 'latex' ? 'bg-obsidian-900 text-oak-200' : 'text-obsidian-700 hover:bg-oak-50'
                    }`}
                  >
                    <Code2 className="h-3.5 w-3.5" /> LaTeX (.tex) Source
                  </button>
                </div>
                {previewMode === 'latex' && (
                  <button
                    type="button"
                    onClick={handleCopyLatex}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-oak-100 text-oak-900 hover:bg-oak-200"
                  >
                    {copiedLatex ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                    {copiedLatex ? 'Copied!' : 'Copy LaTeX'}
                  </button>
                )}
              </div>

              {previewMode === 'latex' ? (
                <pre className="bg-obsidian-900 text-oak-200 rounded-2xl p-5 text-[11px] leading-relaxed overflow-auto max-h-[680px] font-mono border border-obsidian-700">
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
                        isLatexLayout ? 'uppercase text-slate-950' : 'text-obsidian-950'
                      }`}
                    >
                      {activeResume.content_json.contact.full_name}
                    </h3>
                    {(activeResume.content_json.contact.phone || activeResume.content_json.contact.location) && (
                      <p className="text-[11px] text-slate-700 mt-1">
                        {[activeResume.content_json.contact.phone, activeResume.content_json.contact.location]
                          .filter(Boolean)
                          .join('   •   ')}
                      </p>
                    )}
                    <div
                      className={`mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-700 ${
                        isLatexLayout ? 'justify-center' : ''
                      }`}
                    >
                      {activeResume.content_json.contact.email && (
                        <a
                          href={`mailto:${activeResume.content_json.contact.email}`}
                          className="inline-flex items-center gap-1 hover:underline"
                        >
                          <Mail className="h-3 w-3" />
                          <span>{activeResume.content_json.contact.email}</span>
                        </a>
                      )}
                      {activeResume.content_json.contact.linkedin && (
                        <a
                          href={toHref(activeResume.content_json.contact.linkedin)}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 hover:underline"
                        >
                          <Linkedin className="h-3 w-3" />
                          <span>LinkedIn</span>
                        </a>
                      )}
                      {activeResume.content_json.contact.github && (
                        <a
                          href={toHref(activeResume.content_json.contact.github)}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 hover:underline"
                        >
                          <Github className="h-3 w-3" />
                          <span>GitHub</span>
                        </a>
                      )}
                      {activeResume.content_json.contact.portfolio && (
                        <a
                          href={toHref(activeResume.content_json.contact.portfolio)}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 hover:underline"
                        >
                          <Globe className="h-3 w-3" />
                          <span>Portfolio</span>
                        </a>
                      )}
                      {(activeResume.content_json.contact.other_links || []).map((lnk, idx) =>
                        lnk.label && lnk.url ? (
                          <a
                            key={idx}
                            href={toHref(lnk.url)}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 hover:underline"
                          >
                            <Link2 className="h-3 w-3" />
                            <span>{lnk.label}</span>
                          </a>
                        ) : null,
                      )}
                    </div>
                  </div>

                  {/* Summary */}
                  <div>
                    <h4
                      className={`text-[11px] font-bold uppercase tracking-wider pb-0.5 mb-1.5 ${
                        isLatexLayout
                          ? 'text-slate-950 border-b border-slate-800'
                          : 'text-obsidian-950 border-b border-oak-300'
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
                            : 'text-obsidian-950 border-b border-oak-300'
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
                          : 'text-obsidian-950 border-b border-oak-300'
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
                            : 'text-obsidian-950 border-b border-oak-300'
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
                            : 'text-obsidian-950 border-b border-oak-300'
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

                  {/* Certifications */}
                  {(activeResume.content_json.certifications || []).filter((c) => c.trim()).length > 0 && (
                    <div>
                      <h4
                        className={`text-[11px] font-bold uppercase tracking-wider pb-0.5 mb-1.5 ${
                          isLatexLayout
                            ? 'text-slate-950 border-b border-slate-800'
                            : 'text-obsidian-950 border-b border-oak-300'
                        }`}
                      >
                        Certifications
                      </h4>
                      <ul className="list-disc pl-4 text-[11.5px] font-normal space-y-0.5 text-slate-700">
                        {(activeResume.content_json.certifications || [])
                          .filter((c) => c.trim())
                          .map((cert, idx) => (
                            <li key={idx} className="font-normal text-slate-700">
                              {cert}
                            </li>
                          ))}
                      </ul>
                    </div>
                  )}

                  {/* Achievements & Activities */}
                  {(activeResume.content_json.achievements || []).filter((a) => a.trim()).length > 0 && (
                    <div>
                      <h4
                        className={`text-[11px] font-bold uppercase tracking-wider pb-0.5 mb-1.5 ${
                          isLatexLayout
                            ? 'text-slate-950 border-b border-slate-800'
                            : 'text-obsidian-950 border-b border-oak-300'
                        }`}
                      >
                        Achievements & Activities
                      </h4>
                      <ul className="list-disc pl-4 text-[11.5px] font-normal space-y-0.5 text-slate-700">
                        {(activeResume.content_json.achievements || [])
                          .filter((a) => a.trim())
                          .map((item, idx) => (
                            <li key={idx} className="font-normal text-slate-700">
                              {item}
                            </li>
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
