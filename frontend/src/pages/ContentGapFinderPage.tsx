import { useState } from 'react';
import { Compass } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { ErrorBanner, LoadingCard } from '../components/Feedback';

interface GapResult {
  missing_categories: string[];
  uncovered_questions: string[];
  series_opportunities: string[];
  recommendations: Array<{
    topic_title: string;
    category: string;
    priority: string;
    why_recommended: string;
    evidence_source: string;
  }>;
}

export function ContentGapFinderPage() {
  const { mode } = useAuth();
  const [focusArea, setFocusArea] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<GapResult | null>(null);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<GapResult>('/api/modules/gaps/analyze', {
        method: 'POST',
        body: JSON.stringify({ mode, focus_area: focusArea }),
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Gap analysis failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleAnalyze} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
        <div className="flex items-center gap-2">
          <Compass className="h-5 w-5 text-indigo-400" />
          <div>
            <h2 className="text-sm font-semibold text-white">Content Gap Finder</h2>
            <p className="text-xs text-zinc-400">
              Compares your existing catalog, audience questions, and Creator DNA to uncover high-leverage gaps.
            </p>
          </div>
        </div>
        <div className="flex flex-col sm:flex-row gap-3">
          <input
            value={focusArea}
            onChange={(e) => setFocusArea(e.target.value)}
            placeholder="Optional focus area (e.g. beginner tutorials, deployment, pricing)"
            className="flex-1 rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          />
          <button
            type="submit"
            disabled={loading}
            className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white disabled:opacity-50"
          >
            {loading ? 'Finding Gaps...' : 'Find Content Gaps'}
          </button>
        </div>
      </form>

      {error && <ErrorBanner message={error} />}
      {loading && <LoadingCard label="Comparing catalog against audience demand..." />}

      {result && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-2">
              <div className="font-semibold text-white">Missing Categories</div>
              <ul className="list-disc list-inside space-y-1 text-zinc-300">
                {result.missing_categories.map((c, i) => <li key={i}>{c}</li>)}
              </ul>
            </div>
            <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-2">
              <div className="font-semibold text-white">Uncovered Questions</div>
              <ul className="list-disc list-inside space-y-1 text-zinc-300">
                {result.uncovered_questions.map((q, i) => <li key={i}>{q}</li>)}
              </ul>
            </div>
            <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-2">
              <div className="font-semibold text-white">Series Opportunities</div>
              <ul className="list-disc list-inside space-y-1 text-zinc-300">
                {result.series_opportunities.map((s, i) => <li key={i}>{s}</li>)}
              </ul>
            </div>
          </div>

          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-white">Prioritised Topic Recommendations</h3>
            {result.recommendations.map((rec, i) => (
              <div key={i} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-1.5 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-white">{rec.topic_title}</span>
                  <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300">
                    Priority: {rec.priority}
                  </span>
                </div>
                <div className="text-zinc-400">Category: {rec.category} · Evidence: {rec.evidence_source}</div>
                <p className="text-zinc-300">{rec.why_recommended}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
