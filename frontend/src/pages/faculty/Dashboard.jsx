import { useEffect, useState } from "react";
import { AlertTriangle, ClipboardList, Bell } from "lucide-react";
import { Link } from "react-router-dom";
import { disputesApi } from "../../api/endpoints";
import { PageHeader, Card } from "../../components/Primitives";
import StatCard from "../../components/StatCard";
import { useAuth } from "../../context/AuthContext";
import Loader from "../../components/Loader";

export default function FacultyDashboard() {
  const { user } = useAuth();
  const [pending, setPending] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    disputesApi
      .queue("pending")
      .then((res) => setPending(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Loader full />;

  return (
    <div>
      <PageHeader title={`Welcome, ${user?.full_name}`} subtitle="Manage attendance, review disputes, and post notices." />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard icon={AlertTriangle} label="Pending Disputes" value={pending.length} tone="warning" />
        <Link to="/faculty/attendance">
          <StatCard icon={ClipboardList} label="Mark Attendance" value="Go →" tone="brand" />
        </Link>
        <Link to="/faculty/notices">
          <StatCard icon={Bell} label="Post a Notice" value="Go →" tone="gold" />
        </Link>
      </div>

      <Card className="mt-6">
        <h3 className="mb-3 font-display text-base font-semibold text-ink">Recent pending disputes</h3>
        {pending.length === 0 ? (
          <p className="text-sm text-muted">No pending disputes right now.</p>
        ) : (
          <ul className="flex flex-col divide-y divide-border">
            {pending.slice(0, 5).map((d) => (
              <li key={d.id} className="py-3 text-sm text-ink-soft">
                {d.reason}
              </li>
            ))}
          </ul>
        )}
        <Link to="/faculty/disputes" className="mt-3 inline-block text-xs font-medium text-brand-600 hover:underline">
          Review all disputes →
        </Link>
      </Card>
    </div>
  );
}
