export default function StatCard({ icon: Icon, label, value, tone = "brand", hint }) {
  const toneClasses = {
    brand: "bg-brand-50 text-brand-600",
    gold: "bg-gold-100 text-gold-600",
    success: "bg-success-100 text-success-700",
    warning: "bg-warning-100 text-warning-700",
    danger: "bg-danger-100 text-danger-700",
  };

  return (
    <div className="rounded-2xl border border-border bg-surface p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium text-muted">{label}</span>
        {Icon && (
          <span className={`rounded-lg p-2 ${toneClasses[tone] || toneClasses.brand}`}>
            <Icon size={16} />
          </span>
        )}
      </div>
      <div className="mt-3 font-mono-data text-2xl font-semibold text-ink">{value}</div>
      {hint && <div className="mt-1 text-xs text-muted">{hint}</div>}
    </div>
  );
}
