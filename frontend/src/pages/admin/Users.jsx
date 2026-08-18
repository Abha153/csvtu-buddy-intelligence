import { useEffect, useState } from "react";
import { UserX } from "lucide-react";
import { adminApi } from "../../api/endpoints";
import { PageHeader, Card } from "../../components/Primitives";
import Badge from "../../components/Badge";
import Loader from "../../components/Loader";

export default function AdminUsers() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("all");

  function load() {
    adminApi
      .users()
      .then((res) => setUsers(res.data))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  async function deactivate(id) {
    await adminApi.deactivateUser(id);
    load();
  }

  if (loading) return <Loader full />;

  const filtered = filter === "all" ? users : users.filter((u) => u.role === filter);

  return (
    <div>
      <PageHeader title="Users" subtitle="All registered students, faculty, and admins." />

      <div className="mb-4 flex gap-2">
        {["all", "student", "faculty", "admin"].map((r) => (
          <button
            key={r}
            onClick={() => setFilter(r)}
            className={`rounded-full border px-3 py-1.5 text-xs font-medium capitalize ${
              filter === r ? "border-brand-500 bg-brand-50 text-brand-600" : "border-border text-ink-soft hover:bg-bg"
            }`}
          >
            {r}
          </button>
        ))}
      </div>

      <Card className="overflow-x-auto p-0">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border text-left text-xs uppercase tracking-wide text-muted">
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3">Email</th>
              <th className="px-4 py-3">Role</th>
              <th className="px-4 py-3">Branch</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3" />
            </tr>
          </thead>
          <tbody>
            {filtered.map((u) => (
              <tr key={u.id} className="border-b border-border last:border-0">
                <td className="px-4 py-3 font-medium text-ink">{u.full_name}</td>
                <td className="px-4 py-3 text-muted">{u.email}</td>
                <td className="px-4 py-3 capitalize">{u.role}</td>
                <td className="px-4 py-3 text-muted">{u.branch || "—"}</td>
                <td className="px-4 py-3">
                  <Badge value={u.is_active ? "resolved" : "rejected"} label={u.is_active ? "active" : "inactive"} />
                </td>
                <td className="px-4 py-3 text-right">
                  {u.is_active && (
                    <button onClick={() => deactivate(u.id)} className="text-muted hover:text-danger-500" title="Deactivate">
                      <UserX size={15} />
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
