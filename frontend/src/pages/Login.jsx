import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { GraduationCap } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { Button, Input } from "../components/Primitives";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    email: "",
    password: "",
  });

  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      const user = await login(form.email, form.password);
      navigate(`/${user.role}`);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Login failed. Check your credentials."
      );
    } finally {
      setLoading(false);
    }
  }

  function fillDemo(role) {
    const creds = {
      student: {
        email: "cse.student2@csvtu.demo",
        password: "Student@123",
      },
      faculty: {
        email: "cse.faculty@csvtu.demo",
        password: "Faculty@123",
      },
      admin: {
        email: "admin@csvtu.demo",
        password: "Admin@123",
      },
    };

    setForm(creds[role]);
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg px-4">
      <div className="w-full max-w-md">

        <div className="mb-8 flex flex-col items-center text-center">
          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-500 text-white">
            <GraduationCap size={24} />
          </div>

          <h1 className="text-2xl font-semibold text-ink">
            CSVTU Buddy
          </h1>

          <p className="mt-1 text-sm text-muted">
            Sign in to your CSVTU companion
          </p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-6 shadow-sm"
        >
          {error && (
            <p className="rounded-xl bg-danger-100 px-3 py-2 text-sm text-danger-700">
              {error}
            </p>
          )}

          <Input
            label="Email"
            type="email"
            required
            value={form.email}
            onChange={(e) =>
              setForm({
                ...form,
                email: e.target.value,
              })
            }
            placeholder="Enter your email"
          />

          <Input
            label="Password"
            type="password"
            required
            value={form.password}
            onChange={(e) =>
              setForm({
                ...form,
                password: e.target.value,
              })
            }
            placeholder="••••••••"
          />

          <Button
            type="submit"
            disabled={loading}
            className="mt-1 w-full"
          >
            {loading ? "Signing in…" : "Sign in"}
          </Button>
        </form>

        <div className="mt-4 rounded-2xl border border-dashed border-border p-4 text-center text-xs text-muted">
          <p className="mb-2 font-medium text-ink-soft">
            Try a demo account
          </p>

          <div className="flex justify-center gap-2">
            <button
              type="button"
              onClick={() => fillDemo("student")}
              className="rounded-full border border-border px-3 py-1 hover:bg-bg"
            >
              Student
            </button>

            <button
              type="button"
              onClick={() => fillDemo("faculty")}
              className="rounded-full border border-border px-3 py-1 hover:bg-bg"
            >
              Faculty
            </button>

            <button
              type="button"
              onClick={() => fillDemo("admin")}
              className="rounded-full border border-border px-3 py-1 hover:bg-bg"
            >
              Admin
            </button>
          </div>
        </div>

        <p className="mt-6 text-center text-sm text-muted">
          New here?{" "}
          <Link
            to="/register"
            className="font-medium text-brand-600 hover:underline"
          >
            Create an account
          </Link>
        </p>
      </div>
    </div>
  );
}