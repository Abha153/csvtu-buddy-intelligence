import { useEffect, useState } from "react";
import { Bell, Trash2 } from "lucide-react";
import { noticesApi } from "../../api/endpoints";
import { PageHeader, Card, Button, Input, Select, Textarea, EmptyState } from "../../components/Primitives";
import Badge from "../../components/Badge";
import Loader from "../../components/Loader";
import { useAuth } from "../../context/AuthContext";

const CATEGORIES = ["", "exam", "fee", "result", "circular", "general"];

export default function NoticesManage() {
  const { user } = useAuth();
  const [notices, setNotices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({ title: "", description: "", category: "", source_url: "" });
  const [posting, setPosting] = useState(false);

  function load() {
    noticesApi
      .list()
      .then((res) => setNotices(res.data))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setPosting(true);
    try {
      await noticesApi.create({ ...form, category: form.category || undefined, source: "manual" });
      setForm({ title: "", description: "", category: "", source_url: "" });
      load();
    } finally {
      setPosting(false);
    }
  }

  async function handleDeactivate(id) {
    await noticesApi.deactivate(id);
    setNotices((prev) => prev.filter((n) => n.id !== id));
  }

  if (loading) return <Loader full />;

  return (
    <div>
      <PageHeader title="Notices" subtitle="Post a notice — it's auto-classified if you don't pick a category, and pushed live over WebSocket." />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <h3 className="mb-3 font-display text-base font-semibold text-ink">Post a notice</h3>
          <form onSubmit={handleSubmit} className="flex flex-col gap-3">
            <Input label="Title" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
            <Textarea label="Description" rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
            <Select label="Category (optional — auto-classified if blank)" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c || "Auto-detect"}
                </option>
              ))}
            </Select>
            <Input label="Source URL (optional)" value={form.source_url} onChange={(e) => setForm({ ...form, source_url: e.target.value })} />
            <Button type="submit" disabled={posting}>
              {posting ? "Posting…" : "Post notice"}
            </Button>
          </form>
        </Card>

        <div className="lg:col-span-2">
          <h3 className="mb-3 font-display text-base font-semibold text-ink">Active notices</h3>
          {notices.length === 0 ? (
            <EmptyState icon={Bell} title="No notices yet" />
          ) : (
            <div className="flex flex-col gap-3">
              {notices.map((n) => (
                <Card key={n.id}>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-medium text-ink">{n.title}</p>
                      {n.description && <p className="mt-1 text-sm text-muted">{n.description}</p>}
                      <p className="mt-2 text-xs text-muted">{new Date(n.published_at).toLocaleString()}</p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <Badge value={n.category} />
                      {user?.role === "admin" && (
                        <button onClick={() => handleDeactivate(n.id)} className="text-muted hover:text-danger-500">
                          <Trash2 size={15} />
                        </button>
                      )}
                    </div>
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
