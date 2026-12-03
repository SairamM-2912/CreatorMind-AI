import { useEffect, useState } from 'react';
import { Link2, RefreshCw, Shield, Trash2, Unlink } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { ErrorBanner, LoadingCard } from '../components/Feedback';

interface ConnectionStatus {
  connected: boolean;
  status: string;
  google_oauth_configured: boolean;
  google_account_email?: string | null;
  scopes: string[];
  requested_permissions_explanation: Array<{ scope: string; title: string; description: string }>;
  last_sync_at?: string | null;
  last_error?: string | null;
  channel?: { title: string; youtube_channel_id: string } | null;
}

export function SettingsPage() {
  const { auth, refreshAuth } = useAuth();
  const [conn, setConn] = useState<ConnectionStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [syncMessage, setSyncMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadStatus = async () => {
    setLoading(true);
    try {
      const res = await apiRequest<ConnectionStatus>('/api/auth/youtube/status');
      setConn(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load connection status');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStatus();
  }, []);

  const handleConnect = async () => {
    setError(null);
    try {
      const res = await apiRequest<{ auth_url: string }>('/api/auth/google/start');
      window.location.href = res.auth_url;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not start Google OAuth');
    }
  };

  const handleSync = async () => {
    setError(null);
    setSyncMessage('Starting channel sync...');
    try {
      const res = await apiRequest<{ job_id: number }>('/api/youtube/sync', { method: 'POST' });
      const poll = setInterval(async () => {
        try {
          const job = await apiRequest<{ status: string; progress_percent: number; message: string; error?: string }>(
            `/api/youtube/jobs/${res.job_id}`
          );
          setSyncMessage(`${job.message} (${job.progress_percent}%)`);
          if (job.status === 'completed' || job.status === 'failed') {
            clearInterval(poll);
            if (job.status === 'failed') setError(job.error || 'Sync failed');
            loadStatus();
          }
        } catch {
          clearInterval(poll);
        }
      }, 1500);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not trigger sync');
      setSyncMessage(null);
    }
  };

  const handleDisconnect = async () => {
    setError(null);
    try {
      await apiRequest('/api/auth/youtube/disconnect?delete_channel_data=true', { method: 'POST' });
      setSyncMessage('YouTube channel disconnected and credentials removed.');
      await loadStatus();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to disconnect');
    }
  };

  const handleDeleteAccount = async () => {
    if (!window.confirm('Permanently delete your CreatorMind AI account and all stored data?')) return;
    try {
      await apiRequest('/api/auth/account', { method: 'DELETE' });
      await refreshAuth();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete account');
    }
  };

  if (loading) return <LoadingCard label="Loading settings..." />;

  return (
    <div className="space-y-6 max-w-4xl">
      {error && <ErrorBanner message={error} />}
      {syncMessage && (
        <div className="rounded-xl bg-indigo-500/10 border border-indigo-500/30 px-4 py-3 text-xs text-indigo-200">
          {syncMessage}
        </div>
      )}

      {/* Account Info */}
      <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-2">
        <h3 className="text-sm font-semibold text-white">Account</h3>
        <div className="text-xs text-zinc-400">
          Signed in as <span className="text-zinc-200 font-medium">{auth?.user?.email}</span>
        </div>
      </div>

      {/* YouTube Connection */}
      <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold text-white">YouTube Channel Integration</h3>
            <p className="text-xs text-zinc-400">
              Status:{' '}
              <span className={conn?.connected ? 'text-emerald-400 font-medium' : 'text-zinc-300'}>
                {conn?.connected ? `Connected (${conn.channel?.title || conn.google_account_email})` : 'Disconnected'}
              </span>
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {conn?.connected ? (
              <>
                <button
                  onClick={handleSync}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  <span>Sync Channel Now</span>
                </button>
                <button
                  onClick={handleDisconnect}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-rose-500/15 hover:bg-rose-500/25 border border-rose-500/30 text-xs font-medium text-rose-300"
                >
                  <Unlink className="h-3.5 w-3.5" />
                  <span>Disconnect & Wipe Channel Data</span>
                </button>
              </>
            ) : (
              <button
                onClick={handleConnect}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white"
              >
                <Link2 className="h-3.5 w-3.5" />
                <span>Connect YouTube Channel</span>
              </button>
            )}
          </div>
        </div>

        {/* Permissions Transparency */}
        <div className="pt-2 border-t border-white/[0.06] space-y-2.5">
          <div className="flex items-center gap-2 text-xs font-medium text-zinc-300">
            <Shield className="h-4 w-4 text-indigo-400" />
            <span>Requested Read-Only Permissions</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {(conn?.requested_permissions_explanation || []).map((p) => (
              <div key={p.scope} className="rounded-lg bg-[#0B0C10] border border-white/[0.06] p-3 space-y-1">
                <div className="text-xs font-medium text-zinc-200">{p.title}</div>
                <div className="text-[11px] text-zinc-400 leading-relaxed">{p.description}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Danger Zone */}
      <div className="rounded-xl bg-[#12141C] border border-rose-500/20 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-sm font-semibold text-rose-300">Delete Account</h3>
          <p className="text-xs text-zinc-400">
            Permanently remove your user account, encrypted tokens, Creator DNA, and all history.
          </p>
        </div>
        <button
          onClick={handleDeleteAccount}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 text-xs font-medium text-white self-start sm:self-center"
        >
          <Trash2 className="h-3.5 w-3.5" />
          <span>Delete Account</span>
        </button>
      </div>
    </div>
  );
}
