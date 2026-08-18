import { useEffect, useState } from "react";
import { Brain, RefreshCw, CheckCircle2, Circle } from "lucide-react";
import { coachApi } from "../../api/endpoints";
import { PageHeader, Card, Button, EmptyState } from "../../components/Primitives";
import Loader from "../../components/Loader";

export default function StudentCoach() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState(false);

  function load() {
    setLoading(true);
    coachApi
      .weekly()
      .then((res) => setItems(res.data))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  async function regenerate() {
    setRegenerating(true);
    try {
      const res = await coachApi.generate({});
      setItems(res.data);
    } finally {
      setRegenerating(false);
    }
  }

  async function toggle(id) {
    setItems((prev) => prev.map((i) => (i.id === id ? { ...i, is_completed: !i.is_completed } : i)));
    await coachApi.toggleComplete(id);
  }

  if (loading) return <Loader full />;

  const grouped = items.reduce((acc, item) => {
    acc[item.subject_name] = acc[item.subject_name] || [];
    acc[item.subject_name].push(item);
    return acc;
  }, {});

  return (
    <div>
      <PageHeader
        title="AI Academic Coach"
        subtitle="Your weekly 'study this first' list — ranked by previous-year-paper frequency and subject risk."
        action={
          <Button variant="secondary" onClick={regenerate} disabled={regenerating}>
            <RefreshCw size={15} className={regenerating ? "animate-spin" : ""} />
            {regenerating ? "Generating…" : "Regenerate plan"}
          </Button>
        }
      />

      {items.length === 0 ? (
        <EmptyState icon={Brain} title="No study plan yet" subtitle="Click 'Regenerate plan' to build this week's list." />
      ) : (
        <div className="flex flex-col gap-5">
          {Object.entries(grouped).map(([subject, subjectItems]) => (
            <Card key={subject}>
              <h3 className="font-display text-base font-semibold text-ink">{subject}</h3>
              <ul className="mt-3 flex flex-col divide-y divide-border">
                {subjectItems
                  .sort((a, b) => a.priority_rank - b.priority_rank)
                  .map((item) => (
                    <li key={item.id} className="flex items-start gap-3 py-3">
                      <button onClick={() => toggle(item.id)} className="mt-0.5 shrink-0 text-brand-500">
                        {item.is_completed ? <CheckCircle2 size={20} /> : <Circle size={20} className="text-border" />}
                      </button>
                      <div className={item.is_completed ? "opacity-50 line-through" : ""}>
                        <p className="text-sm font-medium text-ink">
                          Priority #{item.priority_rank} · {item.topic}
                        </p>
                        <p className="text-xs text-muted">{item.reason}</p>
                      </div>
                    </li>
                  ))}
              </ul>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
