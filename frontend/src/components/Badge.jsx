const STYLES = {
  // Attendance / risk status
  safe: "bg-success-100 text-success-700",
  low: "bg-success-100 text-success-700",
  warning: "bg-warning-100 text-warning-700",
  medium: "bg-warning-100 text-warning-700",
  critical: "bg-danger-100 text-danger-700",
  high: "bg-danger-100 text-danger-700",

  // Dispute / feedback status
  pending: "bg-warning-100 text-warning-700",
  open: "bg-warning-100 text-warning-700",
  in_review: "bg-brand-100 text-brand-700",
  approved: "bg-success-100 text-success-700",
  resolved: "bg-success-100 text-success-700",
  rejected: "bg-danger-100 text-danger-700",

  // Notice categories
  exam: "bg-brand-100 text-brand-700",
  fee: "bg-warning-100 text-warning-700",
  result: "bg-success-100 text-success-700",
  circular: "bg-gold-100 text-gold-600",
  general: "bg-gray-100 text-gray-700",

  // Skill Passport evidence status
  verified: "bg-success-100 text-success-700",
  supported: "bg-brand-100 text-brand-700",
  needs_improvement: "bg-warning-100 text-warning-700",
  inferred: "bg-gold-100 text-gold-600",
  missing: "bg-gray-100 text-gray-700",
};

export default function Badge({ value, label }) {
  const key = String(value || "").toLowerCase();
  const cls = STYLES[key] || "bg-gray-100 text-gray-700";
  const text = label || key.replace("_", " ");
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium capitalize ${cls}`}>
      {text}
    </span>
  );
}
