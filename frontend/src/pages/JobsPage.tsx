import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowUpRight,
  Bookmark,
  Briefcase,
  ExternalLink,
  Filter,
  MapPin,
  PlusCircle,
  RefreshCw,
  Search,
  X,
} from 'lucide-react';
import { apiRequest } from '../api/client';
import { Job } from '../types';

export const JobsPage: React.FC = () => {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [roleFilter, setRoleFilter] = useState('');
  const [locationFilter, setLocationFilter] = useState('');
  const [workMode, setWorkMode] = useState('All');
  const [jobType, setJobType] = useState('All');
  const [expLevel, setExpLevel] = useState('All');
  const [skillFilter, setSkillFilter] = useState('');

  const [showIngest, setShowIngest] = useState(false);
  const [customTitle, setCustomTitle] = useState('');
  const [customCompany, setCustomCompany] = useState('');
  const [customLocation, setCustomLocation] = useState('Remote');
  const [customMode, setCustomMode] = useState('Remote');
  const [customType, setCustomType] = useState('Internship');
  const [customUrl, setCustomUrl] = useState('https://careers.example.com');
  const [customDesc, setCustomDesc] = useState('');
  const [ingestError, setIngestError] = useState('');
  const [syncing, setSyncing] = useState(false);
  const [syncMsg, setSyncMsg] = useState('');
  const [pageError, setPageError] = useState('');

  const handleSyncLiveJobs = async () => {
    setSyncing(true);
    setSyncMsg('');
    setPageError('');
    try {
      const res = await apiRequest<{ inserted: number; total_jobs: number }>('/jobs/sync', {
        method: 'POST',
      });
      setSyncMsg(`Synced live job boards: ${res.inserted} new listings added (${res.total_jobs} total live jobs).`);
      await fetchJobs();
    } catch (err) {
      setPageError(err instanceof Error ? err.message : 'Failed to sync live jobs');
    } finally {
      setSyncing(false);
    }
  };

  const fetchJobs = async () => {
    setLoading(true);
    setPageError('');
    try {
      const params = new URLSearchParams();
      if (roleFilter) params.set('role', roleFilter);
      if (locationFilter) params.set('location', locationFilter);
      if (workMode !== 'All') params.set('work_mode', workMode);
      if (jobType !== 'All') params.set('job_type', jobType);
      if (expLevel !== 'All') params.set('experience_level', expLevel);
      if (skillFilter) params.set('skill', skillFilter);
      const data = await apiRequest<Job[]>(`/jobs?${params.toString()}`);
      setJobs(data);
    } catch (err) {
      setPageError(err instanceof Error ? err.message : 'Failed to load jobs');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchJobs();
  }, [workMode, jobType, expLevel]);

  const handleSaveJob = async (job: Job) => {
    await apiRequest('/applications', {
      method: 'POST',
      body: JSON.stringify({
        job_id: job.id,
        status: job.application_status || 'Saved',
        original_url: job.original_url,
      }),
    });
    fetchJobs();
  };

  const handleIngest = async (e: React.FormEvent) => {
    e.preventDefault();
    setIngestError('');
    try {
      await apiRequest('/jobs/ingest', {
        method: 'POST',
        body: JSON.stringify({
          title: customTitle,
          company: customCompany,
          location: customLocation,
          work_mode: customMode,
          job_type: customType,
          original_url: customUrl,
          description: customDesc,
          source: 'User-Provided JD',
        }),
      });
      setShowIngest(false);
      setCustomTitle('');
      setCustomCompany('');
      setCustomDesc('');
      fetchJobs();
    } catch (err) {
      setIngestError(err instanceof Error ? err.message : 'Failed to parse job description');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Job Explorer</h1>
          <p className="text-sm text-slate-600">
            Ranked by AI compatibility using your verified skills, projects, and eligibility.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={handleSyncLiveJobs}
            disabled={syncing}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 text-sm font-semibold px-4 py-2.5 disabled:opacity-60"
          >
            <RefreshCw className={`h-4 w-4 ${syncing ? 'animate-spin' : ''}`} />
            {syncing ? 'Syncing Live APIs...' : 'Sync Live Jobs'}
          </button>
          <button
            onClick={() => setShowIngest(true)}
            className="inline-flex items-center gap-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold px-4 py-2.5"
          >
            <PlusCircle className="h-4 w-4" />
            Paste Custom JD / URL
          </button>
        </div>
      </div>

      {pageError && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 text-rose-700 px-4 py-2.5 text-sm">
          {pageError}
        </div>
      )}
      {syncMsg && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 px-4 py-2.5 text-sm">
          {syncMsg}
        </div>
      )}

      {/* Filters */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 space-y-3">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase text-slate-500">
          <Filter className="h-3.5 w-3.5" /> Filter Opportunities
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
          <div className="relative">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              placeholder="Role or keyword"
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value)}
              className="w-full rounded-xl border border-slate-300 pl-9 pr-3 py-2 text-sm"
            />
          </div>
          <input
            placeholder="Location (e.g. Remote)"
            value={locationFilter}
            onChange={(e) => setLocationFilter(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={workMode}
            onChange={(e) => setWorkMode(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
          >
            <option value="All">All Work Modes</option>
            <option value="Remote">Remote</option>
            <option value="Hybrid">Hybrid</option>
            <option value="Onsite">Onsite</option>
          </select>
          <select
            value={jobType}
            onChange={(e) => setJobType(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
          >
            <option value="All">Internship & Full-Time</option>
            <option value="Internship">Internship</option>
            <option value="Full-Time">Full-Time</option>
          </select>
          <select
            value={expLevel}
            onChange={(e) => setExpLevel(e.target.value)}
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
          >
            <option value="All">Any Experience</option>
            <option value="Fresher">Fresher</option>
            <option value="0-1">0-1 Years</option>
          </select>
          <div className="flex gap-2">
            <input
              placeholder="Skill (e.g. SQL)"
              value={skillFilter}
              onChange={(e) => setSkillFilter(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              onClick={fetchJobs}
              className="rounded-xl bg-brand-600 text-white px-3.5 py-2 text-sm font-semibold shrink-0"
            >
              Apply
            </button>
          </div>
        </div>
      </div>

      {/* Job Cards */}
      {loading ? (
        <div className="p-8 text-center text-slate-500">Evaluating AI job matches...</div>
      ) : jobs.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center text-slate-500">
          No jobs matched those filters. Try clearing filters or paste a custom job description!
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {jobs.map((job) => (
            <div key={job.id} className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-col justify-between hover:border-brand-300 transition-all shadow-sm">
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-[11px] font-semibold uppercase tracking-wider text-brand-600 bg-brand-50 px-2 py-0.5 rounded-md">
                        {job.job_type}
                      </span>
                      <span className="text-[11px] font-medium text-slate-500 bg-slate-100 px-2 py-0.5 rounded-md">
                        {job.source}
                      </span>
                    </div>
                    <h2 className="mt-2 text-lg font-bold text-slate-900">{job.title}</h2>
                    <div className="text-sm font-medium text-slate-700">{job.company}</div>
                  </div>
                  <div className="rounded-2xl bg-brand-50 border border-brand-200 px-3.5 py-2 text-center shrink-0">
                    <div className="text-xl font-extrabold text-brand-700">{job.match?.overall_score ?? 0}%</div>
                    <div className="text-[10px] font-semibold text-brand-600 uppercase">AI Match</div>
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-600">
                  <span className="inline-flex items-center gap-1">
                    <MapPin className="h-3.5 w-3.5" /> {job.location} ({job.work_mode})
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Briefcase className="h-3.5 w-3.5" /> {job.experience_level}
                  </span>
                  {job.salary_or_stipend && <span className="font-semibold text-slate-800">{job.salary_or_stipend}</span>}
                </div>

                <div className="mt-4">
                  <div className="text-[11px] font-semibold uppercase text-slate-400 mb-1.5">Required Skills</div>
                  <div className="flex flex-wrap gap-1.5">
                    {(job.requirements?.required_skills || []).map((sk) => {
                      const matched = job.match?.matching_skills.includes(sk);
                      return (
                        <span
                          key={sk}
                          className={`text-xs px-2.5 py-0.5 rounded-full font-medium ${
                            matched
                              ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                              : 'bg-slate-100 text-slate-700'
                          }`}
                        >
                          {matched ? '✓ ' : ''}
                          {sk}
                        </span>
                      );
                    })}
                  </div>
                </div>
              </div>

              <div className="mt-5 pt-4 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Link
                    to={`/jobs/${job.id}`}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold px-3.5 py-2"
                  >
                    View Details
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </Link>
                  <button
                    onClick={() => handleSaveJob(job)}
                    className={`inline-flex items-center gap-1.5 rounded-xl border text-xs font-semibold px-3 py-2 ${
                      job.is_saved
                        ? 'bg-emerald-50 border-emerald-200 text-emerald-700'
                        : 'bg-white border-slate-300 text-slate-700 hover:bg-slate-50'
                    }`}
                  >
                    <Bookmark className="h-3.5 w-3.5" />
                    {job.is_saved ? job.application_status : 'Save Job'}
                  </button>
                </div>
                <a
                  href={job.original_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 hover:text-brand-600"
                >
                  Original Link <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Custom JD Modal */}
      {showIngest && (
        <div className="fixed inset-0 z-50 bg-slate-950/60 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-lg text-slate-900">User-Provided Job Description Adapter</h3>
              <button onClick={() => setShowIngest(false)} className="text-slate-400 hover:text-slate-700">
                <X className="h-5 w-5" />
              </button>
            </div>
            {ingestError && <div className="text-xs text-rose-600 bg-rose-50 p-2.5 rounded-lg">{ingestError}</div>}
            <form onSubmit={handleIngest} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <input
                  required
                  placeholder="Job Title"
                  value={customTitle}
                  onChange={(e) => setCustomTitle(e.target.value)}
                  className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
                <input
                  required
                  placeholder="Company Name"
                  value={customCompany}
                  onChange={(e) => setCustomCompany(e.target.value)}
                  className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-3 gap-3">
                <input
                  placeholder="Location"
                  value={customLocation}
                  onChange={(e) => setCustomLocation(e.target.value)}
                  className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
                <select
                  value={customMode}
                  onChange={(e) => setCustomMode(e.target.value)}
                  className="rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
                >
                  <option value="Remote">Remote</option>
                  <option value="Hybrid">Hybrid</option>
                  <option value="Onsite">Onsite</option>
                </select>
                <select
                  value={customType}
                  onChange={(e) => setCustomType(e.target.value)}
                  className="rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
                >
                  <option value="Internship">Internship</option>
                  <option value="Full-Time">Full-Time</option>
                </select>
              </div>
              <input
                placeholder="Original Application URL"
                value={customUrl}
                onChange={(e) => setCustomUrl(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
              <textarea
                required
                rows={4}
                placeholder="Paste the full job description here. AI CareerPilot will extract required skills and compute your match score..."
                value={customDesc}
                onChange={(e) => setCustomDesc(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="w-full rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold py-2.5 text-sm"
              >
                Parse & Add Job to Explorer
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
