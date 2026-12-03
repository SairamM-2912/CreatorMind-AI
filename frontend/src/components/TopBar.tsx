import { AlertTriangle, FlaskConical, LogOut, Menu, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

interface TopBarProps {
  title: string;
  onOpenMobile: () => void;
}

export function TopBar({ title, onOpenMobile }: TopBarProps) {
  const { auth, mode, setMode, logout } = useAuth();

  return (
    <header className="sticky top-0 z-30 bg-[#0B0C10]/90 backdrop-blur border-b border-white/[0.08]">
      <div className="flex items-center justify-between px-4 sm:px-6 h-16 gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <button
            onClick={onOpenMobile}
            className="lg:hidden p-2 rounded-lg text-zinc-400 hover:text-white hover:bg-white/5"
            aria-label="Open navigation"
          >
            <Menu className="h-5 w-5" />
          </button>
          <h1 className="text-base sm:text-lg font-semibold text-white truncate">{title}</h1>
        </div>

        <div className="flex items-center gap-2 sm:gap-3">
          {/* Operating Mode Switch */}
          <div className="flex items-center rounded-lg bg-[#141720] p-1 border border-white/[0.08]">
            <button
              onClick={() => setMode('real')}
              className={`px-2.5 py-1 rounded-md text-xs font-medium transition-colors flex items-center gap-1.5 ${
                mode === 'real'
                  ? 'bg-indigo-600 text-white'
                  : 'text-zinc-400 hover:text-zinc-200'
              }`}
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Real Account</span>
            </button>
            <button
              onClick={() => setMode('demo')}
              className={`px-2.5 py-1 rounded-md text-xs font-medium transition-colors flex items-center gap-1.5 ${
                mode === 'demo'
                  ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                  : 'text-zinc-400 hover:text-zinc-200'
              }`}
            >
              <FlaskConical className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Demo Mode</span>
            </button>
          </div>

          {auth && (
            <span
              className={`hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs border ${
                auth.gemini_configured
                  ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/20'
                  : 'bg-amber-500/10 text-amber-300 border-amber-500/20'
              }`}
            >
              {auth.gemini_configured ? `Gemini: ${auth.gemini_model}` : 'Gemini Key Not Set'}
            </span>
          )}

          <button
            onClick={logout}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-zinc-300 hover:text-white bg-white/[0.04] hover:bg-white/[0.08] border border-white/[0.08]"
            title="Sign out"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Sign Out</span>
          </button>
        </div>
      </div>

      {mode === 'demo' && (
        <div className="bg-amber-500/10 border-t border-amber-500/20 px-4 sm:px-6 py-2 flex items-center gap-2 text-xs text-amber-200">
          <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" />
          <span>
            <strong>Demo Mode Active:</strong> Showing sample creator <em>Aarav Builds</em>. Sample data is strictly separated from your real account.
          </span>
        </div>
      )}
    </header>
  );
}
