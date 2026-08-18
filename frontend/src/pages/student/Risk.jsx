import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { riskApi } from "../../api/endpoints";
import { PageHeader, Card, Button } from "../../components/Primitives";
import ProgressRing from "../../components/ProgressRing";
import Badge from "../../components/Badge";
import Loader from "../../components/Loader";

export default function StudentRisk() {
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [recomputing, setRecomputing] = useState(false);

  function load() {
    setLoading(true);
    riskApi
      .me()
      .then((res) => setOverview(res.data))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  async function recompute() {
    setRecomputing(true);
    try {
      const res = await riskApi.recompute();
      setOverview(res.data);
    } finally {
      setRecomputing(false);
    }
  }

  if (loading) return <Loader full />;

  return (
    <div>
      <PageHeader
        title="Academic Risk Predictor"
        subtitle="Combines attendance, marks, and assignment completion into an early at-risk warning."
        action={
          <Button variant="secondary" onClick={recompute} disabled={recomputing}>
            <RefreshCw size={15} className={recomputing ? "animate-spin" : ""} />
            {recomputing ? "Recomputing…" : "Recompute now"}
          </Button>
        }
      />

      <Card className="mb-6 flex items-center gap-4">
        <ProgressRing percentage={overview.overall_risk_score} status={overview.overall_risk_level} size={100} strokeWidth={10} />
        <div>
          <p className="font-display text-lg font-semibold text-ink capitalize">{overview.overall_risk_level} overall risk</p>
          <p className="text-sm text-muted">Score is a weighted blend of attendance (40%), marks (40%), and assignments (20%).</p>
        </div>
      </Card>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {overview.subjects.map((s) => (
          <Card key={s.subject_id}>
            <div className="flex items-center justify-between">
              <p className="font-medium text-ink">{s.subject_name}</p>
              <Badge value={s.risk_level} />
            </div>
            <div className="mt-4 flex items-center gap-4">
              <ProgressRing percentage={s.risk_score} status={s.risk_level} size={64} strokeWidth={6} />
              <div className="flex-1 space-y-1.5 text-xs text-ink-soft">
                <div className="flex justify-between">
                  <span>Attendance</span>
                  <span className="font-mono-data">{s.factors.attendance_percentage}%</span>
                </div>
                <div className="flex justify-between">
                  <span>Marks average</span>
                  <span className="font-mono-data">{s.factors.marks_average_percentage}%</span>
                </div>
                <div className="flex justify-between">
                  <span>Assignments done</span>
                  <span className="font-mono-data">{s.factors.assignment_completion_percentage}%</span>
                </div>
              </div>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
