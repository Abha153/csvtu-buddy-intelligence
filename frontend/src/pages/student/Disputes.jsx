import { useEffect, useState } from "react";
import { AlertTriangle } from "lucide-react";
import { disputesApi } from "../../api/endpoints";
import { PageHeader, Card, EmptyState } from "../../components/Primitives";
import Badge from "../../components/Badge";
import Loader from "../../components/Loader";

export default function StudentDisputes() {
  const [disputes, setDisputes] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    disputesApi
      .mine()
      .then((res) => setDisputes(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Loader full />;

  return (
    <div>
      <PageHeader title="My Disputes" subtitle="Track the status of every attendance dispute you've filed." />

      {disputes.length === 0 ? (
        <EmptyState
          icon={AlertTriangle}
          title="No disputes filed"
          subtitle="File one from the Attendance page if a class was marked incorrectly."
        />
      ) : (
        <div className="flex flex-col gap-3">
          {disputes.map((d) => (
            <Card key={d.id}>
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="text-sm font-medium text-ink">{d.reason}</p>
                  <p className="mt-1 text-xs text-muted">Filed {new Date(d.created_at).toLocaleString()}</p>
                  {d.faculty_comment && (
                    <p className="mt-2 rounded-lg bg-bg p-2 text-xs text-ink-soft">Faculty note: {d.faculty_comment}</p>
                  )}
                </div>
                <Badge value={d.status} />
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
