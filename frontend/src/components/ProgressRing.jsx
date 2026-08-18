const STATUS_COLOR = {
  safe: "var(--color-success-500)",
  low: "var(--color-success-500)",
  warning: "var(--color-warning-500)",
  medium: "var(--color-warning-500)",
  critical: "var(--color-danger-500)",
  high: "var(--color-danger-500)",
};

/**
 * Circular progress ring — the recurring visual motif for every percentage
 * shown in the app (attendance %, risk score, skill match %). Deliberately
 * used everywhere a percentage appears so the eye learns to read it once.
 */
export default function ProgressRing({ percentage = 0, status = "safe", size = 96, strokeWidth = 9, label, sublabel }) {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, percentage));
  const offset = circumference - (clamped / 100) * circumference;
  const color = STATUS_COLOR[status] || "var(--color-brand-500)";

  return (
    <div className="relative inline-flex flex-col items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} stroke="var(--color-border)" strokeWidth={strokeWidth} fill="none" />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={color}
          strokeWidth={strokeWidth}
          fill="none"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 0.6s ease" }}
        />
      </svg>
      <div className="absolute flex flex-col items-center justify-center">
        <span className="font-mono-data text-xl font-semibold text-ink">{clamped.toFixed(0)}%</span>
        {sublabel && <span className="text-[10px] text-muted">{sublabel}</span>}
      </div>
      {label && <span className="mt-2 text-xs font-medium text-ink-soft">{label}</span>}
    </div>
  );
}
