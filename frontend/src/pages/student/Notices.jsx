import { useEffect, useState } from "react";
import { Bell } from "lucide-react";
import { noticesApi } from "../../api/endpoints";
import { PageHeader, Card, EmptyState } from "../../components/Primitives";
import Badge from "../../components/Badge";
import Loader from "../../components/Loader";

const CATEGORIES = ["all", "exam", "fee", "result", "circular", "general"];

export default function StudentNotices() {
  const [notices, setNotices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("all");

  useEffect(() => {
    noticesApi
      .list()
      .then((res) => setNotices(res.data))
      .finally(() => setLoading(false));
  }, []);

  const filtered = filter === "all" ? notices : notices.filter((n) => n.category === filter);

  if (loading) return <Loader full />;

  return (
    <div>
      <PageHeader title="Notices" subtitle="Automatically classified updates relevant to your branch and semester." />

      <div className="mb-4 flex flex-wrap gap-2">
        {CATEGORIES.map((c) => (
          <button
            key={c}
            onClick={() => setFilter(c)}
            className={`rounded-full border px-3 py-1.5 text-xs font-medium capitalize transition-colors ${
              filter === c ? "border-brand-500 bg-brand-50 text-brand-600" : "border-border text-ink-soft hover:bg-bg"
            }`}
          >
            {c}
          </button>
        ))}
      </div>

      {filtered.length === 0 ? (
        <EmptyState icon={Bell} title="No notices here" subtitle="Check back later or try a different category." />
      ) : (
        <div className="flex flex-col gap-3">
          {filtered.map((n) => (
            <Card key={n.id}>
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="font-medium text-ink">{n.title}</p>
                  {n.description && <p className="mt-1 text-sm text-muted">{n.description}</p>}
                  <p className="mt-2 text-xs text-muted">
                    {new Date(n.published_at).toLocaleString()} · via {n.source}
                  </p>
                </div>
                <Badge value={n.category} />
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
