import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ExternalLink, Save, Trash2 } from 'lucide-react';
import { apiRequest } from '../api/client';
import { ApplicationRecord } from '../types';

const STAGES: Array<'Saved' | 'Applied' | 'Interview' | 'Rejected'> = [
  'Saved',
  'Applied',
  'Interview',
  'Rejected',
];

const STAGE_COLORS: Record<string, string> = {
  Saved: 'bg-cream-50 text-obsidian-900 border-cream-300',
  Applied: 'bg-oak-100 text-obsidian-900 border-oak-300',
  Interview: 'bg-obsidian-900 text-oak-200 border-oak-400/40',
  Rejected: 'bg-rose-50 text-rose-900 border-rose-200',
};

export const ApplicationsPage: React.FC = () => {
  const [apps, setApps] = useState<ApplicationRecord[]>([]);
  const [filterStage, setFilterStage] = useState<string>('All');
  const [savingId, setSavingId] = useState<number | null>(null);
  const [error, setError] = useState('');

  const loadApps = async () => {
    setError('');
    try {
      const data = await apiRequest<ApplicationRecord[]>('/applications');
      setApps(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load applications');
    }
  };

  useEffect(() => {
    loadApps();
  }, []);

  const counts = STAGES.reduce<Record<string, number>>((acc, st) => {
    acc[st] = apps.filter((a) => a.status === st).length;
    return acc;
  }, {});

  const handleUpdate = async (app: ApplicationRecord) => {
    setSavingId(app.id);
    setError('');
    try {
      await apiRequest(`/applications/${app.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          status: app.status,
          notes: app.notes,
          applied_date: app.applied_date,
        }),
      });
      await loadApps();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update application');
    } finally {
      setSavingId(null);
    }
  };

  const handleDelete = async (id: number) => {
    setError('');
    try {
      await apiRequest(`/applications/${id}`, { method: 'DELETE' });
      loadApps();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete application');
    }
  };

  const visible = filterStage === 'All' ? apps : apps.filter((a) => a.status === filterStage);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-obsidian-900">Application Tracker</h1>
        <p className="text-sm text-obsidian-600">
          Manage your saved and submitted applications, record dates and notes, and jump to official portals.
        </p>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 text-rose-700 px-4 py-2.5 text-sm">
          {error}
        </div>
      )}

      {/* Stage KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {STAGES.map((stage) => (
          <button
            key={stage}
            onClick={() => setFilterStage(filterStage === stage ? 'All' : stage)}
            className={`text-left rounded-2xl border p-5 transition-all ${
              filterStage === stage ? 'ring-2 ring-oak-500 ' : ''
            }${STAGE_COLORS[stage]}`}
          >
            <div className="text-xs font-bold uppercase tracking-wider">{stage}</div>
            <div className="text-3xl font-extrabold mt-1 tabular-nums">{String(counts[stage] || 0).padStart(2, '0')}</div>
          </button>
        ))}
      </div>

      {/* Applications List */}
      <div className="space-y-4">
        {visible.length === 0 ? (
          <div className="bg-cream-50 rounded-2xl border border-cream-200 p-10 text-center text-obsidian-600">
            No applications in this stage yet. Save a job from{' '}
            <Link to="/jobs" className="text-oak-700 font-semibold underline">
              Job Explorer
            </Link>
            .
          </div>
        ) : (
          visible.map((app) => (
            <div key={app.id} className="bg-cream-50 rounded-2xl border border-cream-200 p-5 space-y-4">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <Link to={`/jobs/${app.job_id}`} className="text-lg font-bold text-obsidian-900 hover:text-oak-700">
                      {app.job_title}
                    </Link>
                    {app.match_score !== null && (
                      <span className="text-xs font-semibold bg-obsidian-900 text-oak-200 px-2.5 py-0.5 rounded-full">
                        {app.match_score}% Match
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-obsidian-600 mt-0.5">
                    {app.company} · {app.location} ({app.work_mode}) · {app.job_type}
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <a
                    href={app.original_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-xl border border-cream-300 bg-white px-3 py-2 text-xs font-semibold text-obsidian-800 hover:bg-oak-50"
                  >
                    Open Original Portal <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                  <button
                    onClick={() => handleUpdate(app)}
                    disabled={savingId === app.id}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 px-3.5 py-2 text-xs font-semibold"
                  >
                    <Save className="h-3.5 w-3.5 text-oak-400" />
                    {savingId === app.id ? 'Saving...' : 'Save Changes'}
                  </button>
                  <button
                    onClick={() => handleDelete(app.id)}
                    className="p-2 rounded-xl text-rose-600 hover:bg-rose-50"
                    title="Remove"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                <div>
                  <label className="block text-[11px] font-semibold text-obsidian-600 mb-1">Stage</label>
                  <select
                    value={app.status}
                    onChange={(e) =>
                      setApps((prev) =>
                        prev.map((x) =>
                          x.id === app.id ? { ...x, status: e.target.value as ApplicationRecord['status'] } : x,
                        ),
                      )
                    }
                    className="w-full rounded-xl border border-cream-300 px-3 py-2 text-sm bg-white"
                  >
                    {STAGES.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] font-semibold text-obsidian-600 mb-1">Application Date</label>
                  <input
                    type="date"
                    value={app.applied_date}
                    onChange={(e) =>
                      setApps((prev) =>
                        prev.map((x) => (x.id === app.id ? { ...x, applied_date: e.target.value } : x)),
                      )
                    }
                    className="w-full rounded-xl border border-cream-300 px-3 py-2 text-sm bg-white"
                  />
                </div>

                <div className="md:col-span-2">
                  <label className="block text-[11px] font-semibold text-obsidian-600 mb-1">Notes</label>
                  <input
                    placeholder="Interview prep notes, referral contact, follow-up date..."
                    value={app.notes}
                    onChange={(e) =>
                      setApps((prev) =>
                        prev.map((x) => (x.id === app.id ? { ...x, notes: e.target.value } : x)),
                      )
                    }
                    className="w-full rounded-xl border border-cream-300 px-3 py-2 text-sm bg-white"
                  />
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
