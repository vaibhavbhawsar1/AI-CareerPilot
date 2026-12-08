import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  Check,
  ChevronDown,
  ChevronUp,
  Circle,
  FileText,
  FileUp,
  Plus,
  RotateCcw,
  Save,
  Trash2,
  UserPlus,
  X,
} from 'lucide-react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { CandidateProfile, CompletionChecklistItem, ParsedResumePreview } from '../types';

type TabKey = 'personal' | 'education' | 'skills' | 'projects' | 'experience' | 'certifications' | 'preferences';

const TABS: { key: TabKey; label: string }[] = [
  { key: 'personal', label: 'Personal Details' },
  { key: 'education', label: 'Education' },
  { key: 'skills', label: 'Skills' },
  { key: 'projects', label: 'Projects' },
  { key: 'experience', label: 'Work Experience' },
  { key: 'certifications', label: 'Certifications' },
  { key: 'preferences', label: 'Career Preferences' },
];

function computeLiveChecklist(profile: CandidateProfile): CompletionChecklistItem[] {
  const items: Array<[string, string, string, TabKey, boolean]> = [
    ['full_name', 'Full Name', 'Add your full name in Personal Details.', 'personal', Boolean(profile.full_name?.trim())],
    ['email', 'Email Address', 'Add your primary email in Personal Details.', 'personal', Boolean(profile.email?.trim())],
    ['phone', 'Phone Number', 'Add a contact phone number in Personal Details.', 'personal', Boolean(profile.phone?.trim())],
    ['location', 'Location / City', 'Add your city/location in Personal Details.', 'personal', Boolean(profile.location?.trim())],
    ['summary', 'Professional Summary', 'Write a 2–3 sentence summary in Personal Details.', 'personal', Boolean(profile.summary?.trim())],
    ['education', 'Education & CGPA', 'Add your college degree and CGPA in Education.', 'education', profile.education.length > 0],
    ['skills', 'Technical Skills (3+)', 'Verify at least 3 technical skills in the Skills tab.', 'skills', profile.skills.length >= 3],
    ['projects', 'Projects (1+)', 'Add at least 1 academic or personal project.', 'projects', profile.projects.length > 0],
    ['preferred_roles', 'Preferred Job Roles', 'Add target roles in Career Preferences.', 'preferences', profile.preferred_roles.length > 0],
    [
      'certifications_or_experience',
      'Certifications or Experience',
      'Add at least 1 certification or internship/work experience.',
      'certifications',
      profile.certifications.length > 0 || profile.experiences.length > 0,
    ],
  ];
  return items.map(([key, label, hint, tab, completed]) => ({
    key,
    label,
    hint,
    tab,
    weight: 10,
    completed,
  }));
}

export const ProfilePage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const initialTab = searchParams.get('tab') as TabKey | null;
  const validTabs = new Set<TabKey>(['personal', 'education', 'skills', 'projects', 'experience', 'certifications', 'preferences']);

  const [profile, setProfile] = useState<CandidateProfile | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>(initialTab && validTabs.has(initialTab) ? initialTab : 'personal');
  const [showCompleted, setShowCompleted] = useState(false);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [parsedPreview, setParsedPreview] = useState<ParsedResumePreview | null>(null);
  const [newSkill, setNewSkill] = useState('');
  const [newCert, setNewCert] = useState('');
  const [newAchievement, setNewAchievement] = useState('');
  const [newLinkLabel, setNewLinkLabel] = useState('');
  const [newLinkUrl, setNewLinkUrl] = useState('');
  const [newRole, setNewRole] = useState('');
  const [newLocation, setNewLocation] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest<CandidateProfile>('/profile')
      .then(setProfile)
      .catch((e) => setError(e.message));
  }, []);

  const persistProfileUpdate = async (nextProfile: CandidateProfile, okMessage: string) => {
    setSaving(true);
    setError('');
    setMessage('');
    try {
      const updated = await apiRequest<CandidateProfile>('/profile', {
        method: 'PUT',
        body: JSON.stringify(nextProfile),
      });
      setProfile(updated);
      setMessage(okMessage);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Save failed');
    } finally {
      setSaving(false);
    }
  };

  const mergeCommaTokens = (existing: string[], pending: string): string[] => {
    const items = pending
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    if (items.length === 0) return existing;
    const seen = new Set(existing.map((x) => x.toLowerCase()));
    const next = [...existing];
    for (const item of items) {
      if (!seen.has(item.toLowerCase())) {
        next.push(item);
        seen.add(item.toLowerCase());
      }
    }
    return next;
  };

  const handleSave = async () => {
    if (!profile) return;
    let nextProfile: CandidateProfile = { ...profile };

    if (newSkill.trim()) {
      const existingSkillNames = new Set(nextProfile.skills.map((s) => s.name.toLowerCase()));
      const extraSkills = newSkill
        .split(',')
        .map((s) => s.trim())
        .filter((s) => s && !existingSkillNames.has(s.toLowerCase()))
        .map((name) => ({ name, proficiency: 'Intermediate', verified: true }));
      if (extraSkills.length > 0) {
        nextProfile = { ...nextProfile, skills: [...nextProfile.skills, ...extraSkills] };
      }
      setNewSkill('');
    }
    if (newCert.trim()) {
      nextProfile = { ...nextProfile, certifications: mergeCommaTokens(nextProfile.certifications, newCert) };
      setNewCert('');
    }
    if (newAchievement.trim()) {
      nextProfile = { ...nextProfile, achievements: mergeCommaTokens(nextProfile.achievements, newAchievement) };
      setNewAchievement('');
    }
    if (newRole.trim()) {
      nextProfile = { ...nextProfile, preferred_roles: mergeCommaTokens(nextProfile.preferred_roles, newRole) };
      setNewRole('');
    }
    if (newLocation.trim()) {
      nextProfile = {
        ...nextProfile,
        preferred_locations: mergeCommaTokens(nextProfile.preferred_locations, newLocation),
      };
      setNewLocation('');
    }
    if (newLinkLabel.trim() && newLinkUrl.trim()) {
      nextProfile = {
        ...nextProfile,
        other_links: [
          ...(nextProfile.other_links || []),
          { label: newLinkLabel.trim(), url: newLinkUrl.trim() },
        ],
      };
      setNewLinkLabel('');
      setNewLinkUrl('');
    }

    setProfile(nextProfile);
    await persistProfileUpdate(nextProfile, 'Profile saved & verified! AI job match scores refreshed.');
  };

  const handleResetProfile = async () => {
    if (!window.confirm('Clear all saved profile details, uploaded resume info, generated resumes, and tracked applications for this account?')) {
      return;
    }
    setSaving(true);
    setError('');
    setMessage('');
    try {
      const reset = await apiRequest<CandidateProfile>('/profile/reset', { method: 'DELETE' });
      setProfile(reset);
      setParsedPreview(null);
      setNewSkill('');
      setNewCert('');
      setNewAchievement('');
      setNewLinkLabel('');
      setNewLinkUrl('');
      setNewRole('');
      setNewLocation('');
      setMessage('All previous profile, resume, and application data cleared cleanly.');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to reset profile data');
    } finally {
      setSaving(false);
    }
  };

  const handleUploadResume = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError('');
    setMessage('');
    try {
      const formData = new FormData();
      formData.append('file', file);
      const parsed = await apiRequest<ParsedResumePreview>('/profile/upload-resume', {
        method: 'POST',
        body: formData,
      });
      setParsedPreview(parsed);
      setMessage(`Extracted details from ${parsed.filename}. Verify and apply them below.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Resume parsing failed');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const applyParsedToProfile = async () => {
    if (!profile || !parsedPreview) return;
    const existingSkills = new Set(profile.skills.map((s) => s.name.toLowerCase()));
    const mergedSkills = [...profile.skills];
    for (const sk of parsedPreview.skills) {
      if (!existingSkills.has(sk.toLowerCase())) {
        mergedSkills.push({ name: sk, proficiency: 'Intermediate', verified: true });
      }
    }

    const mergedOtherLinks = [...(profile.other_links || [])];
    const seenUrls = new Set(
      mergedOtherLinks.map((l) => l.url.trim().replace(/\/+$/, '').toLowerCase()).filter(Boolean),
    );
    for (const item of parsedPreview.extracted_other_links || []) {
      const norm = item.url.trim().replace(/\/+$/, '').toLowerCase();
      if (norm && !seenUrls.has(norm)) {
        mergedOtherLinks.push(item);
        seenUrls.add(norm);
      }
    }

    const nextProfile: CandidateProfile = {
      ...profile,
      full_name: parsedPreview.extracted_name || profile.full_name,
      email: parsedPreview.extracted_email || profile.email,
      phone: parsedPreview.extracted_phone || profile.phone,
      location: parsedPreview.extracted_location || profile.location,
      headline: parsedPreview.extracted_headline || profile.headline,
      summary: parsedPreview.extracted_summary || profile.summary,
      linkedin_url: parsedPreview.extracted_linkedin || profile.linkedin_url || '',
      github_url: parsedPreview.extracted_github || profile.github_url || '',
      portfolio_url: parsedPreview.extracted_portfolio || profile.portfolio_url || '',
      other_links: mergedOtherLinks,
      education: parsedPreview.education.length ? parsedPreview.education : profile.education,
      skills: mergedSkills,
      projects: parsedPreview.projects.length ? parsedPreview.projects : profile.projects,
      experiences: parsedPreview.experiences.length ? parsedPreview.experiences : profile.experiences,
      certifications: parsedPreview.certifications.length
        ? Array.from(new Set([...profile.certifications, ...parsedPreview.certifications]))
        : profile.certifications,
      achievements: parsedPreview.achievements.length
        ? Array.from(new Set([...profile.achievements, ...parsedPreview.achievements]))
        : profile.achievements,
      resume_filename: parsedPreview.filename,
    };

    setProfile(nextProfile);
    setParsedPreview(null);
    setSaving(true);
    setError('');
    setMessage('');
    try {
      const saved = await apiRequest<CandidateProfile>('/profile', {
        method: 'PUT',
        body: JSON.stringify(nextProfile),
      });
      setProfile(saved);
      setMessage('Extracted details & links applied and saved across Profile, Settings, and Resume Studio!');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Applied to form, but auto-save failed — click Save Verified Profile.');
    } finally {
      setSaving(false);
    }
  };

  if (!profile) {
    return <div className="p-8 text-slate-500">Loading candidate profile...</div>;
  }

  const liveChecklist = computeLiveChecklist(profile);
  const completedCount = liveChecklist.filter((i) => i.completed).length;
  const livePercent = Math.round((completedCount / liveChecklist.length) * 100);
  const missingItems = liveChecklist.filter((i) => !i.completed);
  const completedItems = liveChecklist.filter((i) => i.completed);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-obsidian-900">Candidate Profile & Resume Parser</h1>
          <p className="text-sm text-obsidian-600">
            Upload a PDF/DOCX resume for automatic extraction, then verify and edit your details.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="text-right">
            <div className="text-xs text-obsidian-600">Profile Completion</div>
            <div className="text-sm font-bold text-oak-700 tabular-nums">{livePercent}%</div>
          </div>
          <button
            type="button"
            onClick={handleResetProfile}
            disabled={saving}
            title="Clear all saved profile, resume, and application data"
            className="inline-flex items-center gap-1.5 rounded-xl bg-cream-50 hover:bg-rose-50 text-obsidian-800 hover:text-rose-700 border border-cream-300 text-xs font-semibold px-3.5 py-2.5 transition-colors disabled:opacity-50"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Clear Data
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 text-sm font-semibold px-4 py-2.5 border border-oak-400/25 shadow-sm"
          >
            <Save className="h-4 w-4 text-oak-400" />
            {saving ? 'Saving...' : 'Save Verified Profile'}
          </button>
        </div>
      </div>

      {/* Compact Profile Readiness Strip */}
      <div className="bg-cream-50 rounded-xl border border-cream-200 px-4 py-3.5 space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div className="flex items-center gap-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-oak-700">
              Profile Readiness
            </span>
            <span className="text-xs font-bold text-obsidian-900 tabular-nums">
              {completedCount}/{liveChecklist.length} verified ({livePercent}%)
            </span>
            {missingItems.length > 0 && (
              <span className="text-xs text-obsidian-600">
                · {missingItems.length} remaining (+{100 - livePercent}%)
              </span>
            )}
          </div>
          <div className="flex items-center gap-3">
            {livePercent !== profile.completion_percent && (
              <span className="text-[11px] font-medium text-oak-800 bg-oak-100 border border-oak-300 px-2 py-0.5 rounded">
                Unsaved changes
              </span>
            )}
            <button
              type="button"
              onClick={() => setShowCompleted(!showCompleted)}
              className="inline-flex items-center gap-1 text-xs font-medium text-obsidian-600 hover:text-obsidian-900"
            >
              {showCompleted ? 'Hide checklist' : 'View checklist'}
              {showCompleted ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
            </button>
          </div>
        </div>

        {/* Clean 10-step segmented bar */}
        <div className="grid grid-cols-10 gap-1" aria-label={`Profile ${livePercent}% complete`}>
          {liveChecklist.map((item) => (
            <button
              key={item.key}
              type="button"
              onClick={() => setActiveTab(item.tab)}
              title={`${item.label}: ${item.completed ? 'Complete' : 'Missing (+10%)'}`}
              className={`h-1.5 rounded-sm transition-colors ${
                item.completed ? 'bg-obsidian-900 hover:bg-oak-600' : 'bg-cream-200 hover:bg-oak-200'
              }`}
            />
          ))}
        </div>

        {missingItems.length > 0 && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2 pt-1">
            {missingItems.map((item) => (
              <button
                key={item.key}
                type="button"
                onClick={() => setActiveTab(item.tab)}
                className="text-left rounded-lg border border-oak-200 bg-oak-50 hover:bg-oak-100 px-3 py-2 flex items-center justify-between gap-2 transition-colors"
              >
                <div className="min-w-0">
                  <div className="text-xs font-semibold text-obsidian-900 flex items-center gap-1.5 truncate">
                    <Circle className="h-3 w-3 text-oak-600 shrink-0" />
                    <span className="truncate">{item.label}</span>
                  </div>
                  <div className="text-[11px] text-obsidian-600 truncate mt-0.5">{item.hint}</div>
                </div>
                <span className="text-[11px] font-semibold text-oak-800 shrink-0 inline-flex items-center gap-1">
                  +{item.weight}% <ArrowRight className="h-3 w-3" />
                </span>
              </button>
            ))}
          </div>
        )}

        {showCompleted && completedItems.length > 0 && (
          <div className="flex flex-wrap gap-1.5 pt-2 border-t border-cream-200">
            {completedItems.map((item) => (
              <button
                key={item.key}
                type="button"
                onClick={() => setActiveTab(item.tab)}
                className="inline-flex items-center gap-1 rounded-md bg-oak-100 hover:bg-oak-200 text-obsidian-800 px-2 py-1 text-[11px] font-medium"
              >
                <Check className="h-3 w-3 text-oak-700" />
                {item.label}
              </button>
            ))}
          </div>
        )}
      </div>

      {message && (
        <div className="rounded-xl bg-obsidian-900 text-oak-200 px-4 py-2.5 text-xs font-medium flex items-center justify-between gap-3 border border-oak-400/25">
          <div className="flex items-center gap-2">
            <Check className="h-3.5 w-3.5 text-oak-400 shrink-0" />
            <span>{message}</span>
          </div>
          <button type="button" onClick={() => setMessage('')} className="text-oak-300 hover:text-white">
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}
      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 text-rose-700 px-4 py-2.5 text-xs font-medium flex items-center justify-between gap-3">
          <span>{error}</span>
          <button type="button" onClick={() => setError('')} className="text-rose-400 hover:text-rose-700">
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* Resume Upload Card */}
      <div className="bg-cream-50 rounded-2xl border border-cream-200 p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="font-semibold text-obsidian-900 flex items-center gap-2">
            <FileUp className="h-4 w-4 text-oak-600" />
            Upload Resume (PDF or DOCX)
          </h2>
          <p className="text-xs text-obsidian-600 mt-1">
            Extracts education, CGPA, technical skills, projects, and contact info. Last file:{' '}
            <span className="font-medium text-obsidian-900">{profile.resume_filename || 'None uploaded'}</span>
          </p>
        </div>
        <label className="cursor-pointer inline-flex items-center gap-2 rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 text-sm font-semibold px-4 py-2.5 border border-oak-400/25">
          <FileUp className="h-4 w-4 text-oak-400" />
          {uploading ? 'Parsing...' : 'Upload & Parse Resume'}
          <input type="file" accept=".pdf,.docx,.txt" onChange={handleUploadResume} className="hidden" />
        </label>
      </div>

      {/* Parsed Verification Panel */}
      {parsedPreview && (
        <div className="bg-oak-100 border border-oak-300 rounded-2xl p-5 space-y-3">
          {parsedPreview.extracted_email &&
            user?.email &&
            parsedPreview.extracted_email.trim().toLowerCase() !== user.email.trim().toLowerCase() && (
              <div className="rounded-xl bg-amber-50 border border-amber-300 p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs text-amber-900">
                <div className="flex items-start gap-2">
                  <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
                  <span>
                    <strong>Different person detected:</strong> Resume email is{' '}
                    <strong>{parsedPreview.extracted_email}</strong>, while this workspace is signed in as{' '}
                    <strong>{user.email}</strong>. Create a separate account so your data does not mix.
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    logout();
                    navigate('/auth?mode=register');
                  }}
                  className="shrink-0 inline-flex items-center gap-1.5 rounded-lg bg-obsidian-900 text-oak-200 px-3 py-1.5 font-semibold"
                >
                  <UserPlus className="h-3.5 w-3.5 text-oak-400" /> Switch / Create Account
                </button>
              </div>
            )}
          <div className="flex items-center justify-between">
            <div className="font-bold text-obsidian-900 flex items-center gap-2">
              <FileText className="h-4 w-4 text-oak-700" />
              Verify Extracted Resume Data ({parsedPreview.filename})
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => setParsedPreview(null)}
                className="px-3 py-1.5 rounded-lg text-xs font-semibold text-obsidian-700 bg-white border border-cream-300"
              >
                Dismiss
              </button>
              <button
                onClick={applyParsedToProfile}
                disabled={saving}
                className="px-3.5 py-1.5 rounded-lg text-xs font-semibold text-oak-200 bg-obsidian-900 hover:bg-obsidian-800 disabled:opacity-50"
              >
                {saving ? 'Applying & Saving...' : 'Apply & Save to Profile'}
              </button>
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs bg-white p-3.5 rounded-xl border border-brand-100">
            <div>
              <span className="text-slate-500">Detected Name:</span>{' '}
              <strong>{parsedPreview.extracted_name || '—'}</strong>
            </div>
            <div>
              <span className="text-slate-500">Email:</span>{' '}
              <strong>{parsedPreview.extracted_email || '—'}</strong>
            </div>
            <div>
              <span className="text-slate-500">Phone:</span>{' '}
              <strong>{parsedPreview.extracted_phone || '—'}</strong>
            </div>
            <div>
              <span className="text-slate-500">Location:</span>{' '}
              <strong>{parsedPreview.extracted_location || '—'}</strong>
            </div>
          </div>
          {parsedPreview.extracted_summary && (
            <div className="text-xs bg-white p-3 rounded-xl border border-brand-100">
              <span className="font-semibold text-slate-700">Extracted Summary: </span>
              <span className="text-slate-600">{parsedPreview.extracted_summary}</span>
            </div>
          )}
          <div className="text-xs">
            <span className="font-semibold text-slate-700">Extracted Skills ({parsedPreview.skills.length}): </span>
            {parsedPreview.skills.join(', ') || 'None detected'}
          </div>
          <div className="text-xs text-slate-600">
            <strong>Projects:</strong> {parsedPreview.projects.length} ·{' '}
            <strong>Certifications:</strong> {parsedPreview.certifications.length} ·{' '}
            <strong>Activities:</strong> {parsedPreview.achievements.length}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-xs bg-white p-3 rounded-xl border border-oak-200">
            <div className="truncate">
              <span className="text-obsidian-500">LinkedIn:</span>{' '}
              <strong>{parsedPreview.extracted_linkedin || 'Not embedded in file'}</strong>
            </div>
            <div className="truncate">
              <span className="text-obsidian-500">GitHub:</span>{' '}
              <strong>{parsedPreview.extracted_github || 'Not embedded in file'}</strong>
            </div>
            <div className="truncate">
              <span className="text-obsidian-500">Portfolio:</span>{' '}
              <strong>{parsedPreview.extracted_portfolio || 'Not embedded in file'}</strong>
            </div>
          </div>
          {parsedPreview.extracted_other_links && parsedPreview.extracted_other_links.length > 0 && (
            <div className="text-xs text-obsidian-700">
              <strong>Other Links:</strong>{' '}
              {parsedPreview.extracted_other_links.map((l) => `${l.label} (${l.url})`).join(', ')}
            </div>
          )}
        </div>
      )}

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-cream-200 pb-2">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold transition-colors ${
              activeTab === tab.key
                ? 'bg-obsidian-900 text-oak-200'
                : 'bg-cream-50 border border-cream-200 text-obsidian-700 hover:bg-oak-50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="bg-cream-50 rounded-2xl border border-cream-200 p-6">
        {activeTab === 'personal' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Full Name</label>
              <input
                autoComplete="off"
                placeholder="Enter full name"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
                value={profile.full_name}
                onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Email</label>
              <input
                autoComplete="off"
                placeholder="Enter email address"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
                value={profile.email}
                onChange={(e) => setProfile({ ...profile, email: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Phone</label>
              <input
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                value={profile.phone}
                onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Location</label>
              <input
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                value={profile.location}
                onChange={(e) => setProfile({ ...profile, location: e.target.value })}
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs font-semibold text-slate-600 mb-1">Headline</label>
              <input
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                value={profile.headline}
                onChange={(e) => setProfile({ ...profile, headline: e.target.value })}
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs font-semibold text-obsidian-700 mb-1">Professional Summary</label>
              <textarea
                rows={3}
                className="w-full rounded-xl border border-cream-300 bg-white px-3 py-2 text-sm"
                value={profile.summary}
                onChange={(e) => setProfile({ ...profile, summary: e.target.value })}
              />
            </div>

            <div className="md:col-span-2 border-t border-cream-200 pt-4 mt-1">
              <h3 className="text-xs font-bold uppercase tracking-wider text-oak-700 mb-3">
                Resume Links (LinkedIn, GitHub, Portfolio & Coding Profiles)
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-obsidian-700 mb-1">LinkedIn URL</label>
                  <input
                    placeholder="https://linkedin.com/in/username"
                    className="w-full rounded-xl border border-cream-300 bg-white px-3 py-2 text-sm"
                    value={profile.linkedin_url || ''}
                    onChange={(e) => setProfile({ ...profile, linkedin_url: e.target.value })}
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-obsidian-700 mb-1">GitHub URL</label>
                  <input
                    placeholder="https://github.com/username"
                    className="w-full rounded-xl border border-cream-300 bg-white px-3 py-2 text-sm"
                    value={profile.github_url || ''}
                    onChange={(e) => setProfile({ ...profile, github_url: e.target.value })}
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-obsidian-700 mb-1">Portfolio / Website</label>
                  <input
                    placeholder="https://yourportfolio.dev"
                    className="w-full rounded-xl border border-cream-300 bg-white px-3 py-2 text-sm"
                    value={profile.portfolio_url || ''}
                    onChange={(e) => setProfile({ ...profile, portfolio_url: e.target.value })}
                  />
                </div>
              </div>

              <div className="mt-3 space-y-2">
                <label className="block text-xs font-semibold text-obsidian-700">
                  Additional Links (LeetCode, Kaggle, HackerRank, Medium, etc.)
                </label>
                <div className="flex flex-col sm:flex-row gap-2">
                  <input
                    placeholder="Label (e.g., LeetCode)"
                    className="sm:w-44 rounded-xl border border-cream-300 bg-white px-3 py-2 text-sm"
                    value={newLinkLabel}
                    onChange={(e) => setNewLinkLabel(e.target.value)}
                  />
                  <input
                    placeholder="https://leetcode.com/u/username"
                    className="flex-1 rounded-xl border border-cream-300 bg-white px-3 py-2 text-sm"
                    value={newLinkUrl}
                    onChange={(e) => setNewLinkUrl(e.target.value)}
                  />
                  <button
                    type="button"
                    onClick={() => {
                      if (!newLinkLabel.trim() || !newLinkUrl.trim()) return;
                      setProfile({
                        ...profile,
                        other_links: [
                          ...(profile.other_links || []),
                          { label: newLinkLabel.trim(), url: newLinkUrl.trim() },
                        ],
                      });
                      setNewLinkLabel('');
                      setNewLinkUrl('');
                    }}
                    className="rounded-xl bg-obsidian-900 text-oak-200 px-4 py-2 text-sm font-semibold shrink-0"
                  >
                    Add Link
                  </button>
                </div>
                {(profile.other_links || []).length > 0 && (
                  <div className="flex flex-wrap gap-2 pt-1">
                    {(profile.other_links || []).map((lnk, idx) => (
                      <span
                        key={idx}
                        className="inline-flex items-center gap-2 rounded-lg bg-oak-100 border border-oak-300 text-obsidian-900 px-3 py-1 text-xs font-medium"
                      >
                        <strong>{lnk.label}:</strong> {lnk.url}
                        <button
                          type="button"
                          onClick={() =>
                            setProfile({
                              ...profile,
                              other_links: (profile.other_links || []).filter((_, i) => i !== idx),
                            })
                          }
                          className="text-oak-700 hover:text-rose-600 font-bold"
                        >
                          ×
                        </button>
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'education' && (
          <div className="space-y-4">
            {profile.education.map((edu, idx) => (
              <div key={idx} className="grid grid-cols-1 md:grid-cols-3 gap-3 p-4 rounded-xl bg-slate-50 border border-slate-200">
                <input
                  placeholder="Institution"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  value={edu.institution}
                  onChange={(e) => {
                    const next = [...profile.education];
                    next[idx] = { ...edu, institution: e.target.value };
                    setProfile({ ...profile, education: next });
                  }}
                />
                <input
                  placeholder="Degree (e.g. B.Tech)"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  value={edu.degree}
                  onChange={(e) => {
                    const next = [...profile.education];
                    next[idx] = { ...edu, degree: e.target.value };
                    setProfile({ ...profile, education: next });
                  }}
                />
                <input
                  placeholder="Field of Study"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  value={edu.field_of_study}
                  onChange={(e) => {
                    const next = [...profile.education];
                    next[idx] = { ...edu, field_of_study: e.target.value };
                    setProfile({ ...profile, education: next });
                  }}
                />
                <input
                  placeholder="Start Year"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  value={edu.start_year}
                  onChange={(e) => {
                    const next = [...profile.education];
                    next[idx] = { ...edu, start_year: e.target.value };
                    setProfile({ ...profile, education: next });
                  }}
                />
                <input
                  placeholder="End Year"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  value={edu.end_year}
                  onChange={(e) => {
                    const next = [...profile.education];
                    next[idx] = { ...edu, end_year: e.target.value };
                    setProfile({ ...profile, education: next });
                  }}
                />
                <div className="flex gap-2">
                  <input
                    type="number"
                    step="0.1"
                    placeholder="CGPA"
                    className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                    value={edu.cgpa ?? ''}
                    onChange={(e) => {
                      const next = [...profile.education];
                      next[idx] = { ...edu, cgpa: e.target.value ? parseFloat(e.target.value) : null };
                      setProfile({ ...profile, education: next });
                    }}
                  />
                  <button
                    type="button"
                    onClick={() =>
                      setProfile({ ...profile, education: profile.education.filter((_, i) => i !== idx) })
                    }
                    className="p-2 text-rose-600 hover:bg-rose-50 rounded-lg"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}
            <button
              type="button"
              onClick={() =>
                setProfile({
                  ...profile,
                  education: [
                    ...profile.education,
                    { institution: '', degree: 'B.Tech', field_of_study: 'Computer Science', start_year: '2023', end_year: '2027', cgpa: 8.0 },
                  ],
                })
              }
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-brand-600 hover:text-brand-700"
            >
              <Plus className="h-4 w-4" /> Add Education
            </button>
          </div>
        )}

        {activeTab === 'skills' && (
          <div className="space-y-4">
            <div className="flex gap-2">
              <input
                placeholder="Add verified technical skill (e.g., Python, Power BI, React)"
                className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
                value={newSkill}
                onChange={(e) => setNewSkill(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && newSkill.trim()) {
                    e.preventDefault();
                    setProfile({
                      ...profile,
                      skills: [...profile.skills, { name: newSkill.trim(), proficiency: 'Intermediate', verified: true }],
                    });
                    setNewSkill('');
                  }
                }}
              />
              <button
                type="button"
                onClick={() => {
                  if (!newSkill.trim()) return;
                  setProfile({
                    ...profile,
                    skills: [...profile.skills, { name: newSkill.trim(), proficiency: 'Intermediate', verified: true }],
                  });
                  setNewSkill('');
                }}
                className="rounded-xl bg-obsidian-900 text-oak-200 px-4 py-2 text-sm font-semibold"
              >
                Add Skill
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              {profile.skills.map((sk, idx) => (
                <span
                  key={`${sk.name}-${idx}`}
                  className="inline-flex items-center gap-2 rounded-full bg-oak-100 border border-oak-300 text-obsidian-900 px-3 py-1.5 text-xs font-semibold"
                >
                  {sk.name}
                  <button
                    type="button"
                    onClick={() => setProfile({ ...profile, skills: profile.skills.filter((_, i) => i !== idx) })}
                    className="text-oak-700 hover:text-rose-600"
                  >
                    ×
                  </button>
                </span>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'projects' && (
          <div className="space-y-4">
            {profile.projects.map((proj, idx) => (
              <div key={idx} className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2.5">
                <div className="flex gap-2">
                  <input
                    placeholder="Project Title"
                    className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white font-medium"
                    value={proj.title}
                    onChange={(e) => {
                      const next = [...profile.projects];
                      next[idx] = { ...proj, title: e.target.value };
                      setProfile({ ...profile, projects: next });
                    }}
                  />
                  <button
                    type="button"
                    onClick={() => setProfile({ ...profile, projects: profile.projects.filter((_, i) => i !== idx) })}
                    className="p-2 text-rose-600 hover:bg-rose-50 rounded-lg"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
                <textarea
                  rows={2}
                  placeholder="Description & measurable outcome"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  value={proj.description}
                  onChange={(e) => {
                    const next = [...profile.projects];
                    next[idx] = { ...proj, description: e.target.value };
                    setProfile({ ...profile, projects: next });
                  }}
                />
                <input
                  placeholder="Tech Stack (comma separated, e.g. Python, Pandas, SQL)"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  value={proj.tech_stack.join(', ')}
                  onChange={(e) => {
                    const next = [...profile.projects];
                    next[idx] = {
                      ...proj,
                      tech_stack: e.target.value.split(',').map((t) => t.trim()).filter(Boolean),
                    };
                    setProfile({ ...profile, projects: next });
                  }}
                />
              </div>
            ))}
            <button
              type="button"
              onClick={() =>
                setProfile({
                  ...profile,
                  projects: [...profile.projects, { title: '', description: '', tech_stack: [], url: '', highlights: [] }],
                })
              }
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-brand-600"
            >
              <Plus className="h-4 w-4" /> Add Project
            </button>
          </div>
        )}

        {activeTab === 'experience' && (
          <div className="space-y-4">
            {profile.experiences.map((exp, idx) => (
              <div key={idx} className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2.5">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                  <input
                    placeholder="Role / Title"
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                    value={exp.role}
                    onChange={(e) => {
                      const next = [...profile.experiences];
                      next[idx] = { ...exp, role: e.target.value };
                      setProfile({ ...profile, experiences: next });
                    }}
                  />
                  <input
                    placeholder="Company / Organization"
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                    value={exp.company}
                    onChange={(e) => {
                      const next = [...profile.experiences];
                      next[idx] = { ...exp, company: e.target.value };
                      setProfile({ ...profile, experiences: next });
                    }}
                  />
                  <div className="flex gap-2">
                    <input
                      placeholder="Start - End"
                      className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                      value={`${exp.start_date}${exp.end_date ? ` - ${exp.end_date}` : ''}`}
                      onChange={(e) => {
                        const [s, en] = e.target.value.split('-').map((x) => x.trim());
                        const next = [...profile.experiences];
                        next[idx] = { ...exp, start_date: s || '', end_date: en || '' };
                        setProfile({ ...profile, experiences: next });
                      }}
                    />
                    <button
                      type="button"
                      onClick={() =>
                        setProfile({ ...profile, experiences: profile.experiences.filter((_, i) => i !== idx) })
                      }
                      className="p-2 text-rose-600 hover:bg-rose-50 rounded-lg"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
                <textarea
                  rows={2}
                  placeholder="What did you build or achieve?"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                  value={exp.description}
                  onChange={(e) => {
                    const next = [...profile.experiences];
                    next[idx] = { ...exp, description: e.target.value };
                    setProfile({ ...profile, experiences: next });
                  }}
                />
              </div>
            ))}
            <button
              type="button"
              onClick={() =>
                setProfile({
                  ...profile,
                  experiences: [
                    ...profile.experiences,
                    { company: '', role: 'Software / Data Intern', location: 'Remote', start_date: '', end_date: '', is_internship: true, description: '', highlights: [] },
                  ],
                })
              }
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-brand-600"
            >
              <Plus className="h-4 w-4" /> Add Work / Internship Experience
            </button>
          </div>
        )}

        {activeTab === 'certifications' && (
          <div className="space-y-6">
            <div className="space-y-3">
              <h3 className="text-sm font-bold text-slate-900">Certifications</h3>
              <div className="flex gap-2">
                <input
                  placeholder="Add certification"
                  className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
                  value={newCert}
                  onChange={(e) => setNewCert(e.target.value)}
                />
                <button
                  type="button"
                  onClick={() => {
                    if (!newCert.trim()) return;
                    setProfile({ ...profile, certifications: [...profile.certifications, newCert.trim()] });
                    setNewCert('');
                  }}
                  className="rounded-xl bg-slate-900 text-white px-4 py-2 text-sm font-semibold"
                >
                  Add
                </button>
              </div>
              <ul className="space-y-2">
                {profile.certifications.map((cert, idx) => (
                  <li key={idx} className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2.5 text-sm">
                    <span>{cert}</span>
                    <button
                      type="button"
                      onClick={() =>
                        setProfile({ ...profile, certifications: profile.certifications.filter((_, i) => i !== idx) })
                      }
                      className="text-rose-600 text-xs font-semibold"
                    >
                      Remove
                    </button>
                  </li>
                ))}
              </ul>
            </div>

            <div className="space-y-3 border-t border-slate-200 pt-5">
              <h3 className="text-sm font-bold text-slate-900">Achievements & Extra-Curricular Activities</h3>
              <div className="flex gap-2">
                <input
                  placeholder="Add achievement or leadership activity"
                  className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
                  value={newAchievement}
                  onChange={(e) => setNewAchievement(e.target.value)}
                />
                <button
                  type="button"
                  onClick={() => {
                    if (!newAchievement.trim()) return;
                    setProfile({ ...profile, achievements: [...profile.achievements, newAchievement.trim()] });
                    setNewAchievement('');
                  }}
                  className="rounded-xl bg-slate-900 text-white px-4 py-2 text-sm font-semibold"
                >
                  Add
                </button>
              </div>
              <ul className="space-y-2">
                {profile.achievements.map((ach, idx) => (
                  <li key={idx} className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2.5 text-sm">
                    <span>{ach}</span>
                    <button
                      type="button"
                      onClick={() =>
                        setProfile({ ...profile, achievements: profile.achievements.filter((_, i) => i !== idx) })
                      }
                      className="text-rose-600 text-xs font-semibold"
                    >
                      Remove
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}

        {activeTab === 'preferences' && (
          <div className="space-y-5">
            <div>
              <label className="block text-xs font-semibold text-obsidian-700 mb-1">Work Mode Preference</label>
              <select
                className="rounded-xl border border-cream-300 px-3 py-2 text-sm bg-white text-obsidian-900"
                value={profile.work_mode_preference || 'Any'}
                onChange={(e) => {
                  const nextProfile = { ...profile, work_mode_preference: e.target.value };
                  setProfile(nextProfile);
                  persistProfileUpdate(nextProfile, 'Work mode preference updated.');
                }}
              >
                <option value="Any">Any (Remote / Hybrid / Onsite)</option>
                <option value="Remote">Remote</option>
                <option value="Hybrid">Hybrid</option>
                <option value="Onsite">Onsite</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-obsidian-700 mb-1">Preferred Job Roles</label>
              <div className="flex gap-2 mb-2">
                <input
                  placeholder="e.g., Data Analyst Intern"
                  className="flex-1 rounded-xl border border-cream-300 bg-white px-3 py-2 text-sm"
                  value={newRole}
                  onChange={(e) => setNewRole(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && newRole.trim()) {
                      e.preventDefault();
                      const nextRoles = mergeCommaTokens(profile.preferred_roles, newRole);
                      const nextProfile = { ...profile, preferred_roles: nextRoles };
                      setProfile(nextProfile);
                      setNewRole('');
                      persistProfileUpdate(nextProfile, 'Preferred job role saved.');
                    }
                  }}
                />
                <button
                  type="button"
                  onClick={() => {
                    if (!newRole.trim()) return;
                    const nextRoles = mergeCommaTokens(profile.preferred_roles, newRole);
                    const nextProfile = { ...profile, preferred_roles: nextRoles };
                    setProfile(nextProfile);
                    setNewRole('');
                    persistProfileUpdate(nextProfile, 'Preferred job role saved.');
                  }}
                  className="rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 px-4 py-2 text-sm font-semibold"
                >
                  Add
                </button>
              </div>
              <div className="flex flex-wrap gap-2">
                {profile.preferred_roles.map((r, i) => (
                  <span key={i} className="inline-flex items-center gap-1.5 rounded-full bg-oak-100 border border-oak-300 text-obsidian-900 px-3 py-1 text-xs font-medium">
                    {r}
                    <button
                      type="button"
                      onClick={() => {
                        const nextProfile = {
                          ...profile,
                          preferred_roles: profile.preferred_roles.filter((_, idx) => idx !== i),
                        };
                        setProfile(nextProfile);
                        persistProfileUpdate(nextProfile, 'Preferred job roles updated.');
                      }}
                    >
                      ×
                    </button>
                  </span>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-obsidian-700 mb-1">Preferred Locations</label>
              <div className="flex gap-2 mb-2">
                <input
                  placeholder="e.g., Indore, Remote"
                  className="flex-1 rounded-xl border border-cream-300 bg-white px-3 py-2 text-sm"
                  value={newLocation}
                  onChange={(e) => setNewLocation(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && newLocation.trim()) {
                      e.preventDefault();
                      const nextLocs = mergeCommaTokens(profile.preferred_locations, newLocation);
                      const nextProfile = { ...profile, preferred_locations: nextLocs };
                      setProfile(nextProfile);
                      setNewLocation('');
                      persistProfileUpdate(nextProfile, 'Preferred location saved.');
                    }
                  }}
                />
                <button
                  type="button"
                  onClick={() => {
                    if (!newLocation.trim()) return;
                    const nextLocs = mergeCommaTokens(profile.preferred_locations, newLocation);
                    const nextProfile = { ...profile, preferred_locations: nextLocs };
                    setProfile(nextProfile);
                    setNewLocation('');
                    persistProfileUpdate(nextProfile, 'Preferred location saved.');
                  }}
                  className="rounded-xl bg-obsidian-900 hover:bg-obsidian-800 text-oak-200 px-4 py-2 text-sm font-semibold"
                >
                  Add
                </button>
              </div>
              <div className="flex flex-wrap gap-2">
                {profile.preferred_locations.map((loc, i) => (
                  <span key={i} className="inline-flex items-center gap-1.5 rounded-full bg-oak-100 border border-oak-300 text-obsidian-900 px-3 py-1 text-xs font-medium">
                    {loc}
                    <button
                      type="button"
                      onClick={() => {
                        const nextProfile = {
                          ...profile,
                          preferred_locations: profile.preferred_locations.filter((_, idx) => idx !== i),
                        };
                        setProfile(nextProfile);
                        persistProfileUpdate(nextProfile, 'Preferred locations updated.');
                      }}
                    >
                      ×
                    </button>
                  </span>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
