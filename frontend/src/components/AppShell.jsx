import { useState, useCallback } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Bell,
  CalendarCheck,
  AlertTriangle,
  Brain,
  TrendingUp,
  Target,
  Rocket,
  MessageSquare,
  User,
  Users,
  LogOut,
  Menu,
  X,
  GraduationCap,
  ClipboardList,
  ShieldCheck,
  ChevronDown,
  FileText,
  Award,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useCareer } from "../context/CareerContext";
import { useRealtimeAlerts } from "../hooks/useRealtimeAlerts";

const NAV = {
  student: [
    { to: "/student", label: "Dashboard", icon: LayoutDashboard, end: true },
    { to: "/student/notices", label: "Notices", icon: Bell },
    { to: "/student/attendance", label: "Attendance", icon: CalendarCheck },
    { to: "/student/disputes", label: "Disputes", icon: AlertTriangle },
    { to: "/student/coach", label: "AI Coach", icon: Brain },
    { to: "/student/risk", label: "Risk Predictor", icon: TrendingUp },
    { to: "/student/career", label: "Career Hub", icon: Target },
    { to: "/student/resume", label: "Resume Builder", icon: FileText },
    { to: "/student/interview", label: "Mock Interview", icon: MessageSquare },
    { to: "/student/skill-passport", label: "Skill Passport", icon: Award },
    { to: "/student/opportunities", label: "Opportunities", icon: Rocket },
    { to: "/student/feedback", label: "Campus Feedback", icon: MessageSquare },
    { to: "/student/profile", label: "Profile", icon: User },
  ],
  faculty: [
    { to: "/faculty", label: "Dashboard", icon: LayoutDashboard, end: true },
    { to: "/faculty/attendance", label: "Mark Attendance", icon: ClipboardList },
    { to: "/faculty/disputes", label: "Review Disputes", icon: AlertTriangle },
    { to: "/faculty/notices", label: "Notices", icon: Bell },
  ],
  admin: [
    { to: "/admin", label: "Dashboard", icon: LayoutDashboard, end: true },
    { to: "/admin/notices", label: "Notices", icon: Bell },
    { to: "/admin/users", label: "Users", icon: Users },
    { to: "/admin/feedback", label: "Campus Health", icon: ShieldCheck },
    { to: "/admin/opportunities", label: "Opportunities", icon: Rocket },
  ],
};

/**
 * Persistent "Your Career Path: X ▾" switcher — lives in the header on
 * every student page, not just the Career Hub, so switching never means
 * hunting for a settings page. Picking a different career updates
 * CareerContext immediately; no page reload, no losing your place.
 */
function CareerSwitcher() {
  const { tracks, selectedTrack, switchCareer, loading } = useCareer();
  const [open, setOpen] = useState(false);
  const [switching, setSwitching] = useState(false);

  if (loading) return null;
  if (tracks.length === 0) return null;

  async function handlePick(trackId) {
    setSwitching(true);
    setOpen(false);
    try {
      await switchCareer(trackId);
    } finally {
      setSwitching(false);
    }
  }

  return (
    <div className="relative">
      <button
        onClick={() => setOpen((o) => !o)}
        disabled={switching}
        className="flex items-center gap-2 rounded-full border border-border bg-surface py-1.5 pl-3 pr-2.5 text-sm hover:bg-bg disabled:opacity-60"
      >
        {selectedTrack ? (
          <>
            <span className="text-base leading-none">{selectedTrack.icon}</span>
            <span className="hidden font-medium text-ink-soft sm:inline">{selectedTrack.name}</span>
          </>
        ) : (
          <span className="font-medium text-ink-soft">Choose a career</span>
        )}
        <ChevronDown size={14} className="text-muted" />
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-30" onClick={() => setOpen(false)} />
          <div className="absolute right-0 z-40 mt-2 w-64 rounded-xl border border-border bg-surface p-2 shadow-lg">
            <p className="px-2 py-1 text-xs font-semibold text-muted">Switch career path</p>
            {tracks.map((t) => (
              <button
                key={t.id}
                onClick={() => handlePick(t.id)}
                className={`flex w-full items-center gap-2 rounded-lg px-2 py-2 text-left text-sm hover:bg-bg ${
                  t.id === selectedTrack?.id ? "bg-brand-50 text-brand-600 font-medium" : "text-ink-soft"
                }`}
              >
                <span className="text-base leading-none">{t.icon}</span>
                {t.name}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

export default function AppShell({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [alerts, setAlerts] = useState([]);
  const [showAlerts, setShowAlerts] = useState(false);

  const handleAlert = useCallback((payload) => {
    if (payload.type === "notice") {
      setAlerts((prev) => [{ id: payload.notice.id, title: payload.notice.title, at: payload.notice.published_at }, ...prev].slice(0, 8));
    }
  }, []);

  useRealtimeAlerts(handleAlert);

  const items = NAV[user?.role] || [];

  return (
    <div className="flex h-screen w-full overflow-hidden bg-bg">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 shrink-0 transform border-r border-border bg-surface transition-transform md:static md:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center gap-2 border-b border-border px-5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-500 text-white">
            <GraduationCap size={18} />
          </div>
          <div>
            <p className="font-display text-sm font-semibold leading-tight text-ink">CSVTU Buddy</p>
            <p className="text-[11px] leading-tight text-muted capitalize">{user?.role} portal</p>
          </div>
          <button className="ml-auto text-muted md:hidden" onClick={() => setMobileOpen(false)}>
            <X size={18} />
          </button>
        </div>
        <nav className="flex flex-col gap-1 p-3">
          {items.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${
                  isActive ? "bg-brand-50 text-brand-600" : "text-ink-soft hover:bg-bg"
                }`
              }
            >
              <item.icon size={17} />
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="absolute bottom-0 w-full border-t border-border p-3">
          <button
            onClick={logout}
            className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-danger-700 hover:bg-danger-100"
          >
            <LogOut size={17} />
            Log out
          </button>
        </div>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-30 bg-black/30 md:hidden" onClick={() => setMobileOpen(false)} />
      )}

      {/* Main column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-16 shrink-0 items-center gap-3 border-b border-border bg-surface px-4 md:px-6">
          <button className="text-ink-soft md:hidden" onClick={() => setMobileOpen(true)}>
            <Menu size={20} />
          </button>
          <div className="flex-1" />

          {user?.role === "student" && <CareerSwitcher />}

          <div className="relative">
            <button
              onClick={() => setShowAlerts((s) => !s)}
              className="relative rounded-full p-2 text-ink-soft hover:bg-bg"
              aria-label="Notifications"
            >
              <Bell size={18} />
              {alerts.length > 0 && (
                <span className="absolute right-1 top-1 h-2 w-2 rounded-full bg-danger-500" />
              )}
            </button>
            {showAlerts && (
              <div className="absolute right-0 mt-2 w-80 rounded-xl border border-border bg-surface p-2 shadow-lg">
                <p className="px-2 py-1 text-xs font-semibold text-muted">Live alerts</p>
                {alerts.length === 0 ? (
                  <p className="px-2 py-3 text-sm text-muted">No new alerts yet.</p>
                ) : (
                  alerts.map((a) => (
                    <div key={a.id} className="rounded-lg px-2 py-2 text-sm hover:bg-bg">
                      {a.title}
                    </div>
                  ))
                )}
              </div>
            )}
          </div>

          <button
            onClick={() => navigate(user?.role === "student" ? "/student/profile" : `/${user?.role}`)}
            className="flex items-center gap-2 rounded-full border border-border py-1 pl-1 pr-3 text-sm hover:bg-bg"
          >
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-brand-500 text-xs font-semibold text-white">
              {user?.full_name?.[0]?.toUpperCase() || "U"}
            </span>
            <span className="hidden text-ink-soft sm:inline">{user?.full_name}</span>
          </button>
        </header>

        <main className="flex-1 overflow-y-auto p-4 md:p-8">{children}</main>
      </div>
    </div>
  );
}
