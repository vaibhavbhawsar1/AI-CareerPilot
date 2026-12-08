import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Bookmark,
  Briefcase,
  CheckCircle2,
  Clock,
  SlidersHorizontal,
  Target,
  UserCheck,
} from 'lucide-react';
import { apiRequest } from '../api/client';
import { DashboardData } from '../types';

export const DashboardPage: React.FC = () => {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest<DashboardData>('/dashboard')
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="p-6 text-rose-600">{error}</div>;
  if (!data) return <div className="p-6 text-obsidian-600">Loading AI CareerPilot dashboard...</div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-obsidian-900">Career Command Dashboard</h1>
          <p className="text-sm text-obsidian-600">
            Track profile readiness, job recommendations, and application momentum.
          </p>
        </div>
        <div className="flex gap-2">
          <Link
            to="/profile"
            className="rounded-xl border border-cream-300 bg-cream-50 hover:bg-oak-100 px-4 py-2 text-sm font-semibold text-obsidian-800 transition-colors"
          >
            Update Profile
          </Link>
          <Link
            to="/jobs"
            className="inline-flex items-center gap-1.5 rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 px-4 py-2 text-sm font-semibold border border-oak-400/25 transition-colors"
          >
            Explore Jobs
            <ArrowRight className="h-4 w-4 text-oak-400" />
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="bg-cream-50/90 backdrop-blur-[2px] rounded-2xl border border-cream-200 p-5 shadow-sm min-w-0">
          <div className="flex items-center justify-between text-oak-700 text-xs font-semibold uppercase tracking-wider">
            <span>Profile Completion</span>
            <UserCheck className="h-4 w-4 text-oak-600" />
          </div>
          <div className="mt-2 text-3xl font-extrabold text-obsidian-900 tabular-nums">{data.profile_completion}%</div>
          <div className="mt-2.5 grid grid-cols-10 gap-1">
            {(data.completion_checklist && data.completion_checklist.length > 0
              ? data.completion_checklist
              : Array.from({ length: 10 }, (_, idx) => ({
                  key: String(idx),
                  completed: (idx + 1) * 10 <= data.profile_completion,
                }))
            ).map((item) => (
              <div
                key={item.key}
                className={`h-1.5 rounded-sm ${item.completed ? 'bg-obsidian-900' : 'bg-cream-200'}`}
              />
            ))}
          </div>
          {(() => {
            const remaining = (data.completion_checklist || []).filter((i) => !i.completed);
            if (remaining.length === 0) {
              return <div className="mt-2 text-xs text-oak-700 font-medium">All 10 profile checks verified</div>;
            }
            return (
              <div className="mt-2.5 space-y-1">
                <div className="text-[11px] font-medium text-obsidian-600">
                  Remaining ({remaining.length}):
                </div>
                <div className="flex flex-wrap gap-1">
                  {remaining.map((item) => (
                    <Link
                      key={item.key}
                      to={`/profile?tab=${item.tab}`}
                      className="text-[11px] bg-oak-100 hover:bg-oak-200 text-oak-800 border border-oak-200 px-2 py-0.5 rounded font-medium"
                    >
                      + {item.label}
                    </Link>
                  ))}
                </div>
              </div>
            );
          })()}
        </div>

        <div className="bg-cream-50/90 backdrop-blur-[2px] rounded-2xl border border-cream-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-oak-700 text-xs font-semibold uppercase tracking-wider">
            <span>Average Match Score</span>
            <Target className="h-4 w-4 text-oak-600" />
          </div>
          <div className="mt-2 text-3xl font-extrabold text-obsidian-900 tabular-nums">{data.average_match_score}%</div>
          <div className="mt-1 text-xs text-obsidian-600">Matched compatibility across skill-required roles</div>
        </div>

        <div className="bg-cream-50/90 backdrop-blur-[2px] rounded-2xl border border-cream-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-oak-700 text-xs font-semibold uppercase tracking-wider">
            <span>Saved Jobs</span>
            <Bookmark className="h-4 w-4 text-oak-600" />
          </div>
          <div className="mt-2 text-3xl font-extrabold text-obsidian-900 tabular-nums">{data.saved_jobs_count}</div>
          <div className="mt-1 text-xs text-obsidian-600">Bookmarked for resume tailoring</div>
        </div>

        <div className="bg-cream-50/90 backdrop-blur-[2px] rounded-2xl border border-cream-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-oak-700 text-xs font-semibold uppercase tracking-wider">
            <span>Tracked Applications</span>
            <Briefcase className="h-4 w-4 text-oak-600" />
          </div>
          <div className="mt-2 text-3xl font-extrabold text-obsidian-900 tabular-nums">{data.applications_count}</div>
          <div className="mt-1 text-xs text-obsidian-600">
            Applied: {data.stage_counts.Applied || 0} · Interview: {data.stage_counts.Interview || 0}
          </div>
        </div>
      </div>

      {/* Top Recommendations + Recent Activity */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 bg-cream-50/90 backdrop-blur-[2px] rounded-2xl border border-cream-200 p-6 shadow-sm min-w-0">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-bold text-obsidian-900 flex items-center gap-2">
              <SlidersHorizontal className="h-4 w-4 text-oak-600" />
              Top Job Recommendations
            </h2>
            <Link to="/jobs" className="text-xs font-semibold text-oak-700 hover:text-obsidian-900 hover:underline">
              View All Jobs
            </Link>
          </div>
          <div className="space-y-3">
            {data.top_recommendations.length === 0 ? (
              <div className="rounded-xl border border-dashed border-oak-300 bg-white/80 p-6 text-center space-y-2.5">
                <p className="text-sm font-semibold text-obsidian-900">
                  No job recommendations yet
                </p>
                <p className="text-xs text-obsidian-600 max-w-md mx-auto">
                  We only suggest jobs requiring verified technical skills that align with your profile. Add your
                  skills, projects, or upload your resume to see matched opportunities.
                </p>
                <Link
                  to="/profile"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-obsidian-900 text-oak-200 px-4 py-2 text-xs font-semibold"
                >
                  Update My Profile →
                </Link>
              </div>
            ) : (
              data.top_recommendations.map((job) => (
              <div
                key={job.id}
                className="rounded-xl border border-cream-200 bg-white p-4 hover:border-oak-400 transition-all flex flex-col sm:flex-row sm:items-center justify-between gap-3"
              >
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <Link to={`/jobs/${job.id}`} className="font-bold text-obsidian-900 hover:text-oak-700">
                      {job.title}
                    </Link>
                    <span className="text-xs rounded-full bg-oak-100 text-oak-800 px-2.5 py-0.5 font-medium">
                      {job.job_type}
                    </span>
                  </div>
                  <div className="text-xs text-obsidian-600 mt-1">
                    {job.company} · {job.location} ({job.work_mode}) · {job.salary_or_stipend}
                  </div>
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {job.match?.matching_skills.slice(0, 4).map((s) => (
                      <span key={s} className="text-[11px] bg-obsidian-900 text-oak-200 px-2 py-0.5 rounded-md font-medium">
                        ✓ {s}
                      </span>
                    ))}
                    {job.match?.missing_skills.slice(0, 2).map((s) => (
                      <span key={s} className="text-[11px] bg-oak-100 text-oak-800 border border-oak-200 px-2 py-0.5 rounded-md font-medium">
                        Gap: {s}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="flex sm:flex-col items-center sm:items-end justify-between gap-2 shrink-0">
                  <div className="rounded-xl bg-obsidian-900 border border-oak-400/30 px-3 py-1.5 text-center">
                    <div className="text-lg font-extrabold text-oak-300 tabular-nums">{job.match?.overall_score ?? 0}%</div>
                    <div className="text-[10px] text-cream-200/80 font-semibold uppercase">Match Est.</div>
                  </div>
                  <Link
                    to={`/jobs/${job.id}`}
                    className="text-xs font-semibold text-oak-700 hover:text-obsidian-900 hover:underline"
                  >
                    Match Report →
                  </Link>
                </div>
              </div>
              ))
            )}
          </div>
        </div>

        <div className="bg-cream-50/90 backdrop-blur-[2px] rounded-2xl border border-cream-200 p-6 shadow-sm min-w-0">
          <h2 className="font-bold text-obsidian-900 flex items-center gap-2 mb-4">
            <Clock className="h-4 w-4 text-oak-600" />
            Recent Activity
          </h2>
          <div className="space-y-3">
            {data.recent_activity.length === 0 ? (
              <p className="text-sm text-obsidian-600">No activity recorded yet.</p>
            ) : (
              data.recent_activity.map((act) => (
                <div key={act.id} className="flex items-start gap-2.5 text-sm border-b border-cream-200 pb-2.5 last:border-0">
                  <CheckCircle2 className="h-4 w-4 text-oak-600 mt-0.5 shrink-0" />
                  <div>
                    <div className="font-semibold text-obsidian-900 text-xs">{act.action}</div>
                    <div className="text-xs text-obsidian-600">{act.detail}</div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
