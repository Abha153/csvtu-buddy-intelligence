import { useEffect, useState } from "react";
import { Users, Bell, AlertTriangle, TrendingUp, MessageSquare, UserCog } from "lucide-react";
import { adminApi } from "../../api/endpoints";
import { PageHeader } from "../../components/Primitives";
import StatCard from "../../components/StatCard";
import { useAuth } from "../../context/AuthContext";
import Loader from "../../components/Loader";

export default function AdminDashboard() {
  const { user } = useAuth();
  const [overview, setOverview] = useState(null);

  useEffect(() => {
    adminApi.overview().then((res) => setOverview(res.data));
  }, []);

  if (!overview) return <Loader full />;

  return (
    <div>
      <PageHeader title={`Welcome, ${user?.full_name}`} subtitle="Campus-wide snapshot across every module." />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <StatCard icon={Users} label="Total Students" value={overview.total_students} tone="brand" />
        <StatCard icon={UserCog} label="Total Faculty" value={overview.total_faculty} tone="brand" />
        <StatCard icon={Bell} label="Active Notices" value={overview.total_notices} tone="gold" />
        <StatCard icon={AlertTriangle} label="Open Disputes" value={overview.open_disputes} tone="warning" />
        <StatCard icon={TrendingUp} label="At-Risk Students" value={overview.at_risk_students} tone="danger" />
        <StatCard icon={MessageSquare} label="Open Feedback" value={overview.open_feedback} tone="warning" />
      </div>
    </div>
  );
}
