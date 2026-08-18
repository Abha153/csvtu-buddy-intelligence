import { useEffect, useState } from "react";
import { Bell, Brain, TrendingUp, CalendarCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { attendanceApi, coachApi, noticesApi, riskApi } from "../../api/endpoints";
import { useAuth } from "../../context/AuthContext";
import { PageHeader, Card } from "../../components/Primitives";
import ProgressRing from "../../components/ProgressRing";
import StatCard from "../../components/StatCard";
import Badge from "../../components/Badge";
import Loader from "../../components/Loader";
import NextBestAction from "../../components/career/NextBestAction";
import CareerReadiness from "../../components/career/CareerReadiness";
import WeeklyMission from "../../components/career/WeeklyMission";

export default function StudentDashboard() {
  const { user } = useAuth();
  const [attendance, setAttendance] = useState(null);
  const [risk, setRisk] = useState(null);
  const [plan, setPlan] = useState([]);
  const [notices, setNotices] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([attendanceApi.me(), riskApi.me(), coachApi.weekly(), noticesApi.list()])
      .then(([a, r, c, n]) => {
        setAttendance(a.data);
        setRisk(r.data);
        setPlan(c.data.slice(0, 3));
        setNotices(n.data.slice(0, 4));
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Loader full />;

  const overallStatus =
    attendance?.overall_percentage >= 75 ? "safe" : attendance?.overall_percentage >= 65 ? "warning" : "critical";

  return (
    <div>
      <PageHeader title={`Welcome back, ${user?.full_name?.split(" ")[0]}`} subtitle="Here's your personalized snapshot for today." />

      <div className="mb-6">
        <NextBestAction />
      </div>

      <div className="mb-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <CareerReadiness />
        <WeeklyMission />
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard icon={CalendarCheck} label="Overall Attendance" value={`${attendance?.overall_percentage ?? 0}%`} tone="brand" />
        <StatCard
          icon={TrendingUp}
          label="Academic Risk"
          value={risk?.overall_risk_level || "low"}
          tone={risk?.overall_risk_level === "high" ? "danger" : risk?.overall_risk_level === "medium" ? "warning" : "success"}
        />
        <StatCard icon={Brain} label="This Week's Study Items" value={plan.length} tone="gold" hint="From your AI Coach" />
        <StatCard icon={Bell} label="Active Notices" value={notices.length} tone="brand" />
      </div>

      <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card className="flex flex-col items-center justify-center lg:col-span-1">
          <ProgressRing percentage={attendance?.overall_percentage ?? 0} status={overallStatus} size={140} strokeWidth={12} />
          <p className="mt-3 text-sm font-medium text-ink-soft">Overall Attendance</p>
          <Link to="/student/attendance" className="mt-2 text-xs font-medium text-brand-600 hover:underline">
            View subject-wise breakdown →
          </Link>
        </Card>

        <Card className="lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="font-display text-base font-semibold text-ink">This week's priority topics</h3>
            <Link to="/student/coach" className="text-xs font-medium text-brand-600 hover:underline">
              Full plan →
            </Link>
          </div>
          {plan.length === 0 ? (
            <p className="text-sm text-muted">No study plan generated yet.</p>
          ) : (
            <ul className="flex flex-col gap-2">
              {plan.map((item) => (
                <li key={item.id} className="flex items-start justify-between rounded-xl border border-border p-3">
                  <div>
                    <p className="text-sm font-medium text-ink">
                      #{item.priority_rank} · {item.topic}
                    </p>
                    <p className="text-xs text-muted">
                      {item.subject_name} · {item.reason}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      <Card className="mt-6">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="font-display text-base font-semibold text-ink">Latest notices</h3>
          <Link to="/student/notices" className="text-xs font-medium text-brand-600 hover:underline">
            View all →
          </Link>
        </div>
        {notices.length === 0 ? (
          <p className="text-sm text-muted">No notices yet.</p>
        ) : (
          <ul className="flex flex-col divide-y divide-border">
            {notices.map((n) => (
              <li key={n.id} className="flex items-center justify-between gap-3 py-3">
                <div>
                  <p className="text-sm font-medium text-ink">{n.title}</p>
                  <p className="text-xs text-muted">{new Date(n.published_at).toLocaleDateString()}</p>
                </div>
                <Badge value={n.category} />
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
