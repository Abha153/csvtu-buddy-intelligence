export function Card({ children, className = "" }) {
  return <div className={`rounded-2xl border border-border bg-surface p-5 shadow-sm ${className}`}>{children}</div>;
}

export function PageHeader({ title, subtitle, action }) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-2xl font-semibold text-ink">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}

export function EmptyState({ icon: Icon, title, subtitle }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-border py-14 text-center">
      {Icon && <Icon size={28} className="mb-3 text-muted" />}
      <p className="text-sm font-medium text-ink-soft">{title}</p>
      {subtitle && <p className="mt-1 text-xs text-muted">{subtitle}</p>}
    </div>
  );
}

export function Button({ children, variant = "primary", className = "", ...props }) {
  const base = "inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed";
  const variants = {
    primary: "bg-brand-500 text-white hover:bg-brand-600",
    secondary: "bg-brand-50 text-brand-600 hover:bg-brand-100",
    ghost: "text-ink-soft hover:bg-bg",
    danger: "bg-danger-500 text-white hover:bg-danger-700",
    success: "bg-success-500 text-white hover:bg-success-700",
  };
  return (
    <button className={`${base} ${variants[variant] || variants.primary} ${className}`} {...props}>
      {children}
    </button>
  );
}

export function Input({ label, className = "", ...props }) {
  return (
    <label className="flex flex-col gap-1.5 text-sm">
      {label && <span className="font-medium text-ink-soft">{label}</span>}
      <input
        className={`rounded-xl border border-border bg-surface px-3.5 py-2.5 text-sm text-ink outline-none focus:border-brand-500 ${className}`}
        {...props}
      />
    </label>
  );
}

export function Select({ label, children, className = "", ...props }) {
  return (
    <label className="flex flex-col gap-1.5 text-sm">
      {label && <span className="font-medium text-ink-soft">{label}</span>}
      <select
        className={`rounded-xl border border-border bg-surface px-3.5 py-2.5 text-sm text-ink outline-none focus:border-brand-500 ${className}`}
        {...props}
      >
        {children}
      </select>
    </label>
  );
}

export function Textarea({ label, className = "", ...props }) {
  return (
    <label className="flex flex-col gap-1.5 text-sm">
      {label && <span className="font-medium text-ink-soft">{label}</span>}
      <textarea
        className={`rounded-xl border border-border bg-surface px-3.5 py-2.5 text-sm text-ink outline-none focus:border-brand-500 ${className}`}
        {...props}
      />
    </label>
  );
}
