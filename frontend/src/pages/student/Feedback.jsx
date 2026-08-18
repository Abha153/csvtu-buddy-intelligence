import { useEffect, useState } from "react";
import { MessageSquare } from "lucide-react";
import { feedbackApi } from "../../api/endpoints";
import { PageHeader, Card, Button, Select, Textarea, Input, EmptyState } from "../../components/Primitives";
import Badge from "../../components/Badge";
import Loader from "../../components/Loader";

const CATEGORIES = ["wifi", "lab", "library", "hostel", "academic", "other"];

export default function StudentFeedback() {
  const [mine, setMine] = useState([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({ category: "wifi", description: "", location: "" });
  const [submitting, setSubmitting] = useState(false);

  function load() {
    feedbackApi
      .mine()
      .then((res) => setMine(res.data))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    try {
      await feedbackApi.submit(form);
      setForm({ category: "wifi", description: "", location: "" });
      load();
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <Loader full />;

  return (
    <div>
      <PageHeader title="Campus Feedback" subtitle="Report Wi-Fi, lab, library, or academic issues. Reports feed the anonymized Campus Health dashboard." />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <h3 className="mb-3 font-display text-base font-semibold text-ink">Submit a report</h3>
          <form onSubmit={handleSubmit} className="flex flex-col gap-3">
            <Select label="Category" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </Select>
            <Input label="Location (optional)" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} placeholder="e.g. Block C, 2nd floor" />
            <Textarea
              label="Description"
              required
              rows={4}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Describe the issue…"
            />
            <Button type="submit" disabled={submitting}>
              {submitting ? "Submitting…" : "Submit report"}
            </Button>
          </form>
        </Card>

        <div className="lg:col-span-2">
          <h3 className="mb-3 font-display text-base font-semibold text-ink">Your reports</h3>
          {mine.length === 0 ? (
            <EmptyState icon={MessageSquare} title="No reports yet" subtitle="Anything you submit will show up here with its status." />
          ) : (
            <div className="flex flex-col gap-3">
              {mine.map((f) => (
                <Card key={f.id}>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <Badge value={f.category} />
                      <p className="mt-2 text-sm text-ink">{f.description}</p>
                      {f.location && <p className="mt-1 text-xs text-muted">📍 {f.location}</p>}
                    </div>
                    <Badge value={f.status} />
                  </div>
                </Card>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
