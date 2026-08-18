import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { feedbackApi } from "../../api/endpoints";
import { PageHeader, Card, Select } from "../../components/Primitives";
import Badge from "../../components/Badge";
import StatCard from "../../components/StatCard";
import { ShieldCheck, AlertTriangle, CheckCircle2 } from "lucide-react";
import Loader from "../../components/Loader";

export default function AdminFeedback() {
  const [dashboard, setDashboard] = useState(null);
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);

  function load() {
    Promise.all([feedbackApi.campusHealth(), feedbackApi.all()])
      .then(([d, r]) => {
        setDashboard(d.data);
        setReports(r.data);
      })
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  async function updateStatus(id, status) {
    await feedbackApi.updateStatus(id, status);
    load();
  }

  if (loading) return <Loader full />;

  const chartData = dashboard.by_category.map((c) => ({ name: c.category, total: c.total }));

  return (
    <div>
      <PageHeader title="Campus Health" subtitle="Aggregated, anonymized feedback across the whole campus." />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard icon={ShieldCheck} label="Total Reports" value={dashboard.total_reports} tone="brand" />
        <StatCard icon={AlertTriangle} label="Open" value={dashboard.open_count} tone="warning" />
        <StatCard icon={CheckCircle2} label="Resolved" value={dashboard.resolved_count} tone="success" />
      </div>

      <Card className="mt-6">
        <h3 className="mb-4 font-display text-base font-semibold text-ink">Reports by category</h3>
        <div style={{ width: "100%", height: 260 }}>
          <ResponsiveContainer>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="total" fill="var(--color-brand-500)" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <Card className="mt-6">
        <h3 className="mb-3 font-display text-base font-semibold text-ink">All reports</h3>
        <div className="flex flex-col gap-3">
          {reports.map((r) => (
            <div key={r.id} className="flex flex-col gap-2 rounded-xl border border-border p-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <Badge value={r.category} />
                <p className="mt-1.5 text-sm text-ink-soft">{r.description}</p>
                {r.location && <p className="text-xs text-muted">📍 {r.location}</p>}
              </div>
              <Select value={r.status} onChange={(e) => updateStatus(r.id, e.target.value)} className="w-40">
                <option value="open">Open</option>
                <option value="in_review">In review</option>
                <option value="resolved">Resolved</option>
              </Select>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
