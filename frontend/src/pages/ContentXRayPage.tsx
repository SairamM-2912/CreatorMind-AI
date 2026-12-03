import { useEffect, useState } from 'react';
import { ScanSearch, Upload } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { ErrorBanner, LoadingCard } from '../components/Feedback';
import type { VideoSummary } from '../types';

interface XRayResult {
  title: string;
  actual_metrics: Record<string, unknown>;
  ai_assessment: {
    scores: Record<string, number>;
    strengths: string[];
    weaknesses: string[];
    improvement_recommendations: string[];
    alternative_hooks: string[];
    suggested_restructuring: string[];
    assessment_note: string;
  };
}

export function ContentXRayPage() {
  const { mode } = useAuth();
  const [videos, setVideos] = useState<VideoSummary[]>([]);
  const [selectedVideoId, setSelectedVideoId] = useState<string>('');
  const [title, setTitle] = useState('');
  const [scriptText, setScriptText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<XRayResult | null>(null);
  const [mediaInfo, setMediaInfo] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    const loadVideos = async () => {
      try {
        if (mode === 'demo') {
          const res = await apiRequest<{ videos: VideoSummary[] }>('/api/demo/workspace');
          setVideos(res.videos);
        } else {
          const res = await apiRequest<{ videos: VideoSummary[] }>('/api/youtube/videos');
          setVideos(res.videos);
        }
      } catch {
        setVideos([]);
      }
    };
    loadVideos();
  }, [mode]);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<XRayResult>('/api/modules/xray/analyze', {
        method: 'POST',
        body: JSON.stringify({
          mode,
          video_id: selectedVideoId ? Number(selectedVideoId) : null,
          title,
          transcript_or_script: scriptText,
        }),
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Content X-Ray failed');
    } finally {
      setLoading(false);
    }
  };

  const handleMediaUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append('file', file);
    try {
      const info = await apiRequest<Record<string, unknown>>('/api/modules/xray/inspect-media', {
        method: 'POST',
        body: form,
      });
      setMediaInfo(info);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Media inspection failed');
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleAnalyze} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
        <div className="flex items-center gap-2">
          <ScanSearch className="h-5 w-5 text-indigo-400" />
          <div>
            <h2 className="text-sm font-semibold text-white">Content X-Ray</h2>
            <p className="text-xs text-zinc-400">
              Analyse a channel video, transcript, or script. Actual metrics are separated from AI assessments.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <select
            value={selectedVideoId}
            onChange={(e) => setSelectedVideoId(e.target.value)}
            className="rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          >
            <option value="">-- Select a synced video (optional) --</option>
            {videos.map((v) => (
              <option key={v.id} value={v.id}>{v.title}</option>
            ))}
          </select>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Custom title (if pasting a new script)"
            className="rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          />
        </div>

        <textarea
          rows={5}
          value={scriptText}
          onChange={(e) => setScriptText(e.target.value)}
          placeholder="Paste transcript or script here (recommended for deep pacing & hook analysis)..."
          className="w-full rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
        />

        <div className="flex flex-wrap items-center justify-between gap-3">
          <button
            type="submit"
            disabled={loading}
            className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white disabled:opacity-50"
          >
            {loading ? 'Running X-Ray...' : 'Run Content X-Ray'}
          </button>

          <label className="inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-white/[0.05] hover:bg-white/[0.08] border border-white/[0.08] text-xs text-zinc-300 cursor-pointer">
            <Upload className="h-3.5 w-3.5" />
            <span>Inspect Media File (FFmpeg)</span>
            <input type="file" accept="video/*,audio/*" onChange={handleMediaUpload} className="hidden" />
          </label>
        </div>

        {mediaInfo && (
          <div className="rounded-lg bg-[#0B0C10] border border-white/[0.06] p-3 text-xs text-zinc-300">
            <strong>Media Inspection:</strong> {JSON.stringify(mediaInfo)}
          </div>
        )}
      </form>

      {error && <ErrorBanner message={error} />}
      {loading && <LoadingCard label="Running Content X-Ray with Creator DNA..." />}

      {result && (
        <div className="space-y-4">
          {Object.keys(result.actual_metrics || {}).length > 0 && (
            <div className="rounded-xl bg-[#12141C] border border-emerald-500/20 p-4 text-xs">
              <div className="font-semibold text-emerald-300 mb-1">Actual YouTube Metrics</div>
              <div className="text-zinc-300">
                Views: {String(result.actual_metrics.views ?? 'N/A')} · Likes: {String(result.actual_metrics.likes ?? 'N/A')} · Comments: {String(result.actual_metrics.comments ?? 'N/A')}
              </div>
            </div>
          )}

          <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
            <div className="text-xs text-amber-300 bg-amber-500/10 border border-amber-500/20 rounded-lg p-3">
              <strong>AI Assessment Note:</strong> {result.ai_assessment.assessment_note}
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
              {Object.entries(result.ai_assessment.scores).map(([k, val]) => (
                <div key={k} className="rounded-lg bg-[#0B0C10] border border-white/[0.06] p-3 text-center">
                  <div className="text-[11px] text-zinc-400 capitalize">{k.replace(/_/g, ' ')}</div>
                  <div className="text-lg font-bold text-indigo-300 mt-1">{val}/10</div>
                </div>
              ))}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div className="space-y-1.5">
                <div className="font-semibold text-emerald-300">Strengths</div>
                <ul className="list-disc list-inside space-y-1 text-zinc-300">
                  {result.ai_assessment.strengths.map((s, i) => <li key={i}>{s}</li>)}
                </ul>
              </div>
              <div className="space-y-1.5">
                <div className="font-semibold text-rose-300">Weaknesses</div>
                <ul className="list-disc list-inside space-y-1 text-zinc-300">
                  {result.ai_assessment.weaknesses.map((w, i) => <li key={i}>{w}</li>)}
                </ul>
              </div>
              <div className="space-y-1.5">
                <div className="font-semibold text-indigo-300">Recommendations</div>
                <ul className="list-disc list-inside space-y-1 text-zinc-300">
                  {result.ai_assessment.improvement_recommendations.map((r, i) => <li key={i}>{r}</li>)}
                </ul>
              </div>
              <div className="space-y-1.5">
                <div className="font-semibold text-violet-300">Alternative Hooks</div>
                <ul className="list-disc list-inside space-y-1 text-zinc-300">
                  {result.ai_assessment.alternative_hooks.map((h, i) => <li key={i}>{h}</li>)}
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
