import { useState } from 'react';
import { Sparkles } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { ErrorBanner, LoadingCard } from '../components/Feedback';

interface HookDoctorResult {
  original_opening_diagnosis: string;
  original_rubric_scores: Record<string, number>;
  alternative_hooks: Array<{
    style: string;
    hook_text: string;
    heuristic_score: number;
    rationale: string;
  }>;
  rubric_disclaimer: string;
}

export function HookDoctorPage() {
  const { mode } = useAuth();
  const [title, setTitle] = useState('');
  const [topic, setTopic] = useState('');
  const [script, setScript] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<HookDoctorResult | null>(null);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<HookDoctorResult>('/api/modules/hooks/analyze', {
        method: 'POST',
        body: JSON.stringify({ mode, title, topic, script_or_transcript: script }),
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Hook Doctor failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleAnalyze} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
        <div className="flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-indigo-400" />
          <div>
            <h2 className="text-sm font-semibold text-white">AI Hook Doctor</h2>
            <p className="text-xs text-zinc-400">
              Diagnose your opening 15 seconds and generate 5 Creator DNA-aligned alternative hooks.
            </p>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <input
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Video Title"
            className="rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          />
          <input
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Core Topic"
            className="rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          />
        </div>
        <textarea
          rows={4}
          value={script}
          onChange={(e) => setScript(e.target.value)}
          placeholder="Paste your opening lines or script..."
          className="w-full rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
        />
        <button
          type="submit"
          disabled={loading}
          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white disabled:opacity-50"
        >
          {loading ? 'Diagnosing Hook...' : 'Diagnose & Generate 5 Hooks'}
        </button>
      </form>

      {error && <ErrorBanner message={error} />}
      {loading && <LoadingCard label="Scoring opening against heuristic rubric..." />}

      {result && (
        <div className="space-y-4">
          <div className="rounded-xl bg-amber-500/10 border border-amber-500/20 px-4 py-3 text-xs text-amber-200">
            <strong>Heuristic Rubric Notice:</strong> {result.rubric_disclaimer}
          </div>

          <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
            <div className="text-xs text-zinc-300">{result.original_opening_diagnosis}</div>
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
              {Object.entries(result.original_rubric_scores).map(([k, v]) => (
                <div key={k} className="rounded-lg bg-[#0B0C10] border border-white/[0.06] p-3 text-center">
                  <div className="text-[11px] text-zinc-400 capitalize">{k.replace(/_/g, ' ')}</div>
                  <div className="text-lg font-bold text-indigo-300 mt-1">{v}/10</div>
                </div>
              ))}
            </div>
          </div>

          <div className="space-y-3">
            {result.alternative_hooks.map((h, i) => (
              <div key={i} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-indigo-300 uppercase">{h.style}</span>
                  <span className="text-zinc-400">Heuristic Score: {h.heuristic_score}/10</span>
                </div>
                <p className="text-sm font-medium text-white">"{h.hook_text}"</p>
                <p className="text-xs text-zinc-400">{h.rationale}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
