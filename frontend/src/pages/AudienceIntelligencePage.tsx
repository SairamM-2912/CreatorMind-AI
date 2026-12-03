import { useState } from 'react';
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import { HeartPulse } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { ErrorBanner, LoadingCard } from '../components/Feedback';

interface AudienceResult {
  sample_size: number;
  sentiment_distribution: Record<string, number>;
  topic_clusters: Array<{ theme: string; sentiment: string; count_estimate: number; summary: string }>;
  frequent_questions: string[];
  frustrations: string[];
  repeated_requests: string[];
  representative_comments: Array<{ comment_text: string; sentiment: string; insight: string }>;
  content_opportunities: Array<{ topic: string; why: string }>;
  sample_limitation_note: string;
}

const COLORS = ['#10B981', '#6366F1', '#F43F5E'];

export function AudienceIntelligencePage() {
  const { mode } = useAuth();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AudienceResult | null>(null);

  const handleAnalyze = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<AudienceResult>('/api/modules/audience/analyze', {
        method: 'POST',
        body: JSON.stringify({ mode }),
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Audience analysis failed');
    } finally {
      setLoading(false);
    }
  };

  const pieData = result
    ? Object.entries(result.sentiment_distribution).map(([name, value]) => ({ name, value }))
    : [];

  return (
    <div className="space-y-6">
      <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-2.5">
          <HeartPulse className="h-5 w-5 text-indigo-400" />
          <div>
            <h2 className="text-sm font-semibold text-white">Audience Emotion Mapper</h2>
            <p className="text-xs text-zinc-400">
              Maps sentiment, unanswered questions, frustrations, and requests from accessible comments.
            </p>
          </div>
        </div>
        <button
          onClick={handleAnalyze}
          disabled={loading}
          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white disabled:opacity-50"
        >
          {loading ? 'Mapping Audience...' : 'Analyse Audience Comments'}
        </button>
      </div>

      {error && <ErrorBanner message={error} />}
      {loading && <LoadingCard label="Clustering comments and extracting audience questions..." />}

      {result && (
        <div className="space-y-5">
          <div className="rounded-xl bg-amber-500/10 border border-amber-500/20 px-4 py-3 text-xs text-amber-200">
            <strong>Sample Size ({result.sample_size} comments):</strong> {result.sample_limitation_note}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5">
              <h3 className="text-sm font-semibold text-white mb-2">Sentiment Distribution</h3>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={pieData} dataKey="value" nameKey="name" outerRadius={75} label>
                      {pieData.map((_, i) => (
                        <Cell key={i} fill={COLORS[i % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="lg:col-span-2 rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-3 text-xs">
              <h3 className="text-sm font-semibold text-white">Topic Clusters</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {result.topic_clusters.map((c, i) => (
                  <div key={i} className="rounded-lg bg-[#0B0C10] border border-white/[0.06] p-3 space-y-1">
                    <div className="font-medium text-indigo-300">{c.theme} ({c.sentiment})</div>
                    <div className="text-zinc-400">{c.summary}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-2">
              <div className="font-semibold text-white">Frequent Questions</div>
              <ul className="list-disc list-inside space-y-1 text-zinc-300">
                {result.frequent_questions.map((q, i) => <li key={i}>{q}</li>)}
              </ul>
            </div>
            <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-2">
              <div className="font-semibold text-white">Frustrations</div>
              <ul className="list-disc list-inside space-y-1 text-zinc-300">
                {result.frustrations.map((f, i) => <li key={i}>{f}</li>)}
              </ul>
            </div>
            <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-2">
              <div className="font-semibold text-white">Repeated Requests</div>
              <ul className="list-disc list-inside space-y-1 text-zinc-300">
                {result.repeated_requests.map((r, i) => <li key={i}>{r}</li>)}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
