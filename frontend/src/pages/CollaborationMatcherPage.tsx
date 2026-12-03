import { useState } from 'react';
import { Bookmark, BookmarkCheck, Handshake } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { ErrorBanner, LoadingCard } from '../components/Feedback';

interface CollabMatch {
  id?: number;
  channel_id: string;
  title: string;
  thumbnail_url?: string | null;
  subscriber_count?: number | null;
  language?: string | null;
  topics: string[];
  compatibility_score: number;
  match_reasons: string[];
  suggested_collab_idea?: string;
  data_source: string;
  is_saved?: boolean;
}

export function CollaborationMatcherPage() {
  const { mode } = useAuth();
  const [nicheQuery, setNicheQuery] = useState('');
  const [language, setLanguage] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [matches, setMatches] = useState<CollabMatch[]>([]);
  const [note, setNote] = useState<string | null>(null);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<{ matches: CollabMatch[]; note?: string }>('/api/modules/collaborations/search', {
        method: 'POST',
        body: JSON.stringify({ mode, niche_query: nicheQuery, language }),
      });
      setMatches(res.matches);
      setNote(res.note || null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Collaboration search failed');
    } finally {
      setLoading(false);
    }
  };

  const toggleSave = async (idx: number, match: CollabMatch) => {
    if (!match.id || mode === 'demo') return;
    const nextSaved = !match.is_saved;
    try {
      await apiRequest(`/api/modules/collaborations/${match.id}`, {
        method: 'PUT',
        body: JSON.stringify({ is_saved: nextSaved, notes: '' }),
      });
      const copy = [...matches];
      copy[idx] = { ...copy[idx], is_saved: nextSaved };
      setMatches(copy);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update saved state');
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleSearch} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
        <div className="flex items-center gap-2">
          <Handshake className="h-5 w-5 text-indigo-400" />
          <div>
            <h2 className="text-sm font-semibold text-white">Creator Collaboration Matcher</h2>
            <p className="text-xs text-zinc-400">
              Discovers publicly available creator profiles by niche and scores compatibility against your Creator DNA.
            </p>
          </div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <input
            value={nicheQuery}
            onChange={(e) => setNicheQuery(e.target.value)}
            placeholder="Niche or topic (defaults to your Creator DNA niche)"
            className="sm:col-span-2 rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          />
          <input
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            placeholder="Language (optional)"
            className="rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white disabled:opacity-50"
        >
          {loading ? 'Searching Public Creators...' : 'Find Collaboration Matches'}
        </button>
      </form>

      {error && <ErrorBanner message={error} />}
      {loading && <LoadingCard label="Evaluating public creator compatibility..." />}
      {note && (
        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] px-4 py-3 text-xs text-zinc-400">
          {note}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {matches.map((m, idx) => (
          <div key={m.channel_id} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-3">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-3">
                {m.thumbnail_url && (
                  <img src={m.thumbnail_url} alt={m.title} className="h-11 w-11 rounded-full object-cover" />
                )}
                <div>
                  <h3 className="text-sm font-semibold text-white">{m.title}</h3>
                  <div className="text-[11px] text-zinc-400">
                    {m.subscriber_count != null ? `${m.subscriber_count.toLocaleString()} subscribers` : 'Subscribers hidden'} · {m.data_source}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300 text-xs font-semibold">
                  {Math.round(m.compatibility_score)}%
                </span>
                {m.id && mode === 'real' && (
                  <button
                    onClick={() => toggleSave(idx, m)}
                    className="p-1.5 rounded-lg bg-white/[0.05] hover:bg-white/[0.1] text-zinc-300"
                    title="Save collaborator"
                  >
                    {m.is_saved ? <BookmarkCheck className="h-4 w-4 text-emerald-400" /> : <Bookmark className="h-4 w-4" />}
                  </button>
                )}
              </div>
            </div>
            <ul className="list-disc list-inside text-xs text-zinc-300 space-y-1">
              {m.match_reasons.map((r, i) => <li key={i}>{r}</li>)}
            </ul>
            {m.suggested_collab_idea && (
              <div className="text-xs text-indigo-300 bg-indigo-500/10 rounded-lg p-2.5">
                <strong>Idea:</strong> {m.suggested_collab_idea}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
