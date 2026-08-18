import { useEffect, useState } from "react";
import { AlertTriangle } from "lucide-react";
import { attendanceApi, disputesApi } from "../../api/endpoints";
import { PageHeader, Card, Button, Textarea } from "../../components/Primitives";
import ProgressRing from "../../components/ProgressRing";
import Badge from "../../components/Badge";
import Loader from "../../components/Loader";

export default function StudentAttendance() {
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [disputeSubject, setDisputeSubject] = useState(null);
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [records, setRecords] = useState([]);

  function load() {
    setLoading(true);
    attendanceApi
      .me()
      .then((res) => setOverview(res.data))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  async function openDispute(subject) {
    setDisputeSubject(subject);
    setReason("");
    const res = await attendanceApi.records(subject.subject_id);
    setRecords(res.data.filter((r) => r.status === "absent").slice(-10).reverse());
  }

  async function fileDispute(recordId) {
    if (!reason.trim()) return;
    setSubmitting(true);
    try {
      await disputesApi.create({ attendance_record_id: recordId, reason });
      setDisputeSubject(null);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <Loader full />;

  return (
    <div>
      <PageHeader
        title="Attendance Intelligence"
        subtitle="Live percentages, shortage forecasting, and safe-to-miss counters — subject by subject."
      />

      <Card className="mb-6 flex flex-col items-center gap-2 sm:flex-row sm:justify-between">
        <div className="flex items-center gap-4">
          <ProgressRing
            percentage={overview.overall_percentage}
            status={overview.overall_percentage >= 75 ? "safe" : overview.overall_percentage >= 65 ? "warning" : "critical"}
            size={90}
          />
          <div>
            <p className="font-display text-lg font-semibold text-ink">Overall Attendance</p>
            <p className="text-sm text-muted">Minimum required: 75%</p>
          </div>
        </div>
      </Card>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {overview.subjects.map((s) => (
          <Card key={s.subject_id}>
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-4">
                <ProgressRing percentage={s.percentage} status={s.status} size={72} strokeWidth={7} />
                <div>
                  <p className="font-medium text-ink">{s.subject_name}</p>
                  <p className="text-xs text-muted">{s.subject_code}</p>
                  <div className="mt-1">
                    <Badge value={s.status} />
                  </div>
                </div>
              </div>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-xl bg-bg p-3">
                <p className="text-muted">Attended</p>
                <p className="font-mono-data font-semibold text-ink">
                  {s.attended}/{s.total_classes}
                </p>
              </div>
              <div className="rounded-xl bg-bg p-3">
                <p className="text-muted">{s.classes_needed_to_recover > 0 ? "Must attend next" : "Safe to miss"}</p>
                <p className="font-mono-data font-semibold text-ink">
                  {s.classes_needed_to_recover > 0 ? s.classes_needed_to_recover : s.safe_to_miss}{" "}
                  <span className="text-xs font-normal text-muted">classes</span>
                </p>
              </div>
            </div>

            <button
              onClick={() => openDispute(s)}
              className="mt-4 flex items-center gap-1.5 text-xs font-medium text-brand-600 hover:underline"
            >
              <AlertTriangle size={13} /> Dispute a wrongly marked absence
            </button>
          </Card>
        ))}
      </div>

      {disputeSubject && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="w-full max-w-md rounded-2xl bg-surface p-6 shadow-xl">
            <h3 className="font-display text-lg font-semibold text-ink">Dispute attendance — {disputeSubject.subject_name}</h3>
            <p className="mt-1 text-sm text-muted">Select the date you were marked absent by mistake.</p>

            <div className="mt-4 max-h-48 space-y-2 overflow-y-auto">
              {records.length === 0 && <p className="text-sm text-muted">No absences found to dispute.</p>}
              {records.map((r) => (
                <div key={r.id} className="flex items-center justify-between rounded-xl border border-border p-3">
                  <span className="text-sm">{r.date}</span>
                  <button
                    onClick={() => fileDispute(r.id)}
                    disabled={submitting || !reason.trim()}
                    className="text-xs font-medium text-brand-600 hover:underline disabled:opacity-40"
                  >
                    Dispute this
                  </button>
                </div>
              ))}
            </div>

            <Textarea
              label="Reason"
              className="mt-4"
              rows={3}
              placeholder="e.g. I was present but marked absent due to a roll-call error."
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />

            <div className="mt-4 flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setDisputeSubject(null)}>
                Cancel
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
