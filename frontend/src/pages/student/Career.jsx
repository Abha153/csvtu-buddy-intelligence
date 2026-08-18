import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, ExternalLink, Rocket, Target } from "lucide-react";
import { careerApi, opportunitiesApi } from "../../api/endpoints";
import { useCareer } from "../../context/CareerContext";
import { PageHeader, Card, Button, EmptyState } from "../../components/Primitives";
import NextBestAction from "../../components/career/NextBestAction";
import SkillGraph from "../../components/career/SkillGraph";
import Loader from "../../components/Loader";

const TABS = [
  { id: "overview", label: "🎯 Overview" },
  { id: "roadmap", label: "🧭 Roadmap" },
  { id: "skill-graph", label: "🧠 Skill Graph" },
  { id: "skill-gap", label: "📊 Skill Gap" },
];

// ---------------------------------------------------------------------------
// Career picker — shown when nothing is selected yet. Same grid a student
// can always get back to via the header "Change Career" switcher, so
// picking Cybersecurity here never becomes a permanent, unswitchable choice.
// ---------------------------------------------------------------------------
function CareerPicker() {
  const { tracks, switchCareer, loading } = useCareer();
  const [picking, setPicking] = useState(null);

  if (loading) return <Loader full />;

  async function handlePick(trackId) {
    setPicking(trackId);
    try {
      await switchCareer(trackId);
    } finally {
      setPicking(null);
    }
  }

  return (
    <div>
      <PageHeader title="Explore Your Future" subtitle="Choose a career path to unlock a skill graph, roadmap, and personalized recommendations. You can switch any time." />
      {tracks.length === 0 ? (
        <EmptyState icon={Target} title="No career tracks available yet" subtitle="Ask an admin to add tracks." />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {tracks.map((t) => (
            <Card key={t.id} className="flex flex-col justify-between">
              <div>
                <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-xl">{t.icon}</div>
                <p className="font-display text-base font-semibold text-ink">{t.name}</p>
                <p className="mt-1 text-sm text-muted">{t.description}</p>
              </div>
              <Button className="mt-4 w-full" disabled={picking === t.id} onClick={() => handlePick(t.id)}>
                {picking === t.id ? "Setting up…" : "Choose this path"}
              </Button>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Roadmap tab — semester-wise milestones (existing engine, unchanged logic)
// ---------------------------------------------------------------------------
function RoadmapTab({ roadmap }) {
  if (!roadmap) return <Loader />;
  return (
    <div className="flex flex-col gap-4">
      {roadmap.milestones.map((m, idx) => (
        <Card key={m.milestone.id} className={m.is_current_or_past ? "" : "opacity-70"}>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
            <div className="flex gap-3">
              <div
                className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs font-semibold ${
                  m.is_current_or_past ? "bg-brand-500 text-white" : "bg-bg text-muted"
                }`}
              >
                {idx + 1}
              </div>
              <div>
                <p className="font-medium text-ink">
                  Semester {m.milestone.semester} · {m.milestone.title}
                </p>
                <p className="mt-1 text-sm text-muted">{m.milestone.description}</p>
              </div>
            </div>
            <div className="text-right">
              <p className="font-mono-data text-lg font-semibold text-ink">{m.skill_match_percentage}%</p>
              <p className="text-xs text-muted">skills matched</p>
            </div>
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            {m.matched_skills.map((s) => (
              <span key={s} className="flex items-center gap-1 rounded-full bg-success-100 px-2.5 py-1 text-xs text-success-700">
                <CheckCircle2 size={11} /> {s}
              </span>
            ))}
            {m.missing_skills.map((s) => (
              <span key={s} className="rounded-full bg-bg px-2.5 py-1 text-xs text-muted">
                {s}
              </span>
            ))}
          </div>
        </Card>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Skill Gap tab — flat table, largest gap first
// ---------------------------------------------------------------------------
function SkillGapTab({ gap }) {
  if (!gap) return <Loader />;
  return (
    <div>
      <Card className="mb-4">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-muted">Overall readiness for this path</p>
            <p className="font-mono-data text-3xl font-semibold text-ink">{gap.overall_readiness_pct.toFixed(0)}%</p>
          </div>
          <p className="max-w-[55%] text-right text-sm text-muted">
            You're {gap.overall_gap_pct.toFixed(0)} points away from being fully on target across every skill in this path.
          </p>
        </div>
      </Card>

      <Card className="overflow-x-auto">
        <table className="w-full min-w-[480px] text-left text-sm">
          <thead>
            <tr className="border-b border-border text-xs uppercase tracking-wide text-muted">
              <th className="pb-2 font-medium">Skill</th>
              <th className="pb-2 font-medium">Category</th>
              <th className="pb-2 text-right font-medium">Required</th>
              <th className="pb-2 text-right font-medium">Yours</th>
              <th className="pb-2 text-right font-medium">Gap</th>
            </tr>
          </thead>
          <tbody>
            {gap.rows.map((r) => (
              <tr key={r.node_id} className="border-b border-border last:border-0">
                <td className="py-2.5 font-medium text-ink">{r.name}</td>
                <td className="py-2.5 text-muted">{r.category}</td>
                <td className="py-2.5 text-right font-mono-data text-ink-soft">{r.required_level.toFixed(0)}%</td>
                <td className="py-2.5 text-right font-mono-data text-ink-soft">{r.proficiency_pct.toFixed(0)}%</td>
                <td className={`py-2.5 text-right font-mono-data font-semibold ${r.gap > 0 ? "text-danger-700" : "text-success-700"}`}>
                  {r.gap > 0 ? `\u2212${r.gap.toFixed(0)}` : "0"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Overview tab
// ---------------------------------------------------------------------------
function OverviewTab({ track, gap }) {
  const [opportunities, setOpportunities] = useState(null);

  useEffect(() => {
    opportunitiesApi
      .matched()
      .then((res) => setOpportunities(res.data.slice(0, 3)))
      .catch(() => setOpportunities([]));
  }, []);

  return (
    <div className="flex flex-col gap-4">
      <NextBestAction />

      {gap && (
        <Card>
          <p className="text-sm font-medium text-ink-soft">Readiness for {track.name}</p>
          <div className="mt-2 flex items-center gap-3">
            <p className="font-mono-data text-3xl font-semibold text-ink">{gap.overall_readiness_pct.toFixed(0)}%</p>
            <div className="h-2 flex-1 overflow-hidden rounded-full bg-bg">
              <div className="h-full rounded-full bg-brand-500" style={{ width: `${Math.min(100, gap.overall_readiness_pct)}%` }} />
            </div>
          </div>
        </Card>
      )}

      <Card>
        <div className="mb-3 flex items-center justify-between">
          <p className="flex items-center gap-1.5 font-display text-base font-semibold text-ink">
            <Rocket size={16} className="text-brand-500" /> Recommended Opportunities
          </p>
          <a href="/student/opportunities" className="text-xs font-medium text-brand-600 hover:underline">
            View all →
          </a>
        </div>
        {opportunities === null ? (
          <Loader />
        ) : opportunities.length === 0 ? (
          <p className="text-sm text-muted">No matches yet — add more skills to your profile to unlock recommendations.</p>
        ) : (
          <div className="flex flex-col divide-y divide-border">
            {opportunities.map(({ opportunity, match_percentage }) => (
              <div key={opportunity.id} className="flex items-center justify-between gap-3 py-2.5">
                <div>
                  <p className="text-sm font-medium text-ink">{opportunity.title}</p>
                  <p className="text-xs text-muted capitalize">{opportunity.type}</p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-mono-data text-sm font-semibold text-brand-600">{match_percentage}%</span>
                  {opportunity.link && (
                    <a href={opportunity.link} target="_blank" rel="noreferrer" className="text-muted hover:text-brand-600">
                      <ExternalLink size={14} />
                    </a>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------
export default function StudentCareer() {
  const { selectedTrack, loading: careerLoading } = useCareer();
  const [tab, setTab] = useState("overview");
  const [roadmap, setRoadmap] = useState(null);
  const [graph, setGraph] = useState(null);
  const [gap, setGap] = useState(null);

  const loadDetail = useCallback(() => {
    if (!selectedTrack) return;
    careerApi.myRoadmap().then((res) => setRoadmap(res.data)).catch(() => setRoadmap(null));
    careerApi.skillGraph(selectedTrack.id).then((res) => setGraph(res.data)).catch(() => setGraph(null));
    careerApi.skillGap(selectedTrack.id).then((res) => setGap(res.data)).catch(() => setGap(null));
  }, [selectedTrack]);

  useEffect(() => {
    loadDetail();
  }, [loadDetail]);

  if (careerLoading) return <Loader full />;
  if (!selectedTrack) return <CareerPicker />;

  return (
    <div>
      <PageHeader
        title={
          <span className="flex items-center gap-2">
            <span className="text-2xl">{selectedTrack.icon}</span> {selectedTrack.name}
          </span>
        }
        subtitle={selectedTrack.description}
      />

      <div className="mb-6 flex gap-1 overflow-x-auto rounded-xl border border-border bg-surface p-1">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`shrink-0 rounded-lg px-3.5 py-2 text-sm font-medium transition-colors ${
              tab === t.id ? "bg-brand-500 text-white" : "text-ink-soft hover:bg-bg"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "overview" && <OverviewTab track={selectedTrack} gap={gap} />}
      {tab === "roadmap" && <RoadmapTab roadmap={roadmap} />}
      {tab === "skill-graph" &&
        (graph ? (
          <Card>
            <SkillGraph nodes={graph.nodes} />
          </Card>
        ) : (
          <Loader full />
        ))}
      {tab === "skill-gap" && <SkillGapTab gap={gap} />}
    </div>
  );
}
