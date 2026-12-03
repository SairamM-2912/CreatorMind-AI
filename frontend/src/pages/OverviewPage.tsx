import { useEffect, useState } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import {
  CheckCircle2,
  Dna,
  Eye,
  FlaskConical,
  Link2,
  RefreshCw,
  Users,
  Video as VideoIcon,
} from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { EmptyCard, ErrorBanner, LoadingCard } from '../components/Feedback';
import type { ChannelSummary, CreatorDNAProfile, NavSection, VideoSummary } from '../types';

interface OverviewResponse {
  mode: string;
  channel: ChannelSummary | null;
  videos: VideoSummary[];
  analytics_snapshots: Array<{
    period_start: string;
    period_end: string;
    views: number | null;
    estimated_minutes_watched: number | null;
    average_view_duration_seconds: number | null;
    average_view_percentage: number | null;
    data_source: string;
  }>;
  creator_dna: CreatorDNAProfile | null;
  recent_ai_activity: Array<{
    id: number;
    module_name: string;
    operation: string;
    model_name: string;
    total_tokens: number;
    latency_ms: number;
    status: string;
    created_at: string;
  }>;
}

export function OverviewPage({ onNavigate }: { onNavigate: (s: NavSection) => void }) {
  const { auth, mode, setMode } = useAuth();
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [connecting, setConnecting] = useState(false);

  const loadOverview = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<OverviewResponse>(`/api/modules/overview?mode=${mode}`);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard overview');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadOverview();
  }, [mode]);

  const handleConnectYouTube = async () => {
    setConnecting(true);
    setError(null);
    try {
      const res = await apiRequest<{ auth_url: string }>('/api/auth/google/start');
      window.location.href = res.auth_url;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not initiate Google OAuth');
      setConnecting(false);
    }
  };

  if (loading) return <LoadingCard label="Loading workspace overview..." />;
  if (error && !data) return <ErrorBanner message={error} />;

  const channel = data?.channel;
  const videos = data?.videos || [];
  const dna = data?.creator_dna;
  const snap = data?.analytics_snapshots?.[0];

  if (!channel && mode === 'real') {
    return (
      <div className="space-y-6">
        {error && <ErrorBanner message={error} />}
        <EmptyCard
          title="Connect Your YouTube Channel"
          description="Authorise read-only YouTube access to automatically sync your videos, comments, and analytics, and generate your personalised Creator DNA."
          action={
            <div className="flex flex-wrap items-center justify-center gap-3">
              <button
                onClick={handleConnectYouTube}
                disabled={connecting}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium text-white disabled:opacity-50"
              >
                <Link2 className="h-4 w-4" />
                <span>{connecting ? 'Redirecting to Google...' : 'Connect YouTube Channel'}</span>
              </button>
              <button
                onClick={() => setMode('demo')}
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-white/[0.06] hover:bg-white/[0.1] border border-white/[0.08] text-sm font-medium text-zinc-200"
              >
                <FlaskConical className="h-4 w-4 text-amber-400" />
                <span>Explore Demo Mode</span>
              </button>
            </div>
          }
        />

        {!auth?.google_oauth_configured && (
          <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 text-xs text-zinc-400 space-y-1.5">
            <div className="font-semibold text-zinc-200">Google OAuth Configuration Note</div>
            <p>
              <code>GOOGLE_CLIENT_ID</code> and <code>GOOGLE_CLIENT_SECRET</code> are not currently set in the server environment.
              Real YouTube OAuth requires those credentials; you can switch to <strong>Demo Mode</strong> anytime to test the full workspace.
            </p>
          </div>
        )}
      </div>
    );
  }

  const chartData = videos.slice(0, 8).map((v) => ({
    name: v.title.length > 18 ? `${v.title.slice(0, 18)}...` : v.title,
    views: v.view_count || 0,
    likes: v.like_count || 0,
  }));

  return (
    <div className="space-y-6">
      {error && <ErrorBanner message={error} />}

      {/* Channel Header */}
      {channel && (
        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            {channel.thumbnail_url ? (
              <img
                src={channel.thumbnail_url}
                alt={channel.title}
                className="h-14 w-14 rounded-full object-cover border border-white/10"
              />
            ) : (
              <div className="h-14 w-14 rounded-full bg-indigo-500/20 flex items-center justify-center text-indigo-300 font-bold text-lg">
                {channel.title.slice(0, 2).toUpperCase()}
              </div>
            )}
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="text-lg font-bold text-white">{channel.title}</h2>
                <span
                  className={`text-[11px] px-2 py-0.5 rounded-full border ${
                    mode === 'demo'
                      ? 'bg-amber-500/15 text-amber-300 border-amber-500/30'
                      : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                  }`}
                >
                  {mode === 'demo' ? 'Sample Creator (Demo)' : 'Connected'}
                </span>
              </div>
              <p className="text-xs text-zinc-400 mt-1 line-clamp-2">{channel.description || 'No channel description.'}</p>
            </div>
          </div>
          <button
            onClick={loadOverview}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium bg-white/[0.05] hover:bg-white/[0.09] border border-white/[0.08] text-zinc-200 self-start sm:self-center"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Refresh</span>
          </button>
        </div>
      )}

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span>Subscribers</span>
            <Users className="h-4 w-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold text-white mt-2">
            {channel?.subscriber_count_hidden
              ? 'Hidden'
              : channel?.subscriber_count != null
              ? channel.subscriber_count.toLocaleString()
              : 'N/A'}
          </div>
          <div className="text-[11px] text-zinc-500 mt-1">
            {mode === 'demo' ? 'Sample data' : 'YouTube Data API v3'}
          </div>
        </div>

        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span>Total Channel Views</span>
            <Eye className="h-4 w-4 text-violet-400" />
          </div>
          <div className="text-2xl font-bold text-white mt-2">
            {channel?.total_views != null ? channel.total_views.toLocaleString() : 'N/A'}
          </div>
          <div className="text-[11px] text-zinc-500 mt-1">
            {mode === 'demo' ? 'Sample data' : 'YouTube Data API v3'}
          </div>
        </div>

        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span>Published Videos</span>
            <VideoIcon className="h-4 w-4 text-sky-400" />
          </div>
          <div className="text-2xl font-bold text-white mt-2">
            {channel?.video_count != null ? channel.video_count.toLocaleString() : videos.length}
          </div>
          <div className="text-[11px] text-zinc-500 mt-1">Synced: {videos.length} recent</div>
        </div>

        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span>28-Day Avg View %</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold text-white mt-2">
            {snap?.average_view_percentage != null ? `${snap.average_view_percentage.toFixed(1)}%` : 'Unavailable'}
          </div>
          <div className="text-[11px] text-zinc-500 mt-1">
            {snap ? snap.data_source : 'Requires YouTube Analytics eligibility'}
          </div>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Chart */}
        <div className="lg:col-span-2 rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-white">Recent Video Performance</h3>
              <p className="text-xs text-zinc-400">Actual view counts from synchronised videos</p>
            </div>
          </div>
          {chartData.length > 0 ? (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <XAxis dataKey="name" stroke="#71717A" fontSize={11} tickLine={false} />
                  <YAxis stroke="#71717A" fontSize={11} tickLine={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#181B26',
                      borderColor: 'rgba(255,255,255,0.1)',
                      borderRadius: '8px',
                      color: '#fff',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="views" fill="#6366F1" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-zinc-400 py-10 text-center">No video metrics available yet.</p>
          )}
        </div>

        {/* Creator DNA Summary */}
        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 flex flex-col justify-between space-y-4">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Dna className="h-4 w-4 text-indigo-400" />
                <h3 className="text-sm font-semibold text-white">Creator DNA</h3>
              </div>
              {dna && (
                <span className="text-[11px] px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300">
                  v{dna.version}
                </span>
              )}
            </div>

            {dna ? (
              <div className="space-y-2.5 text-xs">
                <div>
                  <span className="text-zinc-500">Niche:</span>{' '}
                  <span className="text-zinc-200 font-medium">{dna.niche}</span>
                </div>
                <div>
                  <span className="text-zinc-500">Language:</span>{' '}
                  <span className="text-zinc-200">{dna.preferred_language}</span>
                </div>
                <p className="text-zinc-400 leading-relaxed">{dna.summary}</p>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {dna.primary_topics.slice(0, 4).map((t) => (
                    <span
                      key={t}
                      className="px-2 py-0.5 rounded-md bg-white/[0.05] border border-white/[0.08] text-zinc-300 text-[11px]"
                    >
                      {t}
                    </span>
                  ))}
                </div>
              </div>
            ) : (
              <p className="text-xs text-zinc-400">
                Creator DNA has not been generated yet. Go to Creator DNA to generate it.
              </p>
            )}
          </div>

          <button
            onClick={() => onNavigate('creator-dna')}
            className="w-full py-2 rounded-lg bg-indigo-600/20 hover:bg-indigo-600/30 border border-indigo-500/30 text-indigo-300 text-xs font-medium"
          >
            Inspect & Edit Creator DNA
          </button>
        </div>
      </div>

      {/* Recent Videos & AI Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white">Recent Content</h3>
          <div className="divide-y divide-white/[0.06]">
            {videos.slice(0, 5).map((v) => (
              <div key={v.id} className="py-2.5 flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <div className="text-xs font-medium text-zinc-200 truncate">{v.title}</div>
                  <div className="text-[11px] text-zinc-500">
                    {v.is_short ? 'Short' : 'Video'} · {(v.view_count ?? 0).toLocaleString()} views · {(v.like_count ?? 0).toLocaleString()} likes
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white">Recent AI Activity</h3>
          {data?.recent_ai_activity && data.recent_ai_activity.length > 0 ? (
            <div className="divide-y divide-white/[0.06]">
              {data.recent_ai_activity.map((act) => (
                <div key={act.id} className="py-2 flex items-center justify-between text-xs">
                  <div>
                    <span className="text-zinc-200 font-medium">{act.module_name}</span>
                    <span className="text-zinc-500"> · {act.operation}</span>
                  </div>
                  <span className="text-[11px] text-zinc-400">{act.latency_ms}ms</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-zinc-500 py-4">
              Run any AI module (Trends, Content X-Ray, Hook Doctor, etc.) to see live Gemini usage logs here.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
