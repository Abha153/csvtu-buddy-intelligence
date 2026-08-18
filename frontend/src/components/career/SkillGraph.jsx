import { useState } from "react";
import { Link } from "react-router-dom";
import { X, CheckCircle2, Circle, AlertCircle, Sparkles, Award, Zap } from "lucide-react";
import { Button } from "../Primitives";

const STATUS_STYLES = {
  mastered: { dot: "bg-success-500", ring: "ring-success-500", text: "text-success-700", bg: "bg-success-100", label: "Mastered" },
  learning: { dot: "bg-warning-500", ring: "ring-warning-500", text: "text-warning-700", bg: "bg-warning-100", label: "Learning" },
  missing: { dot: "bg-danger-500", ring: "ring-danger-500", text: "text-danger-700", bg: "bg-danger-100", label: "Missing" },
};

const STATUS_ICON = {
  mastered: CheckCircle2,
  learning: Circle,
  missing: AlertCircle,
};

function groupByCategory(nodes) {
  const categories = nodes
    .filter((n) => n.parent_id === null && n.status !== "role")
    .sort((a, b) => a.order_index - b.order_index);
  const childrenByParent = {};
  nodes.forEach((n) => {
    if (n.parent_id) {
      childrenByParent[n.parent_id] = childrenByParent[n.parent_id] || [];
      childrenByParent[n.parent_id].push(n);
    }
  });
  return categories.map((cat) => ({
    category: cat,
    leaves: (childrenByParent[cat.id] || []).filter((n) => n.status !== "role").sort((a, b) => a.order_index - b.order_index),
    roles: (childrenByParent[cat.id] || []).filter((n) => n.status === "role"),
  }));
}

/**
 * Interactive skill DAG: one row per category (with a connecting spine),
 * each row's leaf skills rendered as clickable chips colored by status.
 * Clicking a leaf opens a detail panel that links to the real 15-Minute
 * Challenge quiz for that node (see pages/student/Challenge.jsx) — the
 * same /student/challenge?node_id=... flow NextBestAction.jsx uses. This
 * used to call careerApi.logPractice() directly, a legacy flat +12% bump
 * with no quiz at all; that endpoint is kept server-side only for backward
 * compatibility, not as something the UI should offer as the primary path.
 */
export default function SkillGraph({ nodes }) {
  const [selected, setSelected] = useState(null);

  const groups = groupByCategory(nodes);
  const roleGroup = groups.find((g) => g.roles.length > 0);

  return (
    <div>
      <div className="flex flex-col">
        {groups.map(({ category, leaves }, idx) => {
          const style = STATUS_STYLES[category.status] || STATUS_STYLES.missing;
          const Icon = STATUS_ICON[category.status] || Circle;
          const isLast = idx === groups.length - 1;
          return (
            <div key={category.id} className="flex gap-4">
              {/* spine */}
              <div className="flex flex-col items-center">
                <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${style.bg} ${style.text}`}>
                  <Icon size={16} />
                </span>
                {!isLast && <span className="my-1 w-px flex-1 bg-border" />}
              </div>

              <div className={`min-w-0 flex-1 ${isLast ? "pb-0" : "pb-5"}`}>
                <div className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5">
                  <p className="font-medium text-ink">{category.name}</p>
                  <span className="font-mono-data text-xs text-muted">
                    {category.proficiency_pct.toFixed(0)}% <span className="text-muted/70">/ {category.required_level.toFixed(0)}% target</span>
                  </span>
                </div>
                <div className="mt-2 flex flex-wrap gap-2">
                  {leaves.map((leaf) => {
                    const leafStyle = STATUS_STYLES[leaf.status] || STATUS_STYLES.missing;
                    return (
                      <button
                        key={leaf.id}
                        onClick={() => {
                          setSelected(leaf);
                          setLastResult(null);
                        }}
                        className={`relative flex items-center gap-1.5 rounded-full border border-border ${leafStyle.bg} px-3 py-1.5 text-xs font-medium ${leafStyle.text} transition-transform hover:scale-[1.03]`}
                      >
                        {leaf.is_recommended_next && (
                          <span className="absolute -right-1 -top-1 flex h-3.5 w-3.5 items-center justify-center rounded-full bg-brand-500 ring-2 ring-surface">
                            <Sparkles size={8} className="text-white" />
                          </span>
                        )}
                        <span className={`h-1.5 w-1.5 rounded-full ${leafStyle.dot}`} />
                        {leaf.name}
                        <span className="font-mono-data opacity-70">{leaf.proficiency_pct.toFixed(0)}%</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {roleGroup && (
        <div className="mt-6 border-t border-border pt-5">
          <p className="mb-3 flex items-center gap-1.5 text-sm font-medium text-ink-soft">
            <Award size={14} className="text-gold-600" /> Where this leads
          </p>
          <div className="flex flex-wrap gap-2">
            {roleGroup.roles.map((role) => (
              <span
                key={role.id}
                className="flex items-center gap-1.5 rounded-lg border border-dashed border-border bg-bg px-3 py-1.5 text-xs font-medium text-ink-soft"
                title={`Overall readiness for this role: ${role.proficiency_pct.toFixed(0)}%`}
              >
                {role.name}
                <span className="font-mono-data text-muted">{role.proficiency_pct.toFixed(0)}%</span>
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Slide-over node detail */}
      {selected && (
        <>
          <div className="fixed inset-0 z-40 bg-black/30" onClick={() => setSelected(null)} />
          <div className="fixed inset-y-0 right-0 z-50 flex w-full max-w-sm flex-col border-l border-border bg-surface p-5 shadow-2xl">
            <div className="mb-4 flex items-start justify-between">
              <div>
                <p className="text-xs font-medium uppercase tracking-wide text-muted">{selected.category}</p>
                <h3 className="font-display text-lg font-semibold text-ink">{selected.name}</h3>
              </div>
              <button onClick={() => setSelected(null)} className="rounded-full p-1.5 text-muted hover:bg-bg">
                <X size={18} />
              </button>
            </div>

            <div className="mb-5 flex items-center gap-4 rounded-xl border border-border p-4">
              <div>
                <p className="font-mono-data text-2xl font-semibold text-ink">{selected.proficiency_pct.toFixed(0)}%</p>
                <p className="text-xs text-muted">your level</p>
              </div>
              <div className="h-8 w-px bg-border" />
              <div>
                <p className="font-mono-data text-2xl font-semibold text-ink-soft">{selected.required_level.toFixed(0)}%</p>
                <p className="text-xs text-muted">target</p>
              </div>
              <span
                className={`ml-auto rounded-full px-2.5 py-1 text-xs font-medium ${
                  (STATUS_STYLES[selected.status] || STATUS_STYLES.missing).bg
                } ${(STATUS_STYLES[selected.status] || STATUS_STYLES.missing).text}`}
              >
                {(STATUS_STYLES[selected.status] || STATUS_STYLES.missing).label}
              </span>
            </div>

            <div className="mb-5">
              <p className="mb-1.5 text-sm font-medium text-ink-soft">Why this matters</p>
              <p className="text-sm text-muted">
                {selected.gap > 0
                  ? `You need ${selected.name} at ${selected.required_level.toFixed(0)}% for this career path — you're currently ${selected.gap.toFixed(0)} points below target.`
                  : `You're already at or above the ${selected.required_level.toFixed(0)}% target for ${selected.name}. Nice work.`}
              </p>
            </div>

            <div className="mb-5">
              <p className="mb-1.5 text-sm font-medium text-ink-soft">Assessment history</p>
              <p className="text-sm text-muted">
                Not tracked over time yet — this panel currently shows your latest logged proficiency only. A full graded-assessment history is planned for a later phase.
              </p>
            </div>

            <div className="mt-auto">
              <Link to={`/student/challenge?node_id=${selected.id}`}>
                <Button className="w-full">
                  <Zap size={16} /> Start 15-min Challenge
                </Button>
              </Link>
              <p className="mt-2 text-center text-[11px] text-muted">
                10 questions on {selected.name} — your mastery gain scales with your score.
              </p>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
