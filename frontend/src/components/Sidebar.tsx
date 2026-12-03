import {
  Activity,
  Compass,
  Cpu,
  Dna,
  Flame,
  Globe2,
  Handshake,
  HeartPulse,
  LayoutDashboard,
  Repeat2,
  ScanSearch,
  Settings,
  Sparkles,
  X,
} from 'lucide-react';
import type { NavSection } from '../types';

export const NAV_ITEMS: { id: NavSection; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'creator-dna', label: 'Creator DNA', icon: Dna },
  { id: 'trends', label: 'Trend Intelligence', icon: Flame },
  { id: 'content-xray', label: 'Content X-Ray', icon: ScanSearch },
  { id: 'repurposing', label: 'Content Repurposing', icon: Repeat2 },
  { id: 'audience', label: 'Audience Intelligence', icon: HeartPulse },
  { id: 'content-gaps', label: 'Content Gap Finder', icon: Compass },
  { id: 'hook-doctor', label: 'Hook Doctor', icon: Sparkles },
  { id: 'multilingual', label: 'Multilingual Studio', icon: Globe2 },
  { id: 'collaborations', label: 'Collaboration Matcher', icon: Handshake },
  { id: 'digital-twin', label: 'Digital Twin', icon: Cpu },
  { id: 'settings', label: 'Settings', icon: Settings },
];

interface SidebarProps {
  active: NavSection;
  onSelect: (section: NavSection) => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export function Sidebar({ active, onSelect, mobileOpen, onCloseMobile }: SidebarProps) {
  const navContent = (
    <div className="flex h-full flex-col bg-[#0F1117] border-r border-white/[0.08] w-64">
      <div className="flex items-center justify-between px-5 py-5 border-b border-white/[0.08]">
        <div className="flex items-center gap-2.5">
          <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shadow-sm">
            <Activity className="h-4 w-4 text-white" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight text-white">CreatorMind AI</div>
            <div className="text-[11px] text-zinc-400">Creative Strategist</div>
          </div>
        </div>
        <button
          onClick={onCloseMobile}
          className="lg:hidden p-1.5 rounded-md text-zinc-400 hover:text-white hover:bg-white/5"
          aria-label="Close navigation"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = active === item.id;
          return (
            <button
              key={item.id}
              onClick={() => {
                onSelect(item.id);
                onCloseMobile();
              }}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-indigo-500/15 text-indigo-300 border border-indigo-500/30'
                  : 'text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.04] border border-transparent'
              }`}
            >
              <Icon className={`h-4 w-4 shrink-0 ${isActive ? 'text-indigo-400' : 'text-zinc-500'}`} />
              <span className="truncate">{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="p-4 border-t border-white/[0.08] text-xs text-zinc-500">
        <div className="font-medium text-zinc-400">Your Content. Your Audience.</div>
        <div>Your AI Strategist.</div>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:block shrink-0">{navContent}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/70" onClick={onCloseMobile} />
          <div className="relative z-10 h-full">{navContent}</div>
        </div>
      )}
    </>
  );
}
