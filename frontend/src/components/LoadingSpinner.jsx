import { Loader2 } from 'lucide-react';

export function LoadingSpinner({ label = 'Loading...', fullScreen = false }) {
  const content = (
    <div className="flex flex-col items-center justify-center gap-3 py-8 text-slate-300">
      <div className="relative flex items-center justify-center">
        <div className="absolute h-10 w-10 rounded-full bg-purple-500/20 blur-md" />
        <Loader2 className="h-7 w-7 animate-spin text-purple-400 relative" />
      </div>
      {label && <p className="text-sm font-medium text-slate-400">{label}</p>}
    </div>
  );

  if (fullScreen) {
    return (
      <div className="min-h-screen bg-obsidian flex items-center justify-center">
        {content}
      </div>
    );
  }
  return content;
}
