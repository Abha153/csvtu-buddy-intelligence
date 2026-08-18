import { useEffect, useState } from "react";
import { CheckCircle2, Circle, ListChecks } from "lucide-react";
import { careerApi } from "../../api/endpoints";
import { Card } from "../Primitives";
import Loader from "../Loader";

/**
 * Weekly Mission — a small real checklist for the current week. Every
 * item's progress is computed live server-side from actual evidence rows
 * (challenge attempts, interviews, resume updates, GitHub/JD analyses) —
 * see weekly_mission_engine.py. Nothing here is a client-side fake tick.
 */
export default function WeeklyMission() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    setLoading(true);
    setError(false);
    careerApi
      .weeklyMission()
      .then((res) => setData(res.data))
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  }, []);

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
        <p className="text-sm font-medium text-ink-soft">Unable to load Weekly Mission</p>
        <p className="mt-1 text-sm text-muted">Something went wrong fetching this. Please try refreshing the page.</p>
      </Card>
    );
  }

  return (
    <Card>
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-brand-600">
          <ListChecks size={14} /> Weekly Mission
        </div>
        <span className="font-mono-data text-xs font-medium text-ink-soft">
          {data.completed_count}/{data.total_count} complete
        </span>
      </div>
      <ul className="flex flex-col gap-2">
        {data.items.map((item) => (
          <li key={item.key} className="flex items-start gap-2">
            {item.is_complete ? (
              <CheckCircle2 size={16} className="mt-0.5 shrink-0 text-success-500" />
            ) : (
              <Circle size={16} className="mt-0.5 shrink-0 text-muted" />
            )}
            <div className="flex-1">
              <p className={`text-sm ${item.is_complete ? "text-ink line-through decoration-muted/50" : "text-ink"}`}>
                {item.title}
              </p>
              {!item.is_complete && item.target > 1 && (
                <p className="text-xs text-muted">
                  {item.progress} / {item.target}
                </p>
              )}
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}
