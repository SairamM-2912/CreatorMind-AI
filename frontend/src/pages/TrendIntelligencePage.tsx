import { useState } from 'react';
import { ExternalLink, Flame, Sparkles } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { ErrorBanner, LoadingCard } from '../components/Feedback';

interface TrendOpportunity {
  trend_title: string;
  source_name: string;
  source_url: string;
  observed_at: string;
  category: string;
  relevance_score: number;
  saturation_level: string;
  confidence_level: string;
  reasoning: string;
  suggested_topics: string[];
  suggested_titles: string[];
  suggested_hooks: string[];
}

export function TrendIntelligencePage() {
  const { mode } = useAuth();
  const [region, setRegion] = useState('US');
  const [customFocus, setCustomFocus] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [opportunities, setOpportunities] = useState<TrendOpportunity[]>([]);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<{ opportunities: TrendOpportunity[] }>('/api/modules/trends/analyze', {
        method: 'POST',
        body: JSON.stringify({ mode, region, custom_focus: customFocus }),
      });
      setOpportunities(res.opportunities);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to analyse trends');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleAnalyze} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
        <div className="flex items-center gap-2">
          <Flame className="h-5 w-5 text-indigo-400" />
          <div>
            <h2 className="text-sm font-semibold text-white">Trend-to-Opportunity AI</h2>
            <p className="text-xs text-zinc-400">
              Fetches live external feeds (Google Trends RSS & Hacker News) and scores opportunities against your Creator DNA.
            </p>
          </div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <select
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            className="rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          >
            <option value="US">United States (US)</option>
            <option value="IN">India (IN)</option>
            <option value="GB">United Kingdom (GB)</option>
            <option value="CA">Canada (CA)</option>
          </select>
          <input
            value={customFocus}
            onChange={(e) => setCustomFocus(e.target.value)}
            placeholder="Optional focus (e.g. AI agents, SaaS pricing)"
            className="sm:col-span-2 rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white disabled:opacity-50"
        >
          <Sparkles className="h-3.5 w-3.5" />
          <span>{loading ? 'Scanning Live Feeds...' : 'Discover Personalised Opportunities'}</span>
        </button>
      </form>

      {error && <ErrorBanner message={error} />}
      {loading && <LoadingCard label="Fetching external trends and matching against Creator DNA..." />}

      <div className="space-y-4">
        {opportunities.map((op, i) => (
          <div key={i} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-3">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <h3 className="text-base font-semibold text-white">{op.trend_title}</h3>
                <div className="flex flex-wrap items-center gap-2 text-[11px] text-zinc-400 mt-1">
                  <span>Source: {op.source_name}</span>
                  <span>·</span>
                  <span>Observed: {new Date(op.observed_at).toLocaleString()}</span>
                  {op.source_url && (
                    <a
                      href={op.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-indigo-400 hover:underline"
                    >
                      <span>Link</span>
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </div>
              </div>
              <div className="flex items-center gap-2 text-xs">
                <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300">
                  Relevance: {Math.round(op.relevance_score)}%
                </span>
                <span className="px-2 py-0.5 rounded bg-white/[0.05] text-zinc-300">
                  Confidence: {op.confidence_level}
                </span>
                <span className="px-2 py-0.5 rounded bg-white/[0.05] text-zinc-300">
                  Saturation: {op.saturation_level}
                </span>
              </div>
            </div>
            <p className="text-xs text-zinc-300 leading-relaxed">{op.reasoning}</p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t border-white/[0.06] text-xs">
              <div>
                <div className="text-zinc-400 font-medium mb-1">Suggested Titles</div>
                <ul className="list-disc list-inside space-y-1 text-zinc-200">
                  {op.suggested_titles.map((t, idx) => <li key={idx}>{t}</li>)}
                </ul>
              </div>
              <div>
                <div className="text-zinc-400 font-medium mb-1">Suggested Hooks</div>
                <ul className="list-disc list-inside space-y-1 text-zinc-200">
                  {op.suggested_hooks.map((h, idx) => <li key={idx}>{h}</li>)}
                </ul>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
