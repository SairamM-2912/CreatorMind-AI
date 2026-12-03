import { useState } from 'react';
import { Check, Copy, Repeat2, Save } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { ErrorBanner, LoadingCard } from '../components/Feedback';

interface RepurposedAsset {
  id?: number;
  format_type: string;
  title: string;
  content_text: string;
}

export function ContentRepurposingPage() {
  const { mode } = useAuth();
  const [title, setTitle] = useState('');
  const [sourceText, setSourceText] = useState('');
  const [assets, setAssets] = useState<RepurposedAsset[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<{ assets: RepurposedAsset[] }>('/api/modules/repurpose/generate', {
        method: 'POST',
        body: JSON.stringify({ mode, title, source_text: sourceText }),
      });
      setAssets(res.assets);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Repurposing failed');
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = (idx: number, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedIdx(idx);
    setTimeout(() => setCopiedIdx(null), 1500);
  };

  const handleSaveEdit = async (asset: RepurposedAsset) => {
    if (!asset.id || mode === 'demo') return;
    try {
      await apiRequest(`/api/modules/repurpose/${asset.id}`, {
        method: 'PUT',
        body: JSON.stringify({ title: asset.title, content_text: asset.content_text }),
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save edit');
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleGenerate} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
        <div className="flex items-center gap-2">
          <Repeat2 className="h-5 w-5 text-indigo-400" />
          <div>
            <h2 className="text-sm font-semibold text-white">Smart Content Repurposing</h2>
            <p className="text-xs text-zinc-400">
              Transform one script, transcript, or article into 8 Creator DNA-aligned formats.
            </p>
          </div>
        </div>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Content Title"
          className="w-full rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
        />
        <textarea
          rows={5}
          required
          value={sourceText}
          onChange={(e) => setSourceText(e.target.value)}
          placeholder="Paste your video transcript, script, or article..."
          className="w-full rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
        />
        <button
          type="submit"
          disabled={loading}
          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white disabled:opacity-50"
        >
          {loading ? 'Generating 8 Formats...' : 'Generate Multi-Platform Assets'}
        </button>
      </form>

      {error && <ErrorBanner message={error} />}
      {loading && <LoadingCard label="Adapting content into Shorts, Reels, LinkedIn, X, Blog, and Carousel..." />}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {assets.map((asset, idx) => (
          <div key={idx} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-3">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold uppercase tracking-wider text-indigo-300">
                {asset.format_type.replace(/_/g, ' ')}
              </span>
              <div className="flex items-center gap-2">
                {asset.id && mode === 'real' && (
                  <button
                    type="button"
                    onClick={() => handleSaveEdit(asset)}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded bg-white/[0.05] hover:bg-white/[0.1] text-[11px] text-zinc-300"
                  >
                    <Save className="h-3 w-3" />
                    <span>Save</span>
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => handleCopy(idx, asset.content_text)}
                  className="inline-flex items-center gap-1 px-2 py-1 rounded bg-white/[0.05] hover:bg-white/[0.1] text-[11px] text-zinc-300"
                >
                  {copiedIdx === idx ? <Check className="h-3 w-3 text-emerald-400" /> : <Copy className="h-3 w-3" />}
                  <span>{copiedIdx === idx ? 'Copied' : 'Copy'}</span>
                </button>
              </div>
            </div>
            <div className="text-xs font-medium text-white">{asset.title}</div>
            <textarea
              rows={6}
              value={asset.content_text}
              onChange={(e) => {
                const copy = [...assets];
                copy[idx] = { ...copy[idx], content_text: e.target.value };
                setAssets(copy);
              }}
              className="w-full rounded-lg bg-[#0B0C10] border border-white/[0.08] p-2.5 text-xs text-zinc-200 leading-relaxed"
            />
          </div>
        ))}
      </div>
    </div>
  );
}
