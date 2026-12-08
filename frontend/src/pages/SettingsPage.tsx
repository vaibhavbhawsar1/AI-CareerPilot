import React, { useEffect, useState } from 'react';
import { CheckCircle2, Database, Link2, Save, Server, Shield } from 'lucide-react';
import { apiRequest } from '../api/client';
import { IntegrationItem } from '../types';

interface HealthStatus {
  status: string;
  service: string;
  database?: { dialect: string; status: string };
  redis?: { enabled: boolean; status: string; url: string };
}

export const SettingsPage: React.FC = () => {
  const [items, setItems] = useState<IntegrationItem[]>([]);
  const [infraHealth, setInfraHealth] = useState<HealthStatus | null>(null);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest<IntegrationItem[]>('/integrations')
      .then(setItems)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load integrations'));
    apiRequest<HealthStatus>('/health')
      .then(setInfraHealth)
      .catch(() => {});
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setMessage('');
    setError('');
    try {
      const updated = await apiRequest<IntegrationItem[]>('/integrations', {
        method: 'PUT',
        body: JSON.stringify(items),
      });
      setItems(updated);
      setMessage('Authorized platform connections updated.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save integrations');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-obsidian-900">Settings & Authorized Integrations</h1>
        <p className="text-sm text-obsidian-600">
          Manage authorized external developer profiles. No external data is imported or shared without your explicit toggle.
        </p>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 text-rose-700 px-4 py-2.5 text-sm">
          {error}
        </div>
      )}
      {message && (
        <div className="rounded-xl bg-obsidian-900 text-oak-200 px-4 py-2.5 text-sm flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 text-oak-400" />
          {message}
        </div>
      )}

      <div className="bg-cream-50 rounded-2xl border border-cream-200 p-6 space-y-5">
        {items.map((item, idx) => (
          <div key={item.provider} className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-cream-200 pb-4 last:border-0 last:pb-0">
            <div className="flex-1">
              <div className="flex items-center gap-2 font-bold text-obsidian-900 capitalize">
                <Link2 className="h-4 w-4 text-oak-600" />
                {item.provider}
              </div>
              <input
                placeholder={`Enter your ${item.provider} profile URL`}
                value={item.handle_or_url}
                onChange={(e) => {
                  const next = [...items];
                  next[idx] = { ...item, handle_or_url: e.target.value };
                  setItems(next);
                }}
                className="mt-2 w-full rounded-xl border border-cream-300 bg-white px-3 py-2 text-sm"
              />
            </div>

            <label className="inline-flex items-center gap-2 cursor-pointer text-sm font-medium text-obsidian-800 shrink-0">
              <input
                type="checkbox"
                checked={item.authorized}
                onChange={(e) => {
                  const next = [...items];
                  next[idx] = { ...item, authorized: e.target.checked };
                  setItems(next);
                }}
                className="h-4 w-4 rounded accent-obsidian-900"
              />
              Authorized
            </label>
          </div>
        ))}

        <div className="pt-2 flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs text-obsidian-600">
            <Shield className="h-4 w-4 text-oak-600" />
            Private resumes and applications are strictly isolated per user account.
          </div>
          <button
            onClick={handleSave}
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 text-sm font-semibold px-4 py-2.5 border border-oak-400/25"
          >
            <Save className="h-4 w-4 text-oak-400" />
            {saving ? 'Saving...' : 'Save Connections'}
          </button>
        </div>
      </div>

      {infraHealth && (
        <div className="bg-cream-50 rounded-2xl border border-cream-200 p-6 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-obsidian-900 flex items-center gap-2">
              <Server className="h-4 w-4 text-oak-600" /> Infrastructure Connections
            </h2>
            <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-obsidian-900 text-oak-200 uppercase">
              {infraHealth.status}
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div className="rounded-xl bg-white border border-cream-200 p-3.5 flex items-center justify-between">
              <div className="flex items-center gap-2 font-semibold text-obsidian-800">
                <Database className="h-4 w-4 text-oak-600" />
                Database ({infraHealth.database?.dialect || 'unknown'})
              </div>
              <span className="font-bold text-obsidian-900 capitalize">
                {infraHealth.database?.status || 'unknown'}
              </span>
            </div>
            <div className="rounded-xl bg-white border border-cream-200 p-3.5 flex items-center justify-between">
              <div className="flex items-center gap-2 font-semibold text-obsidian-800">
                <Server className="h-4 w-4 text-oak-600" />
                Redis Cache
              </div>
              <span className="font-bold text-obsidian-900 capitalize">
                {infraHealth.redis?.status || 'disabled'}
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
