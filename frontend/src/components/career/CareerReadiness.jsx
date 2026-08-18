import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Gauge } from "lucide-react";
import { careerApi } from "../../api/endpoints";
import { useCareer } from "../../context/CareerContext";
import { Card, Button } from "../Primitives";
import ProgressRing from "../ProgressRing";
import Loader from "../Loader";

const LEVEL_STATUS = { excellent: "safe", good: "safe", developing: "warning", early: "critical" };

/**
 * Career Readiness Indicator — a transparent weighted combination of six
 * scores that already exist elsewhere in the app (Skill Passport, Career
 * Skills gap %, Resume, Projects, Interview, GitHub/Portfolio evidence).
 * Deliberately labeled an "indicator", never framed as a prediction of
 * whether the student will get hired — see career_readiness_engine.py.
 */
export default function CareerReadiness() {
  const { selectedTrack, loading: careerLoading } = useCareer();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (careerLoading) return;
    setLoading(true);
    setError(false);
    careerApi
      .readiness()
      .then((res) => setData(res.data))
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  }, [careerLoading]);

  if (careerLoading || loading) {
    return (
      <Card>
        <Loader />
      </Card>
    );
  }

  if (error) {
    return (
      <Card>
        <p className="text-sm font-medium text-ink-soft">Unable to load Career Readiness</p>
        <p className="mt-1 text-sm text-muted">Something went wrong fetching this. Please try refreshing the page.</p>
      </Card>
    );
  }

  if (!selectedTrack) {
    return (
      <Card className="border-dashed">
        <p className="text-sm font-medium text-ink-soft">No career path selected yet</p>
        <p className="mt-1 text-sm text-muted">Choose a career to start building your Career Readiness Indicator.</p>
        <Link to="/student/career">
          <Button className="mt-3" variant="secondary">
            Choose a career
          </Button>
        </Link>
      </Card>
    );
  }

  return (
    <Card>
      <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-brand-600">
        <Gauge size={14} /> Career Readiness Indicator
      </div>
      <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-start">
        <ProgressRing percentage={data.score} status={LEVEL_STATUS[data.level] || "warning"} size={110} strokeWidth={10} />
        <div className="flex-1">
          <p className="text-sm font-medium capitalize text-ink">{data.level}</p>
          <ul className="mt-2 flex flex-col gap-1.5">
            {data.breakdown.map((c) => (
              <li key={c.key} className="flex items-center justify-between gap-3 text-xs">
                <span className="text-muted">
                  {c.label} <span className="text-ink-soft">({c.weight_pct.toFixed(0)}%)</span>
                </span>
                <span className="font-mono-data font-medium text-ink">{c.score_pct.toFixed(0)}%</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
      {data.notes.length > 0 && (
        <ul className="mt-3 flex flex-col gap-1 border-t border-border pt-3">
          {data.notes.map((n) => (
            <li key={n} className="text-xs text-muted">
              {n}
            </li>
          ))}
        </ul>
      )}
      <p className="mt-3 text-[11px] text-muted">A readiness indicator, not a guarantee of employment outcomes.</p>
    </Card>
  );
}
