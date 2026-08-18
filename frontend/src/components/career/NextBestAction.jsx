import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Sparkles, Zap } from "lucide-react";
import { careerApi } from "../../api/endpoints";
import { useCareer } from "../../context/CareerContext";
import { Card, Button } from "../Primitives";
import Loader from "../Loader";

/**
 * "Your Next Best Action" — the single highest-priority skill to work on
 * right now, picked deterministically by the backend (largest gap in the
 * earliest incomplete category). One card, one action, no dashboard
 * overload. Reused on the student Dashboard and inside the Career Hub.
 *
 * "Start 15-min Challenge" navigates to the real quiz flow at
 * /student/challenge?node_id=... (see pages/student/Challenge.jsx) rather
 * than calling careerApi.logPractice() directly — that endpoint is now a
 * flat-bump fallback only, kept for backward compatibility, not the primary
 * path for earning mastery.
 */
export default function NextBestAction({ compact = false }) {
  const { selectedTrack, loading: careerLoading } = useCareer();
  const [nba, setNba] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    if (!selectedTrack) {
      setLoading(false);
      return;
    }
    setLoading(true);
    careerApi
      .nextBestAction()
      .then((res) => setNba(res.data))
      .catch(() => setNba(null))
      .finally(() => setLoading(false));
  }, [selectedTrack]);

  useEffect(() => {
    if (!careerLoading) load();
  }, [careerLoading, load]);

  if (careerLoading || loading) {
    return (
      <Card>
        <Loader />
      </Card>
    );
  }

  if (!selectedTrack) {
    return (
      <Card className="border-dashed">
        <p className="text-sm font-medium text-ink-soft">Pick a career to get your first recommendation</p>
        <p className="mt-1 text-sm text-muted">Your Next Best Action shows up here once you've chosen a career path.</p>
        <Link to="/student/career">
          <Button className="mt-3" variant="secondary">
            Choose a career
          </Button>
        </Link>
      </Card>
    );
  }

  if (!nba || !nba.node_id) {
    return (
      <Card className="border-gold-400/40 bg-gold-100/40">
        <p className="flex items-center gap-2 text-sm font-medium text-ink">
          <Sparkles size={16} className="text-gold-600" /> You're on track
        </p>
        <p className="mt-1 text-sm text-muted">
          {nba?.why || "Every skill in this path is currently at or above its required level."}
        </p>
      </Card>
    );
  }

  return (
    <Card className="border-gold-400/40 bg-gold-100/30">
      <div className="mb-1 flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-gold-600">
        <Zap size={14} /> Your Next Best Action
        {nba.is_prerequisite && (
          <span className="rounded-full bg-gold-500/15 px-2 py-0.5 text-[10px] font-semibold normal-case tracking-normal text-gold-700">
            Foundation skill
          </span>
        )}
      </div>
      <p className="font-display text-lg font-semibold text-ink">{nba.title}</p>
      <p className="mt-1 text-sm text-muted">{nba.why}</p>

      {!compact && (
        <div className="mt-3 flex items-center gap-2 text-xs text-muted">
          <span className="rounded-full bg-surface px-2.5 py-1 font-medium text-gold-600">up to +{nba.reward_xp} XP</span>
          <span>{nba.category}</span>
        </div>
      )}

      <Link to={`/student/challenge?node_id=${nba.node_id}`}>
        <Button className="mt-4 w-full">Start 15-min Challenge</Button>
      </Link>
    </Card>
  );
}
