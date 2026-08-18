import { useEffect, useState } from "react";
import { attendanceApi, subjectsApi, studentsApi } from "../../api/endpoints";
import { PageHeader, Card, Button, Select, Input } from "../../components/Primitives";
import Loader from "../../components/Loader";

const STATUS_OPTIONS = ["present", "absent", "leave"];

export default function FacultyAttendance() {
  const [subjects, setSubjects] = useState([]);
  const [subjectId, setSubjectId] = useState("");
  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [roster, setRoster] = useState([]);
  const [statuses, setStatuses] = useState({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    subjectsApi.list().then((res) => {
      setSubjects(res.data);
      if (res.data.length) setSubjectId(res.data[0].id);
    });
  }, []);

  useEffect(() => {
    if (!subjectId) return;
    setLoading(true);
    Promise.all([subjectsApi.studentsIn(subjectId), studentsApi.list()])
      .then(([ids, allStudents]) => {
        const idSet = new Set(ids.data);
        const enrolled = allStudents.data.filter((s) => idSet.has(s.id));
        setRoster(enrolled);
        setStatuses(Object.fromEntries(enrolled.map((s) => [s.id, "present"])));
      })
      .finally(() => setLoading(false));
  }, [subjectId]);

  async function handleSubmit() {
    setSaving(true);
    setSaved(false);
    try {
      await attendanceApi.markBulk({
        subject_id: subjectId,
        date,
        records: Object.entries(statuses).map(([student_id, status]) => ({ student_id, status })),
      });
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <PageHeader title="Mark Attendance" subtitle="Mark an entire class roster for one lecture in a single submit." />

      <Card className="mb-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Select label="Subject" value={subjectId} onChange={(e) => setSubjectId(e.target.value)}>
            {subjects.map((s) => (
              <option key={s.id} value={s.id}>
                {s.code} — {s.name}
              </option>
            ))}
          </Select>
          <Input label="Date" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </div>
      </Card>

      {loading ? (
        <Loader full />
      ) : (
        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h3 className="font-display text-base font-semibold text-ink">Roster ({roster.length})</h3>
            <div className="flex gap-2">
              {STATUS_OPTIONS.map((opt) => (
                <button
                  key={opt}
                  onClick={() => setStatuses(Object.fromEntries(roster.map((s) => [s.id, opt])))}
                  className="rounded-full border border-border px-3 py-1 text-xs capitalize hover:bg-bg"
                >
                  Mark all {opt}
                </button>
              ))}
            </div>
          </div>

          {roster.length === 0 ? (
            <p className="text-sm text-muted">No students enrolled in this subject yet.</p>
          ) : (
            <div className="flex flex-col divide-y divide-border">
              {roster.map((s) => (
                <div key={s.id} className="flex items-center justify-between gap-3 py-3">
                  <div>
                    <p className="text-sm font-medium text-ink">{s.full_name}</p>
                    <p className="text-xs text-muted">{s.email}</p>
                  </div>
                  <div className="flex gap-1.5">
                    {STATUS_OPTIONS.map((opt) => (
                      <button
                        key={opt}
                        onClick={() => setStatuses((prev) => ({ ...prev, [s.id]: opt }))}
                        className={`rounded-full px-3 py-1.5 text-xs font-medium capitalize transition-colors ${
                          statuses[s.id] === opt ? "bg-brand-500 text-white" : "bg-bg text-ink-soft hover:bg-brand-50"
                        }`}
                      >
                        {opt}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}

          <div className="mt-4 flex items-center gap-3">
            <Button onClick={handleSubmit} disabled={saving || roster.length === 0}>
              {saving ? "Saving…" : "Submit attendance"}
            </Button>
            {saved && <span className="text-sm text-success-700">Saved ✓</span>}
          </div>
        </Card>
      )}
    </div>
  );
}
