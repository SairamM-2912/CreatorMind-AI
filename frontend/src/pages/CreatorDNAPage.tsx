import { useEffect, useState } from 'react';
import { CheckCircle2, Dna, RefreshCw, Save, Search } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { EmptyCard, ErrorBanner, LoadingCard } from '../components/Feedback';
import type { CreatorDNAProfile } from '../types';

export function CreatorDNAPage() {
  const { mode } = useAuth();
  const [profile, setProfile] = useState<CreatorDNAProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Editable fields
  const [niche, setNiche] = useState('');
  const [language, setLanguage] = useState('');
  const [targetAudience, setTargetAudience] = useState('');
  const [contentFormat, setContentFormat] = useState('');
  const [summary, setSummary] = useState('');

  // Semantic memory search
  const [memQuery, setMemQuery] = useState('');
  const [memResults, setMemResults] = useState<Array<{ title: string; source_type: string; content_text: string }>>([]);

  const loadDNA = async () => {
    setLoading(true);
    setError(null);
    try {
      if (mode === 'demo') {
        const res = await apiRequest<{ creator_dna: CreatorDNAProfile }>('/api/demo/workspace');
        setProfile(res.creator_dna);
        syncForm(res.creator_dna);
      } else {
        const res = await apiRequest<{ has_dna: boolean; profile: CreatorDNAProfile | null }>('/api/creator-dna');
        setProfile(res.profile);
        if (res.profile) syncForm(res.profile);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load Creator DNA');
    } finally {
      setLoading(false);
    }
  };

  const syncForm = (p: CreatorDNAProfile) => {
    setNiche(p.niche || '');
    setLanguage(p.preferred_language || '');
    setTargetAudience(p.target_audience || '');
    setContentFormat(p.content_format || '');
    setSummary(p.summary || '');
  };

  useEffect(() => {
    loadDNA();
  }, [mode]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (mode === 'demo') return;
    setSaving(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await apiRequest<{ profile: CreatorDNAProfile }>('/api/creator-dna', {
        method: 'PUT',
        body: JSON.stringify({
          niche,
          preferred_language: language,
          target_audience: targetAudience,
          content_format: contentFormat,
          summary,
          is_approved: true,
        }),
      });
      setProfile(res.profile);
      setSuccessMsg('Creator DNA updated and approved.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save Creator DNA');
    } finally {
      setSaving(false);
    }
  };

  const handleRegenerate = async () => {
    if (mode === 'demo') return;
    setRegenerating(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await apiRequest<{ profile: CreatorDNAProfile }>('/api/creator-dna/generate', {
        method: 'POST',
      });
      setProfile(res.profile);
      syncForm(res.profile);
      setSuccessMsg('Creator DNA regenerated from your latest synchronised YouTube data.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate Creator DNA');
    } finally {
      setRegenerating(false);
    }
  };

  const handleMemorySearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!memQuery.trim() || mode === 'demo') return;
    try {
      const res = await apiRequest<{ results: Array<{ title: string; source_type: string; content_text: string }> }>(
        '/api/creator-dna/memory-search',
        { method: 'POST', body: JSON.stringify({ query: memQuery, limit: 5 }) }
      );
      setMemResults(res.results);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Memory search failed');
    }
  };

  if (loading) return <LoadingCard label="Loading Creator DNA..." />;

  if (!profile) {
    return (
      <div className="space-y-4">
        {error && <ErrorBanner message={error} />}
        <EmptyCard
          title="No Creator DNA Profile Yet"
          description="Connect and synchronise your YouTube channel first, then generate your Creator DNA profile."
          action={
            <button
              onClick={handleRegenerate}
              disabled={regenerating}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium text-white"
            >
              <Dna className="h-4 w-4" />
              <span>{regenerating ? 'Generating...' : 'Generate Creator DNA'}</span>
            </button>
          }
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {error && <ErrorBanner message={error} />}
      {successMsg && (
        <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/30 px-4 py-3 text-sm text-emerald-200 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          <span>{successMsg}</span>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <Dna className="h-5 w-5 text-indigo-400" />
          <h2 className="text-base font-semibold text-white">
            Creator DNA v{profile.version}
          </h2>
          {profile.is_approved && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/20">
              Approved
            </span>
          )}
        </div>
        {mode === 'real' && (
          <button
            onClick={handleRegenerate}
            disabled={regenerating}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-white/[0.06] hover:bg-white/[0.1] border border-white/[0.08] text-xs font-medium text-zinc-200"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${regenerating ? 'animate-spin' : ''}`} />
            <span>{regenerating ? 'Regenerating...' : 'Regenerate from Channel'}</span>
          </button>
        )}
      </div>

      {/* Editable Identity Form */}
      <form onSubmit={handleSave} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
        <h3 className="text-sm font-semibold text-white">Creative Identity & Preferences</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs text-zinc-400 mb-1">Content Niche</label>
            <input
              value={niche}
              onChange={(e) => setNiche(e.target.value)}
              disabled={mode === 'demo'}
              className="w-full rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-zinc-400 mb-1">Preferred Language</label>
            <input
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              disabled={mode === 'demo'}
              className="w-full rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-zinc-400 mb-1">Content Format</label>
            <input
              value={contentFormat}
              onChange={(e) => setContentFormat(e.target.value)}
              disabled={mode === 'demo'}
              className="w-full rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-zinc-400 mb-1">Typical Duration</label>
            <input
              value={profile.typical_video_duration}
              disabled
              className="w-full rounded-lg bg-[#0B0C10]/60 border border-white/[0.06] px-3 py-2 text-sm text-zinc-400"
            />
          </div>
        </div>
        <div>
          <label className="block text-xs text-zinc-400 mb-1">Target Audience</label>
          <textarea
            rows={2}
            value={targetAudience}
            onChange={(e) => setTargetAudience(e.target.value)}
            disabled={mode === 'demo'}
            className="w-full rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          />
        </div>
        <div>
          <label className="block text-xs text-zinc-400 mb-1">Identity Summary</label>
          <textarea
            rows={3}
            value={summary}
            onChange={(e) => setSummary(e.target.value)}
            disabled={mode === 'demo'}
            className="w-full rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          />
        </div>
        {mode === 'real' && (
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white"
          >
            <Save className="h-3.5 w-3.5" />
            <span>{saving ? 'Saving...' : 'Save & Approve Creator DNA'}</span>
          </button>
        )}
      </form>

      {/* Style & Patterns */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white">Communication Style</h3>
          <div className="space-y-2 text-xs">
            {Object.entries(profile.communication_style || {}).map(([k, v]) => (
              <div key={k} className="flex flex-col sm:flex-row sm:justify-between gap-1 py-1.5 border-b border-white/[0.05]">
                <span className="text-zinc-400 capitalize">{k.replace(/_/g, ' ')}</span>
                <span className="text-zinc-200 sm:text-right max-w-xs">{String(v)}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white">Content Patterns & Topics</h3>
          <div className="space-y-3 text-xs">
            <div>
              <div className="text-zinc-400 mb-1.5">Primary Topics</div>
              <div className="flex flex-wrap gap-1.5">
                {profile.primary_topics.map((t) => (
                  <span key={t} className="px-2 py-1 rounded bg-indigo-500/15 text-indigo-300 border border-indigo-500/20">
                    {t}
                  </span>
                ))}
              </div>
            </div>
            {Object.entries(profile.content_patterns || {}).map(([k, arr]) => (
              <div key={k}>
                <div className="text-zinc-400 capitalize mb-1">{k.replace(/_/g, ' ')}</div>
                <div className="text-zinc-200">{Array.isArray(arr) ? arr.join(' · ') : String(arr)}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Semantic Memory Search (Real Mode) */}
      {mode === 'real' && (
        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
          <h3 className="text-sm font-semibold text-white">Semantic Creator Memory Search</h3>
          <form onSubmit={handleMemorySearch} className="flex gap-2">
            <input
              value={memQuery}
              onChange={(e) => setMemQuery(e.target.value)}
              placeholder="Search your historical videos, transcripts, and DNA..."
              className="flex-1 rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
            />
            <button
              type="submit"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white"
            >
              <Search className="h-3.5 w-3.5" />
              <span>Search</span>
            </button>
          </form>
          {memResults.length > 0 && (
            <div className="space-y-2">
              {memResults.map((hit, idx) => (
                <div key={idx} className="rounded-lg bg-[#0B0C10] border border-white/[0.06] p-3 text-xs space-y-1">
                  <div className="font-medium text-indigo-300">
                    [{hit.source_type}] {hit.title}
                  </div>
                  <div className="text-zinc-400">{hit.content_text}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
