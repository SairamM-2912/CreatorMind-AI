import { useState } from 'react';
import { Globe2 } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { ErrorBanner, LoadingCard } from '../components/Feedback';

interface MultilingualResult {
  target_language: string;
  localised_title: string;
  adapted_script: string;
  voice_friendly_notes: string[];
  regional_expressions_used: string[];
  captions_or_subtitles: string[];
  tone_preservation_note: string;
}

export function MultilingualStudioPage() {
  const { mode } = useAuth();
  const [title, setTitle] = useState('');
  const [sourceLang, setSourceLang] = useState('English');
  const [targetLang, setTargetLang] = useState('Hindi');
  const [sourceText, setSourceText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<MultilingualResult | null>(null);

  const handleAdapt = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<MultilingualResult>('/api/modules/multilingual/adapt', {
        method: 'POST',
        body: JSON.stringify({
          mode,
          title,
          source_text: sourceText,
          source_language: sourceLang,
          target_language: targetLang,
          include_captions: true,
        }),
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Multilingual adaptation failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleAdapt} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
        <div className="flex items-center gap-2">
          <Globe2 className="h-5 w-5 text-indigo-400" />
          <div>
            <h2 className="text-sm font-semibold text-white">Multilingual Creator Studio</h2>
            <p className="text-xs text-zinc-400">
              Natural, tone-preserving script adaptation across English, Hindi, and Marathi (extensible architecture).
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Video Title"
            className="rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          />
          <select
            value={sourceLang}
            onChange={(e) => setSourceLang(e.target.value)}
            className="rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          >
            <option value="English">From: English</option>
            <option value="Hindi">From: Hindi</option>
            <option value="Marathi">From: Marathi</option>
          </select>
          <select
            value={targetLang}
            onChange={(e) => setTargetLang(e.target.value)}
            className="rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
          >
            <option value="Hindi">To: Hindi</option>
            <option value="Marathi">To: Marathi</option>
            <option value="English">To: English</option>
          </select>
        </div>

        <textarea
          rows={5}
          required
          value={sourceText}
          onChange={(e) => setSourceText(e.target.value)}
          placeholder="Paste your script or key talking points..."
          className="w-full rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
        />

        <button
          type="submit"
          disabled={loading}
          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white disabled:opacity-50"
        >
          {loading ? 'Adapting Script...' : `Adapt to ${targetLang}`}
        </button>
      </form>

      {error && <ErrorBanner message={error} />}
      {loading && <LoadingCard label="Localising script while preserving Creator DNA..." />}

      {result && (
        <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
          <div>
            <div className="text-xs text-indigo-300 font-semibold">Localised Title ({result.target_language})</div>
            <h3 className="text-base font-bold text-white mt-1">{result.localised_title}</h3>
          </div>
          <div>
            <div className="text-xs text-zinc-400 mb-1">Voice-Friendly Adapted Script</div>
            <div className="rounded-lg bg-[#0B0C10] border border-white/[0.06] p-4 text-sm text-zinc-200 whitespace-pre-wrap leading-relaxed">
              {result.adapted_script}
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div>
              <div className="font-semibold text-zinc-300 mb-1">Regional Expressions Used</div>
              <ul className="list-disc list-inside space-y-1 text-zinc-400">
                {result.regional_expressions_used.map((e, i) => <li key={i}>{e}</li>)}
              </ul>
            </div>
            <div>
              <div className="font-semibold text-zinc-300 mb-1">Voice-Friendly Delivery Notes</div>
              <ul className="list-disc list-inside space-y-1 text-zinc-400">
                {result.voice_friendly_notes.map((n, i) => <li key={i}>{n}</li>)}
              </ul>
            </div>
          </div>
          <div className="text-xs text-zinc-400 border-t border-white/[0.06] pt-3">
            <strong>Tone Preservation:</strong> {result.tone_preservation_note}
          </div>
        </div>
      )}
    </div>
  );
}
