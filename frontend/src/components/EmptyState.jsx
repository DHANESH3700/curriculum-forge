export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="glass-panel rounded-2xl p-10 text-center flex flex-col items-center justify-center border-dashed border-slate-700/80">
      {Icon && (
        <div className="h-12 w-12 rounded-xl bg-purple-500/10 border border-purple-500/30 flex items-center justify-center text-purple-400 mb-4">
          <Icon className="h-6 w-6" />
        </div>
      )}
      <h3 className="text-lg font-semibold text-white">{title}</h3>
      {description && (
        <p className="mt-1.5 text-sm text-slate-400 max-w-md">{description}</p>
      )}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
