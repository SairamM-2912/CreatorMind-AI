import { AlertCircle, Loader2 } from 'lucide-react';

export function LoadingCard({ label = 'Analysing with CreatorMind AI...' }: { label?: string }) {
  return (
    <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-8 flex flex-col items-center justify-center gap-3 text-center">
      <Loader2 className="h-6 w-6 text-indigo-400 animate-spin" />
      <p className="text-sm text-zinc-300">{label}</p>
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 px-4 py-3 flex items-start gap-3 text-sm text-rose-200">
      <AlertCircle className="h-4 w-4 text-rose-400 shrink-0 mt-0.5" />
      <span>{message}</span>
    </div>
  );
}

export function EmptyCard({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="rounded-xl bg-[#12141C] border border-white/[0.08] p-8 text-center space-y-3">
      <h3 className="text-base font-semibold text-white">{title}</h3>
      <p className="text-sm text-zinc-400 max-w-md mx-auto">{description}</p>
      {action && <div className="pt-2">{action}</div>}
    </div>
  );
}
