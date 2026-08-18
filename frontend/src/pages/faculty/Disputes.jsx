import { useEffect, useState } from "react";
import { AlertTriangle, Check, X } from "lucide-react";
import { disputesApi } from "../../api/endpoints";
import { PageHeader, Card, Button, Textarea, EmptyState } from "../../components/Primitives";
import Badge from "../../components/Badge";
import Loader from "../../components/Loader";

export default function FacultyDisputes() {
  const [disputes, setDisputes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [comments, setComments] = useState({});
  const [busyId, setBusyId] = useState(null);

  function load() {
    setLoading(true);
    disputesApi
      .queue("pending")
      .then((res) => setDisputes(res.data))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  async function review(id, status) {
    setBusyId(id);
    try {
      await disputesApi.review(id, { status, faculty_comment: comments[id] || "" });
      setDisputes((prev) => prev.filter((d) => d.id !== id));
    } finally {
      setBusyId(null);
    }
  }

  if (loading) return <Loader full />;

  return (
    <div>
      <PageHeader title="Review Disputes" subtitle="Approve corrects the attendance record automatically; reject keeps it as-is." />

      {disputes.length === 0 ? (
        <EmptyState icon={AlertTriangle} title="Queue is clear" subtitle="No pending attendance disputes right now." />
      ) : (
        <div className="flex flex-col gap-4">
          {disputes.map((d) => (
            <Card key={d.id}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-sm font-medium text-ink">{d.reason}</p>
                  <p className="mt-1 text-xs text-muted">Filed {new Date(d.created_at).toLocaleString()}</p>
                </div>
                <Badge value={d.status} />
              </div>

              <Textarea
                className="mt-3"
                rows={2}
                placeholder="Optional comment for the student…"
                value={comments[d.id] || ""}
                onChange={(e) => setComments((prev) => ({ ...prev, [d.id]: e.target.value }))}
              />

              <div className="mt-3 flex gap-2">
                <Button variant="success" disabled={busyId === d.id} onClick={() => review(d.id, "approved")}>
                  <Check size={15} /> Approve
                </Button>
                <Button variant="danger" disabled={busyId === d.id} onClick={() => review(d.id, "rejected")}>
                  <X size={15} /> Reject
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
