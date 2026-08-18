import { useEffect, useState } from "react";
import { studentsApi } from "../../api/endpoints";
import { PageHeader, Card, Button, Input, Select, Textarea } from "../../components/Primitives";
import Loader from "../../components/Loader";

const BRANCHES = ["CSE", "IT", "ECE", "EE", "ME", "CE"];

export default function StudentProfile() {
  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState(null);
  const [skillInput, setSkillInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    studentsApi.myProfile().then((res) => {
      const p = res.data.profile || {};
      setProfile(res.data);
      setForm({
        enrollment_no: p.enrollment_no || "",
        branch: p.branch || "CSE",
        semester: p.semester || 1,
        phone: p.phone || "",
        skills: p.skills || [],
        bio: p.bio || "",
      });
      setLoading(false);
    });
  }, []);

  function addSkill() {
    if (!skillInput.trim()) return;
    setForm((f) => ({ ...f, skills: [...new Set([...f.skills, skillInput.trim()])] }));
    setSkillInput("");
  }

  function removeSkill(skill) {
    setForm((f) => ({ ...f, skills: f.skills.filter((s) => s !== skill) }));
  }

  async function handleSave(e) {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    try {
      await studentsApi.updateMyProfile(form);
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } finally {
      setSaving(false);
    }
  }

  if (loading || !form) return <Loader full />;

  return (
    <div>
      <PageHeader
        title="My Profile"
        subtitle="Entered once here — used automatically across attendance, coach, risk, career, and opportunities."
      />

      <Card className="max-w-2xl">
        <form onSubmit={handleSave} className="flex flex-col gap-4">
          <div className="grid grid-cols-2 gap-4">
            <Input label="Full name" value={profile.user.full_name} disabled />
            <Input label="Email" value={profile.user.email} disabled />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <Select label="Branch" value={form.branch} onChange={(e) => setForm({ ...form, branch: e.target.value })}>
              {BRANCHES.map((b) => (
                <option key={b} value={b}>
                  {b}
                </option>
              ))}
            </Select>
            <Input
              label="Semester"
              type="number"
              min={1}
              max={8}
              value={form.semester}
              onChange={(e) => setForm({ ...form, semester: Number(e.target.value) })}
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <Input label="Enrollment number" value={form.enrollment_no} onChange={(e) => setForm({ ...form, enrollment_no: e.target.value })} />
            <Input label="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-medium text-ink-soft">Skills</label>
            <div className="mb-2 flex flex-wrap gap-2">
              {form.skills.map((s) => (
                <span key={s} className="flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs text-brand-600">
                  {s}
                  <button type="button" onClick={() => removeSkill(s)} className="text-brand-400 hover:text-brand-700">
                    ×
                  </button>
                </span>
              ))}
            </div>
            <div className="flex gap-2">
              <Input
                value={skillInput}
                onChange={(e) => setSkillInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), addSkill())}
                placeholder="e.g. Python"
                className="flex-1"
              />
              <Button type="button" variant="secondary" onClick={addSkill}>
                Add
              </Button>
            </div>
          </div>

          <Textarea label="Bio" rows={3} value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} />

          <div className="flex items-center gap-3">
            <Button type="submit" disabled={saving}>
              {saving ? "Saving…" : "Save profile"}
            </Button>
            {saved && <span className="text-sm text-success-700">Saved ✓</span>}
          </div>
        </form>
      </Card>
    </div>
  );
}
