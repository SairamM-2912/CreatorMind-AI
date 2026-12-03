import { useState } from 'react';
import { Cpu } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { ErrorBanner, LoadingCard } from '../components/Feedback';

interface DigitalTwinResult {
  scenario_prompt: string;
  current_strategy: { summary: string; cadence_and_format: string; audience_fit: string };
  alternative_strategy: { summary: string; cadence_and_format: string; audience_fit: string };
  potential_advantages: string[];
  potential_disadvantages: string[];
  resource_requirements: string[];
  historical_evidence: string[];
  simulation_disclaimer: string;
}

const PRESET_SCENARIOS = [
  'What if I publish three 60-second Shorts every week alongside my main long-form video?',
  'What if I introduce a Hindi/Hinglish series for my top tutorials?',
  'What if I shift from 12-minute tutorials to 25-minute deep-dive live system builds?',
];

export function DigitalTwinPage() {
  const { mode } = useAuth();
  const [scenario, setScenario] = useState(PRESET_SCENARIOS[0]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<DigitalTwinResult | null>(null);

  const handleSimulate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<DigitalTwinResult>('/api/modules/digital-twin/simulate', {
        method: 'POST',
        body: JSON.stringify({ mode, scenario_prompt: scenario }),
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Simulation failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleSimulate} className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-4">
        <div className="flex items-center gap-2">
          <Cpu className="h-5 w-5 text-indigo-400" />
          <div>
            <h2 className="text-sm font-semibold text-white">Creator Digital Twin</h2>
            <p className="text-xs text-zinc-400">
              Experimental strategy simulation grounded in your historical Creator DNA. Not a guarantee of future performance.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {PRESET_SCENARIOS.map((preset, i) => (
            <button
              key={i}
              type="button"
              onClick={() => setScenario(preset)}
              className="text-[11px] px-2.5 py-1 rounded-md bg-white/[0.04] hover:bg-white/[0.08] border border-white/[0.08] text-zinc-300 text-left"
            >
              {preset}
            </button>
          ))}
        </div>

        <textarea
          rows={3}
          required
          value={scenario}
          onChange={(e) => setScenario(e.target.value)}
          className="w-full rounded-lg bg-[#0B0C10] border border-white/[0.1] px-3 py-2 text-sm text-white"
        />

        <button
          type="submit"
          disabled={loading}
          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white disabled:opacity-50"
        >
          {loading ? 'Running Simulation...' : 'Simulate Strategy Scenario'}
        </button>
      </form>

      {error && <ErrorBanner message={error} />}
      {loading && <LoadingCard label="Simulating alternative strategy against historical Creator DNA..." />}

      {result && (
        <div className="space-y-5">
          <div className="rounded-xl bg-amber-500/10 border border-amber-500/20 px-4 py-3 text-xs text-amber-200">
            <strong>Simulation Notice:</strong> {result.simulation_disclaimer}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-5 space-y-2">
              <div className="text-sm font-semibold text-zinc-200">Current Strategy</div>
              <p className="text-zinc-300">{result.current_strategy.summary}</p>
              <div className="text-zinc-400"><strong>Cadence:</strong> {result.current_strategy.cadence_and_format}</div>
              <div className="text-zinc-400"><strong>Audience Fit:</strong> {result.current_strategy.audience_fit}</div>
            </div>
            <div className="rounded-xl bg-[#12141C] border border-indigo-500/30 p-5 space-y-2">
              <div className="text-sm font-semibold text-indigo-300">Simulated Alternative Strategy</div>
              <p className="text-zinc-200">{result.alternative_strategy.summary}</p>
              <div className="text-zinc-300"><strong>Cadence:</strong> {result.alternative_strategy.cadence_and_format}</div>
              <div className="text-zinc-300"><strong>Audience Fit:</strong> {result.alternative_strategy.audience_fit}</div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-2">
              <div className="font-semibold text-emerald-300">Potential Advantages</div>
              <ul className="list-disc list-inside space-y-1 text-zinc-300">
                {result.potential_advantages.map((a, i) => <li key={i}>{a}</li>)}
              </ul>
            </div>
            <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-2">
              <div className="font-semibold text-rose-300">Potential Disadvantages & Risks</div>
              <ul className="list-disc list-inside space-y-1 text-zinc-300">
                {result.potential_disadvantages.map((d, i) => <li key={i}>{d}</li>)}
              </ul>
            </div>
            <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-2">
              <div className="font-semibold text-white">Resource Requirements</div>
              <ul className="list-disc list-inside space-y-1 text-zinc-300">
                {result.resource_requirements.map((r, i) => <li key={i}>{r}</li>)}
              </ul>
            </div>
            <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-4 space-y-2">
              <div className="font-semibold text-indigo-300">Historical Evidence</div>
              <ul className="list-disc list-inside space-y-1 text-zinc-300">
                {result.historical_evidence.map((e, i) => <li key={i}>{e}</li>)}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
