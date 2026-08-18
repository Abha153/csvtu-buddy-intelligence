import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Award,
  RefreshCcw,
  ShieldCheck,
  TrendingUp,
  AlertTriangle,
  FileSearch,
  FolderGit,
  FileText,
  MessageSquare,
  Target,
  Clock,
  ChevronRight,
} from "lucide-react";
import { skillPassportApi } from "../../api/endpoints";
import { PageHeader, Card, Button, EmptyState } from "../../components/Primitives";
import StatCard from "../../components/StatCard";
import ProgressRing from "../../components/ProgressRing";
import Badge from "../../components/Badge";
import Loader from "../../components/Loader";

const SOURCE_ICON = { challenge: Award, interview: MessageSquare, github: FolderGit, resume: FileText };
const SOURCE_LABEL = { challenge: "Challenge", interview: "Mock Interview", github: "GitHub", resume: "Resume" };

function ScoreRingStatus(score) {
  if (score >= 70) return "safe";
  if (score >= 40) return "warning";
  return "critical";
}

// ---------------------------------------------------------------------------
function SkillCard({ skill, selected, onSelect }) {
  return (
    <button
      onClick={() => onSelect(skill.node_id)}
      className={`flex w-full items-center gap-4 rounded-2xl border p-4 text-left transition-colors ${
        selected ? "border-brand-500 bg-brand-50" : "border-border bg-surface hover:bg-bg"
      }`}
    >
      <ProgressRing percentage={skill.score} status={ScoreRingStatus(skill.score)} size={56} strokeWidth={6} />
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <p className="truncate font-medium text-ink">{skill.name}</p>
          <Badge value={skill.status} />
        </div>
        <p className="mt-0.5 text-xs text-muted">{skill.category}</p>
        <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-muted">
          <span className="capitalize">{skill.proficiency_level}</span>
          <span>Confidence {skill.confidence.toFixed(0)}%</span>
          <span>
            {skill.evidence_count} evidence point{skill.evidence_count !== 1 ? "s" : ""}
          </span>
        </div>
      </div>
      <ChevronRight size={16} className="shrink-0 text-muted" />
    </button>
  );
}

// ---------------------------------------------------------------------------
function SkillDetailPanel({ nodeId }) {
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    setDetail(null);
    skillPassportApi
      .skillDetail(nodeId)
      .then((res) => {
        if (!cancelled) setDetail(res.data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.response?.data?.detail || "Couldn't load this skill's details.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [nodeId]);

  if (loading) {
    return (
      <Card>
        <Loader />
      </Card>
    );
  }
  if (error) {
    return (
      <Card>
        <p className="text-sm text-danger-700">{error}</p>
      </Card>
    );
  }
  if (!detail) return null;

  return (
    <Card>
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-display text-lg font-semibold text-ink">{detail.name}</p>
          <p className="text-xs text-muted">{detail.category}</p>
        </div>
        <Badge value={detail.status} />
      </div>

      <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl bg-bg p-3 text-center">
          <p className="font-mono-data text-lg font-semibold text-ink">{detail.score.toFixed(0)}%</p>
          <p className="text-[11px] text-muted">Score</p>
        </div>
        <div className="rounded-xl bg-bg p-3 text-center">
          <p className="font-mono-data text-lg font-semibold text-ink capitalize">{detail.proficiency_level}</p>
          <p className="text-[11px] text-muted">Level</p>
        </div>
        <div className="rounded-xl bg-bg p-3 text-center">
          <p className="font-mono-data text-lg font-semibold text-ink">{detail.confidence.toFixed(0)}%</p>
          <p className="text-[11px] text-muted">Confidence</p>
        </div>
        <div className="rounded-xl bg-bg p-3 text-center">
          <p className="font-mono-data text-lg font-semibold text-ink">{detail.evidence_count}</p>
          <p className="text-[11px] text-muted">Evidence</p>
        </div>
      </div>

      <div className="mt-5 rounded-xl bg-brand-50 p-3.5 text-sm text-brand-700">
        <p className="flex items-start gap-2">
          <Target size={15} className="mt-0.5 shrink-0" />
          {detail.recommended_action}
        </p>
      </div>

      <div className="mt-5">
        <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Score explanation</p>
        {detail.contributions.length === 0 ? (
          <p className="text-sm text-muted">No evidence contributed to this score yet.</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {detail.contributions.map((c, i) => {
              const Icon = SOURCE_ICON[c.source] || FileSearch;
              return (
                <li key={i} className="flex items-start gap-2.5 rounded-xl border border-border p-3">
                  <Icon size={15} className="mt-0.5 shrink-0 text-brand-500" />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-medium text-ink-soft">{SOURCE_LABEL[c.source] || c.source}</span>
                      <span className="shrink-0 font-mono-data text-xs text-muted">
                        {c.strength.toFixed(0)}% · weight {c.weight.toFixed(2)}
                      </span>
                    </div>
                    <p className="mt-0.5 text-sm text-ink-soft">{c.detail}</p>
                    {c.occurred_at && <p className="mt-0.5 text-[11px] text-muted">{new Date(c.occurred_at).toLocaleDateString()}</p>}
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {detail.missing_evidence_sources.length > 0 && (
        <div className="mt-4">
          <p className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-muted">No evidence yet from</p>
          <div className="flex flex-wrap gap-1.5">
            {detail.missing_evidence_sources.map((s) => (
              <span key={s} className="rounded-full bg-bg px-2.5 py-1 text-xs text-muted">
                {SOURCE_LABEL[s] || s}
              </span>
            ))}
          </div>
        </div>
      )}

      {detail.score_history.length > 1 && (
        <div className="mt-5">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Progress over time</p>
          <div className="flex items-end gap-1.5">
            {detail.score_history.map((h, i) => (
              <div key={i} className="flex flex-1 flex-col items-center gap-1">
                <div className="w-full rounded-t bg-brand-200" style={{ height: `${Math.max(4, h.score)}px` }} title={`${h.score}%`} />
                <span className="text-[9px] text-muted">{new Date(h.recorded_at).toLocaleDateString(undefined, { month: "short", day: "numeric" })}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  );
}

// ---------------------------------------------------------------------------
function GapsSection({ gaps }) {
  if (!gaps) return null;
  const hasAny =
    gaps.missing_skills.length ||
    gaps.weak_skills.length ||
    gaps.insufficient_evidence_skills.length ||
    gaps.high_value_missing_from_jd.length;

  if (!hasAny) {
    return (
      <Card>
        <p className="text-sm text-muted">No significant skill gaps right now — nice work.</p>
      </Card>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      {gaps.high_value_missing_from_jd.length > 0 && (
        <Card>
          <p className="mb-3 flex items-center gap-2 text-sm font-semibold text-ink">
            <FileSearch size={15} className="text-brand-500" /> High-value skills from job descriptions you've analyzed
          </p>
          <ul className="flex flex-col gap-2">
            {gaps.high_value_missing_from_jd.map((g) => (
              <li key={g.node_id} className="flex items-center justify-between rounded-xl border border-border p-3 text-sm">
                <span className="font-medium text-ink-soft">{g.name}</span>
                <Badge value={g.status_at_analysis === "missing" ? "missing" : "needs_improvement"} label={g.status_at_analysis} />
              </li>
            ))}
          </ul>
        </Card>
      )}

      {(gaps.missing_skills.length > 0 || gaps.weak_skills.length > 0) && (
        <Card>
          <p className="mb-3 flex items-center gap-2 text-sm font-semibold text-ink">
            <AlertTriangle size={15} className="text-warning-500" /> Skills to focus on next
          </p>
          <ul className="flex flex-col gap-2">
            {[...gaps.missing_skills, ...gaps.weak_skills].map((g) => {
              const rec = gaps.recommendations.find((r) => r.node_id === g.node_id);
              return (
                <li key={g.node_id} className="rounded-xl border border-border p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-medium text-ink-soft">{g.name}</span>
                    <span className="font-mono-data text-xs text-muted">
                      {g.score.toFixed(0)}% / {g.required_level.toFixed(0)}% target
                    </span>
                  </div>
                  {rec && <p className="mt-1 text-xs text-muted">{rec.text}</p>}
                </li>
              );
            })}
          </ul>
        </Card>
      )}

      {gaps.insufficient_evidence_skills.length > 0 && (
        <Card>
          <p className="mb-3 flex items-center gap-2 text-sm font-semibold text-ink">
            <ShieldCheck size={15} className="text-muted" /> Needs more evidence
          </p>
          <div className="flex flex-wrap gap-1.5">
            {gaps.insufficient_evidence_skills.map((g) => (
              <span key={g.node_id} className="rounded-full bg-bg px-2.5 py-1 text-xs text-ink-soft">
                {g.name} ({g.evidence_count})
              </span>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
function TimelineSection({ events }) {
  if (!events || events.length === 0) {
    return (
      <Card>
        <p className="text-sm text-muted">No recent evidence events yet.</p>
      </Card>
    );
  }
  return (
    <Card>
      <ul className="flex flex-col gap-3">
        {events.slice(0, 12).map((e, i) => {
          const Icon = SOURCE_ICON[e.source] || Clock;
          return (
            <li key={i} className="flex items-start gap-3">
              <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand-50 text-brand-500">
                <Icon size={13} />
              </span>
              <div className="min-w-0 flex-1">
                <p className="text-sm text-ink-soft">
                  <span className="font-medium text-ink">{e.skill_name}</span> — {e.detail}
                </p>
                <p className="text-[11px] text-muted">{new Date(e.occurred_at).toLocaleDateString()}</p>
              </div>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}

// ---------------------------------------------------------------------------
export default function SkillPassport() {
  const [passport, setPassport] = useState(null);
  const [gaps, setGaps] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [recalculating, setRecalculating] = useState(false);
  const [recalcMessage, setRecalcMessage] = useState(null);
  const [selectedNodeId, setSelectedNodeId] = useState(null);
  const [tab, setTab] = useState("skills"); // skills | gaps | timeline

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [passportRes, gapsRes, timelineRes] = await Promise.all([
        skillPassportApi.get(),
        skillPassportApi.gaps(),
        skillPassportApi.timeline(30),
      ]);
      setPassport(passportRes.data);
      setGaps(gapsRes.data);
      setTimeline(timelineRes.data);
      if (passportRes.data.skills.length > 0 && !selectedNodeId) {
        setSelectedNodeId(passportRes.data.skills[0].node_id);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Couldn't load your Skill Passport right now.");
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function handleRecalculate() {
    setRecalculating(true);
    setRecalcMessage(null);
    setError(null);
    try {
      const res = await skillPassportApi.recalculate();
      setPassport(res.data);
      const [gapsRes, timelineRes] = await Promise.all([skillPassportApi.gaps(), skillPassportApi.timeline(30)]);
      setGaps(gapsRes.data);
      setTimeline(timelineRes.data);
      setRecalcMessage("Passport recalculated.");
    } catch (err) {
      setError(err.response?.data?.detail || "Recalculation failed — try again in a moment.");
    } finally {
      setRecalculating(false);
      setTimeout(() => setRecalcMessage(null), 4000);
    }
  }

  const recalcAction = (
    <Button variant="secondary" onClick={handleRecalculate} disabled={recalculating || loading}>
      <RefreshCcw size={14} className={recalculating ? "animate-spin" : ""} />
      {recalculating ? "Recalculating…" : "Recalculate"}
    </Button>
  );

  if (loading) {
    return (
      <div>
        <PageHeader title="Skill Passport" subtitle="Your evidence-backed skill profile." />
        <Loader full />
      </div>
    );
  }

  if (error && !passport) {
    return (
      <div>
        <PageHeader title="Skill Passport" subtitle="Your evidence-backed skill profile." action={recalcAction} />
        <Card>
          <p className="text-sm text-danger-700">{error}</p>
          <Button className="mt-3" variant="ghost" onClick={load}>
            Try again
          </Button>
        </Card>
      </div>
    );
  }

  if (!passport.overview.has_track) {
    return (
      <div>
        <PageHeader title="Skill Passport" subtitle="Your evidence-backed skill profile." />
        <EmptyState
          icon={Target}
          title="Pick a career track to start your Skill Passport"
          subtitle={passport.note || "Head to Career Hub and choose a path — your passport will build itself from what you do."}
        />
        <Link to="/student/career" className="mx-auto mt-4 block w-fit">
          <Button>Go to Career Hub</Button>
        </Link>
      </div>
    );
  }

  const { overview, skills } = passport;

  return (
    <div>
      <PageHeader
        title="Skill Passport"
        subtitle={passport.track_name ? `${passport.track_name} — evidence-backed skill profile.` : "Your evidence-backed skill profile."}
        action={recalcAction}
      />

      {recalcMessage && <div className="mb-4 rounded-xl bg-success-100 p-3 text-center text-sm text-success-700">{recalcMessage}</div>}
      {error && <div className="mb-4 rounded-xl bg-danger-100 p-3 text-center text-sm text-danger-700">{error}</div>}

      {skills.length === 0 ? (
        <EmptyState
          icon={Award}
          title="No evidence yet"
          subtitle={
            passport.note ||
            "Complete a 15-min challenge, a mock interview, or add resume/GitHub details to start building your passport."
          }
        />
      ) : (
        <>
          <div className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
            <StatCard icon={Award} label="Overall score" value={`${overview.overall_score.toFixed(0)}%`} tone="brand" />
            <StatCard icon={ShieldCheck} label="Verified skills" value={overview.strong_skills_count} tone="success" />
            <StatCard icon={AlertTriangle} label="Needs improvement" value={overview.needs_improvement_count} tone="warning" />
            <StatCard icon={FileSearch} label="Evidence-backed" value={overview.evidence_backed_count} tone="brand" />
            <StatCard icon={TrendingUp} label="Improved this week" value={overview.recently_improved_count} tone="success" />
          </div>

          <div className="mb-4 flex gap-1.5 border-b border-border">
            {[
              { id: "skills", label: `Skills (${skills.length})` },
              { id: "gaps", label: "Gaps & Recommendations" },
              { id: "timeline", label: "Evidence Timeline" },
            ].map((t) => (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`rounded-t-lg px-3.5 py-2 text-sm font-medium transition-colors ${
                  tab === t.id ? "border-b-2 border-brand-500 text-brand-600" : "text-muted hover:text-ink-soft"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          {tab === "skills" && (
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
              <div className="flex flex-col gap-2.5">
                {skills.map((s) => (
                  <SkillCard key={s.node_id} skill={s} selected={s.node_id === selectedNodeId} onSelect={setSelectedNodeId} />
                ))}
              </div>
              <div className="lg:sticky lg:top-4 lg:self-start">{selectedNodeId && <SkillDetailPanel nodeId={selectedNodeId} />}</div>
            </div>
          )}

          {tab === "gaps" && <GapsSection gaps={gaps} />}

          {tab === "timeline" && <TimelineSection events={timeline} />}
        </>
      )}
    </div>
  );
}
