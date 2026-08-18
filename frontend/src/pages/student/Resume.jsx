import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { GraduationCap, Briefcase, FolderGit2, FolderGit, Award, Sparkles, Pencil, Trash2, Plus, X, Link2, Target, CheckCircle2, CircleDot, XCircle, ArrowRight, Star, GitFork } from "lucide-react";
import { resumeApi, githubApi } from "../../api/endpoints";
import { PageHeader, Card, Button, Input, Textarea, EmptyState } from "../../components/Primitives";
import ProgressRing from "../../components/ProgressRing";
import Loader from "../../components/Loader";

function scoreStatus(pct) {
  if (pct >= 70) return "safe";
  if (pct >= 40) return "warning";
  return "critical";
}

// ---------------------------------------------------------------------------
// AI-improvable textarea — used for the summary and every bullet line.
// Calls POST /api/resume/improve-text; if the backend has no LLM key
// configured it comes back with ai_used:false and a note, which we surface
// honestly instead of pretending the AI ran.
// ---------------------------------------------------------------------------
function ImprovableField({ value, onChange, placeholder, rows = 2 }) {
  const [improving, setImproving] = useState(false);
  const [note, setNote] = useState(null);

  async function handleImprove() {
    if (!value?.trim()) return;
    setImproving(true);
    setNote(null);
    try {
      const res = await resumeApi.improveText(value, rows > 2 ? "summary" : "bullet");
      onChange(res.data.improved_text);
      if (!res.data.ai_used) setNote(res.data.note);
    } finally {
      setImproving(false);
    }
  }

  return (
    <div>
      <div className="flex items-start gap-2">
        <Textarea
          className="flex-1"
          rows={rows}
          value={value}
          placeholder={placeholder}
          onChange={(e) => {
            onChange(e.target.value);
            setNote(null);
          }}
        />
        <Button type="button" variant="secondary" disabled={improving || !value?.trim()} onClick={handleImprove} className="mt-0 shrink-0 px-3">
          <Sparkles size={14} /> {improving ? "…" : "Improve"}
        </Button>
      </div>
      {note && <p className="mt-1 text-xs text-muted">{note}</p>}
    </div>
  );
}

function TagInput({ tags, onChange, placeholder = "Add tech…" }) {
  const [input, setInput] = useState("");
  function add() {
    if (!input.trim()) return;
    onChange([...new Set([...tags, input.trim()])]);
    setInput("");
  }
  return (
    <div>
      <div className="mb-2 flex flex-wrap gap-2">
        {tags.map((t) => (
          <span key={t} className="flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs text-brand-600">
            {t}
            <button type="button" onClick={() => onChange(tags.filter((x) => x !== t))} className="text-brand-400 hover:text-brand-700">
              ×
            </button>
          </span>
        ))}
      </div>
      <div className="flex gap-2">
        <Input value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), add())} placeholder={placeholder} className="flex-1" />
        <Button type="button" variant="secondary" onClick={add}>
          Add
        </Button>
      </div>
    </div>
  );
}

function BulletListEditor({ bullets, onChange }) {
  function updateBullet(i, text) {
    const next = [...bullets];
    next[i] = text;
    onChange(next);
  }
  function removeBullet(i) {
    onChange(bullets.filter((_, idx) => idx !== i));
  }
  return (
    <div className="flex flex-col gap-2">
      <label className="text-sm font-medium text-ink-soft">Bullet points</label>
      {bullets.map((b, i) => (
        <div key={i} className="flex items-start gap-2">
          <div className="flex-1">
            <ImprovableField value={b} onChange={(text) => updateBullet(i, text)} placeholder="e.g. Built a Python script to automate log triage" rows={2} />
          </div>
          <button type="button" onClick={() => removeBullet(i)} className="mt-2 shrink-0 text-muted hover:text-danger-500">
            <X size={16} />
          </button>
        </div>
      ))}
      <Button type="button" variant="ghost" className="w-fit" onClick={() => onChange([...bullets, ""])}>
        <Plus size={14} /> Add bullet
      </Button>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Score card
// ---------------------------------------------------------------------------
function ScoreCard({ score }) {
  if (!score) return null;
  return (
    <Card>
      <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-start">
        <ProgressRing percentage={score.overall_pct} status={scoreStatus(score.overall_pct)} size={104} label="Overall readiness" />
        <div className="w-full flex-1 space-y-2.5">
          {score.sections.map((s) => (
            <div key={s.key} className="flex items-center gap-3">
              <span className="w-24 shrink-0 text-xs font-medium text-ink-soft">{s.label}</span>
              <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-bg">
                <div
                  className={`h-full rounded-full ${s.score_pct >= 70 ? "bg-success-500" : s.score_pct >= 40 ? "bg-warning-500" : "bg-danger-500"}`}
                  style={{ width: `${s.score_pct}%` }}
                />
              </div>
              <span className="w-10 shrink-0 text-right font-mono-data text-xs text-muted">{s.score_pct.toFixed(0)}%</span>
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Profile section — headline, summary, links
// ---------------------------------------------------------------------------
function ProfileSection({ resume, onSaved }) {
  const [form, setForm] = useState({
    headline: resume.headline || "",
    summary: resume.summary || "",
    github_url: resume.github_url || "",
    linkedin_url: resume.linkedin_url || "",
    portfolio_url: resume.portfolio_url || "",
  });
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  async function handleSave(e) {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await resumeApi.update(form);
      onSaved(res.data);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card>
      <h3 className="mb-3 font-display text-base font-semibold text-ink">Profile</h3>
      <form onSubmit={handleSave} className="flex flex-col gap-4">
        <Input label="Headline" value={form.headline} onChange={(e) => setForm({ ...form, headline: e.target.value })} placeholder="e.g. Aspiring SOC Analyst | CSE, CSVTU" />

        <div>
          <label className="mb-1.5 block text-sm font-medium text-ink-soft">Summary</label>
          <ImprovableField value={form.summary} onChange={(v) => setForm({ ...form, summary: v })} placeholder="2-3 sentences on who you are and what you're aiming for." rows={3} />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <Input label="GitHub" value={form.github_url} onChange={(e) => setForm({ ...form, github_url: e.target.value })} placeholder="https://github.com/…" />
          <Input label="LinkedIn" value={form.linkedin_url} onChange={(e) => setForm({ ...form, linkedin_url: e.target.value })} placeholder="https://linkedin.com/in/…" />
          <Input label="Portfolio" value={form.portfolio_url} onChange={(e) => setForm({ ...form, portfolio_url: e.target.value })} placeholder="https://…" />
        </div>

        <div className="flex items-center gap-3">
          <Button type="submit" disabled={saving}>
            {saving ? "Saving…" : "Save profile"}
          </Button>
          {saved && <span className="text-sm text-success-700">Saved ✓</span>}
        </div>
      </form>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Generic list-section shell (icon, title, add button, empty state)
// ---------------------------------------------------------------------------
function SectionShell({ icon: Icon, title, items, emptyText, formOpen, onAddClick, children, renderItem }) {
  return (
    <Card>
      <div className="mb-3 flex items-center justify-between">
        <h3 className="flex items-center gap-2 font-display text-base font-semibold text-ink">
          <Icon size={17} className="text-brand-500" /> {title}
        </h3>
        {!formOpen && (
          <Button type="button" variant="secondary" onClick={onAddClick}>
            <Plus size={14} /> Add
          </Button>
        )}
      </div>

      {formOpen && children}

      {items.length === 0 && !formOpen ? (
        <EmptyState icon={Icon} title={emptyText} />
      ) : (
        <div className="flex flex-col gap-3">{items.map(renderItem)}</div>
      )}
    </Card>
  );
}

function ItemRow({ onEdit, onDelete, children }) {
  return (
    <div className="flex items-start justify-between gap-3 rounded-xl border border-border p-3.5">
      <div className="flex-1">{children}</div>
      <div className="flex shrink-0 gap-1">
        <button onClick={onEdit} className="rounded-lg p-1.5 text-muted hover:bg-bg hover:text-brand-600">
          <Pencil size={14} />
        </button>
        <button onClick={onDelete} className="rounded-lg p-1.5 text-muted hover:bg-danger-100 hover:text-danger-700">
          <Trash2 size={14} />
        </button>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Education
// ---------------------------------------------------------------------------
const EMPTY_EDU = { institution: "", degree: "", field_of_study: "", start_year: "", end_year: "", gpa: "" };

function EducationSection({ resume, onChanged }) {
  const [formOpen, setFormOpen] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_EDU);
  const [saving, setSaving] = useState(false);

  function openAdd() {
    setEditingId(null);
    setForm(EMPTY_EDU);
    setFormOpen(true);
  }
  function openEdit(item) {
    setEditingId(item.id);
    setForm({
      institution: item.institution,
      degree: item.degree,
      field_of_study: item.field_of_study || "",
      start_year: item.start_year || "",
      end_year: item.end_year || "",
      gpa: item.gpa || "",
    });
    setFormOpen(true);
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    const payload = {
      ...form,
      start_year: form.start_year ? Number(form.start_year) : null,
      end_year: form.end_year ? Number(form.end_year) : null,
    };
    try {
      if (editingId) await resumeApi.updateEducation(editingId, payload);
      else await resumeApi.addEducation(payload);
      setFormOpen(false);
      onChanged();
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id) {
    await resumeApi.deleteEducation(id);
    onChanged();
  }

  return (
    <SectionShell icon={GraduationCap} title="Education" items={resume.education} emptyText="No education added yet" formOpen={formOpen} onAddClick={openAdd} renderItem={(item) => (
      <ItemRow key={item.id} onEdit={() => openEdit(item)} onDelete={() => handleDelete(item.id)}>
        <p className="font-medium text-ink">{item.degree}{item.field_of_study && ` in ${item.field_of_study}`}</p>
        <p className="text-sm text-muted">{item.institution}</p>
        <p className="text-xs text-muted">
          {item.start_year || "—"} – {item.end_year || "—"}
          {item.gpa && ` · GPA ${item.gpa}`}
        </p>
      </ItemRow>
    )}>
      <form onSubmit={handleSubmit} className="mb-4 flex flex-col gap-3 rounded-xl border border-border p-4">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <Input label="Institution" required value={form.institution} onChange={(e) => setForm({ ...form, institution: e.target.value })} />
          <Input label="Degree" required value={form.degree} onChange={(e) => setForm({ ...form, degree: e.target.value })} placeholder="e.g. B.Tech" />
        </div>
        <Input label="Field of study" value={form.field_of_study} onChange={(e) => setForm({ ...form, field_of_study: e.target.value })} placeholder="e.g. Computer Science" />
        <div className="grid grid-cols-3 gap-3">
          <Input label="Start year" type="number" value={form.start_year} onChange={(e) => setForm({ ...form, start_year: e.target.value })} />
          <Input label="End year" type="number" value={form.end_year} onChange={(e) => setForm({ ...form, end_year: e.target.value })} />
          <Input label="GPA" value={form.gpa} onChange={(e) => setForm({ ...form, gpa: e.target.value })} />
        </div>
        <div className="flex gap-2">
          <Button type="submit" disabled={saving}>
            {saving ? "Saving…" : editingId ? "Save changes" : "Add education"}
          </Button>
          <Button type="button" variant="ghost" onClick={() => setFormOpen(false)}>
            Cancel
          </Button>
        </div>
      </form>
    </SectionShell>
  );
}

// ---------------------------------------------------------------------------
// Experience
// ---------------------------------------------------------------------------
const EMPTY_EXP = { title: "", organization: "", start_date: "", end_date: "", is_current: false, bullets: [] };

function ExperienceSection({ resume, onChanged }) {
  const [formOpen, setFormOpen] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_EXP);
  const [saving, setSaving] = useState(false);

  function openAdd() {
    setEditingId(null);
    setForm(EMPTY_EXP);
    setFormOpen(true);
  }
  function openEdit(item) {
    setEditingId(item.id);
    setForm({ title: item.title, organization: item.organization, start_date: item.start_date || "", end_date: item.end_date || "", is_current: item.is_current, bullets: item.bullets || [] });
    setFormOpen(true);
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    const payload = { ...form, bullets: form.bullets.filter((b) => b.trim()) };
    try {
      if (editingId) await resumeApi.updateExperience(editingId, payload);
      else await resumeApi.addExperience(payload);
      setFormOpen(false);
      onChanged();
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id) {
    await resumeApi.deleteExperience(id);
    onChanged();
  }

  return (
    <SectionShell icon={Briefcase} title="Experience" items={resume.experience} emptyText="No experience added yet" formOpen={formOpen} onAddClick={openAdd} renderItem={(item) => (
      <ItemRow key={item.id} onEdit={() => openEdit(item)} onDelete={() => handleDelete(item.id)}>
        <p className="font-medium text-ink">{item.title}</p>
        <p className="text-sm text-muted">
          {item.organization} · {item.start_date || "—"} – {item.is_current ? "Present" : item.end_date || "—"}
        </p>
        {item.bullets.length > 0 && (
          <ul className="mt-1.5 list-disc pl-4 text-sm text-ink-soft">
            {item.bullets.map((b, i) => (
              <li key={i}>{b}</li>
            ))}
          </ul>
        )}
      </ItemRow>
    )}>
      <form onSubmit={handleSubmit} className="mb-4 flex flex-col gap-3 rounded-xl border border-border p-4">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <Input label="Title" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g. Security Intern" />
          <Input label="Organization" required value={form.organization} onChange={(e) => setForm({ ...form, organization: e.target.value })} />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Input label="Start" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} placeholder="e.g. May 2025" />
          <Input label="End" value={form.end_date} disabled={form.is_current} onChange={(e) => setForm({ ...form, end_date: e.target.value })} placeholder="e.g. Jul 2025" />
        </div>
        <label className="flex items-center gap-2 text-sm text-ink-soft">
          <input type="checkbox" checked={form.is_current} onChange={(e) => setForm({ ...form, is_current: e.target.checked })} />
          I currently work here
        </label>
        <BulletListEditor bullets={form.bullets} onChange={(bullets) => setForm({ ...form, bullets })} />
        <div className="flex gap-2">
          <Button type="submit" disabled={saving}>
            {saving ? "Saving…" : editingId ? "Save changes" : "Add experience"}
          </Button>
          <Button type="button" variant="ghost" onClick={() => setFormOpen(false)}>
            Cancel
          </Button>
        </div>
      </form>
    </SectionShell>
  );
}

// ---------------------------------------------------------------------------
// Projects
// ---------------------------------------------------------------------------
const EMPTY_PROJECT = { title: "", tech_stack: [], link: "", bullets: [] };

function ProjectsSection({ resume, onChanged }) {
  const [formOpen, setFormOpen] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_PROJECT);
  const [saving, setSaving] = useState(false);

  function openAdd() {
    setEditingId(null);
    setForm(EMPTY_PROJECT);
    setFormOpen(true);
  }
  function openEdit(item) {
    setEditingId(item.id);
    setForm({ title: item.title, tech_stack: item.tech_stack || [], link: item.link || "", bullets: item.bullets || [] });
    setFormOpen(true);
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    const payload = { ...form, bullets: form.bullets.filter((b) => b.trim()) };
    try {
      if (editingId) await resumeApi.updateProject(editingId, payload);
      else await resumeApi.addProject(payload);
      setFormOpen(false);
      onChanged();
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id) {
    await resumeApi.deleteProject(id);
    onChanged();
  }

  return (
    <SectionShell icon={FolderGit2} title="Projects" items={resume.projects} emptyText="No projects added yet" formOpen={formOpen} onAddClick={openAdd} renderItem={(item) => (
      <ItemRow key={item.id} onEdit={() => openEdit(item)} onDelete={() => handleDelete(item.id)}>
        <div className="flex items-center gap-2">
          <p className="font-medium text-ink">{item.title}</p>
          {item.link && (
            <a href={item.link} target="_blank" rel="noreferrer" className="text-muted hover:text-brand-600">
              <Link2 size={13} />
            </a>
          )}
        </div>
        {item.tech_stack.length > 0 && (
          <div className="mt-1 flex flex-wrap gap-1.5">
            {item.tech_stack.map((t) => (
              <span key={t} className="rounded-full bg-bg px-2 py-0.5 text-xs text-ink-soft">
                {t}
              </span>
            ))}
          </div>
        )}
        {item.bullets.length > 0 && (
          <ul className="mt-1.5 list-disc pl-4 text-sm text-ink-soft">
            {item.bullets.map((b, i) => (
              <li key={i}>{b}</li>
            ))}
          </ul>
        )}
      </ItemRow>
    )}>
      <form onSubmit={handleSubmit} className="mb-4 flex flex-col gap-3 rounded-xl border border-border p-4">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <Input label="Title" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g. Python SOC Assistant" />
          <Input label="Link (optional)" value={form.link} onChange={(e) => setForm({ ...form, link: e.target.value })} placeholder="https://github.com/…" />
        </div>
        <div>
          <label className="mb-1.5 block text-sm font-medium text-ink-soft">Tech stack</label>
          <TagInput tags={form.tech_stack} onChange={(tech_stack) => setForm({ ...form, tech_stack })} placeholder="e.g. Python" />
        </div>
        <BulletListEditor bullets={form.bullets} onChange={(bullets) => setForm({ ...form, bullets })} />
        <div className="flex gap-2">
          <Button type="submit" disabled={saving}>
            {saving ? "Saving…" : editingId ? "Save changes" : "Add project"}
          </Button>
          <Button type="button" variant="ghost" onClick={() => setFormOpen(false)}>
            Cancel
          </Button>
        </div>
      </form>
    </SectionShell>
  );
}

// ---------------------------------------------------------------------------
// Certifications
// ---------------------------------------------------------------------------
const EMPTY_CERT = { name: "", issuer: "", year: "", credential_url: "" };

function CertificationsSection({ resume, onChanged }) {
  const [formOpen, setFormOpen] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_CERT);
  const [saving, setSaving] = useState(false);

  function openAdd() {
    setEditingId(null);
    setForm(EMPTY_CERT);
    setFormOpen(true);
  }
  function openEdit(item) {
    setEditingId(item.id);
    setForm({ name: item.name, issuer: item.issuer || "", year: item.year || "", credential_url: item.credential_url || "" });
    setFormOpen(true);
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    const payload = { ...form, year: form.year ? Number(form.year) : null };
    try {
      if (editingId) await resumeApi.updateCertification(editingId, payload);
      else await resumeApi.addCertification(payload);
      setFormOpen(false);
      onChanged();
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id) {
    await resumeApi.deleteCertification(id);
    onChanged();
  }

  return (
    <SectionShell icon={Award} title="Certifications" items={resume.certifications} emptyText="No certifications added yet" formOpen={formOpen} onAddClick={openAdd} renderItem={(item) => (
      <ItemRow key={item.id} onEdit={() => openEdit(item)} onDelete={() => handleDelete(item.id)}>
        <p className="font-medium text-ink">{item.name}</p>
        <p className="text-sm text-muted">
          {item.issuer || "—"}
          {item.year && ` · ${item.year}`}
        </p>
      </ItemRow>
    )}>
      <form onSubmit={handleSubmit} className="mb-4 flex flex-col gap-3 rounded-xl border border-border p-4">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <Input label="Name" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="e.g. CompTIA Security+" />
          <Input label="Issuer" value={form.issuer} onChange={(e) => setForm({ ...form, issuer: e.target.value })} />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Input label="Year" type="number" value={form.year} onChange={(e) => setForm({ ...form, year: e.target.value })} />
          <Input label="Credential URL" value={form.credential_url} onChange={(e) => setForm({ ...form, credential_url: e.target.value })} />
        </div>
        <div className="flex gap-2">
          <Button type="submit" disabled={saving}>
            {saving ? "Saving…" : editingId ? "Save changes" : "Add certification"}
          </Button>
          <Button type="button" variant="ghost" onClick={() => setFormOpen(false)}>
            Cancel
          </Button>
        </div>
      </form>
    </SectionShell>
  );
}

// ---------------------------------------------------------------------------
// Job Description Gap Analyzer
// ---------------------------------------------------------------------------
const STATUS_ICON = { matched: CheckCircle2, partial: CircleDot, missing: XCircle };
const STATUS_CLASS = {
  matched: "text-success-500",
  partial: "text-warning-500",
  missing: "text-danger-500",
};

function JDMatchSection() {
  const [jobText, setJobText] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function handleAnalyze(e) {
    e.preventDefault();
    if (!jobText.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await resumeApi.jdMatch(jobText);
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Couldn't analyze that description — try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card>
      <h3 className="mb-1 flex items-center gap-2 font-display text-base font-semibold text-ink">
        <Target size={17} className="text-brand-500" /> Job Description Match
      </h3>
      <p className="mb-3 text-sm text-muted">
        Paste a real job description — we'll check it against your current career track's skill graph. Nothing here is guessed: every skill shown is
        one you're actually tracked on.
      </p>

      <form onSubmit={handleAnalyze} className="flex flex-col gap-3">
        <Textarea rows={6} value={jobText} onChange={(e) => setJobText(e.target.value)} placeholder="Paste the job description here…" />
        <Button type="submit" className="w-fit" disabled={loading || !jobText.trim()}>
          {loading ? "Analyzing…" : "Analyze Match"}
        </Button>
      </form>

      {error && <div className="mt-4 rounded-xl bg-danger-100 p-3 text-sm text-danger-700">{error}</div>}

      {result && (
        <div className="mt-5 border-t border-border pt-5">
          {result.detected_skills.length === 0 ? (
            <EmptyState icon={Target} title="No matching skills detected" subtitle={result.note} />
          ) : (
            <>
              <div className="mb-4 flex items-center gap-4">
                <ProgressRing percentage={result.overall_match_pct} status={scoreStatus(result.overall_match_pct)} size={80} />
                <div>
                  <p className="font-display text-base font-semibold text-ink">Match for {result.track_name}</p>
                  <p className="text-sm text-muted">
                    {result.matched_count} matched · {result.partial_count} partial · {result.missing_count} missing
                  </p>
                </div>
              </div>

              <div className="mb-4 flex flex-col gap-2">
                {result.detected_skills.map((s) => {
                  const Icon = STATUS_ICON[s.status];
                  return (
                    <div key={s.node_id} className="flex items-center gap-3 rounded-lg border border-border px-3 py-2 text-sm">
                      <Icon size={15} className={`shrink-0 ${STATUS_CLASS[s.status]}`} />
                      <span className="flex-1 font-medium text-ink">{s.name}</span>
                      {s.claimed_in_resume && <span className="text-xs text-muted">in your resume</span>}
                      <span className="font-mono-data text-xs text-muted">
                        {s.proficiency_pct.toFixed(0)}% / {s.required_level.toFixed(0)}% needed
                      </span>
                    </div>
                  );
                })}
              </div>

              {result.improvement_plan.length > 0 && (
                <div>
                  <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Your biggest gaps to close</p>
                  <div className="flex flex-col gap-2">
                    {result.improvement_plan.map((item) => (
                      <Link
                        key={item.node_id}
                        to={item.action_link}
                        className="flex items-center justify-between gap-3 rounded-xl border border-gold-400/40 bg-gold-100/30 px-3.5 py-2.5 text-sm hover:bg-gold-100/60"
                      >
                        <div>
                          <p className="font-medium text-ink">{item.name}</p>
                          <p className="text-xs text-muted">{item.why}</p>
                        </div>
                        <span className="flex shrink-0 items-center gap-1 text-xs font-medium text-gold-600">
                          {item.action_label} <ArrowRight size={13} />
                        </span>
                      </Link>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </Card>
  );
}

// ---------------------------------------------------------------------------
// GitHub / Project Analyzer
// ---------------------------------------------------------------------------
function ScoreBar({ label, value }) {
  return (
    <div className="flex items-center gap-3">
      <span className="w-32 shrink-0 text-xs font-medium text-ink-soft">{label}</span>
      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-bg">
        <div className={`h-full rounded-full ${value >= 70 ? "bg-success-500" : value >= 40 ? "bg-warning-500" : "bg-danger-500"}`} style={{ width: `${value}%` }} />
      </div>
      <span className="w-10 shrink-0 text-right font-mono-data text-xs text-muted">{value.toFixed(0)}%</span>
    </div>
  );
}

function GithubAnalyzerSection() {
  const [url, setUrl] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function handleAnalyze(e) {
    e.preventDefault();
    if (!url.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await githubApi.analyze(url.trim());
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Couldn't analyze that repository — try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card>
      <h3 className="mb-1 flex items-center gap-2 font-display text-base font-semibold text-ink">
        <FolderGit size={17} className="text-brand-500" /> GitHub Project Analyzer
      </h3>
      <p className="mb-3 text-sm text-muted">
        Paste a public repo URL — we'll pull real data from GitHub (language stats, README, activity) and check it against your career track's skills.
      </p>

      <form onSubmit={handleAnalyze} className="flex flex-col gap-3 sm:flex-row">
        <Input className="flex-1" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://github.com/owner/repo" />
        <Button type="submit" disabled={loading || !url.trim()} className="shrink-0">
          {loading ? "Analyzing…" : "Analyze"}
        </Button>
      </form>

      {error && <div className="mt-4 rounded-xl bg-danger-100 p-3 text-sm text-danger-700">{error}</div>}

      {result && (
        <div className="mt-5 border-t border-border pt-5">
          <div className="mb-4 flex flex-col gap-4 sm:flex-row sm:items-start">
            <ProgressRing percentage={result.scores.overall} status={scoreStatus(result.scores.overall)} size={80} />
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <a href={result.html_url} target="_blank" rel="noreferrer" className="font-display text-base font-semibold text-ink hover:text-brand-600">
                  {result.repo_full_name}
                </a>
                {result.is_archived && <span className="rounded-full bg-bg px-2 py-0.5 text-xs text-muted">Archived</span>}
              </div>
              {result.description && <p className="mt-0.5 text-sm text-muted">{result.description}</p>}
              <div className="mt-1.5 flex items-center gap-3 text-xs text-muted">
                {result.primary_language && <span>{result.primary_language}</span>}
                <span className="flex items-center gap-1">
                  <Star size={12} /> {result.stars}
                </span>
                {result.is_fork && (
                  <span className="flex items-center gap-1">
                    <GitFork size={12} /> Fork
                  </span>
                )}
                {result.license && <span>{result.license}</span>}
              </div>
            </div>
          </div>

          <div className="mb-4 flex flex-col gap-2.5">
            <ScoreBar label="Documentation" value={result.scores.documentation} />
            <ScoreBar label="Completeness" value={result.scores.completeness} />
            <ScoreBar label="Activity" value={result.scores.activity} />
            {result.scores.career_alignment !== null && <ScoreBar label="Career Alignment" value={result.scores.career_alignment} />}
          </div>

          {result.languages.length > 0 && (
            <div className="mb-4 flex flex-wrap gap-1.5">
              {result.languages.slice(0, 6).map((l) => (
                <span key={l.language} className="rounded-full bg-bg px-2.5 py-1 text-xs text-ink-soft">
                  {l.language} · {l.pct}%
                </span>
              ))}
            </div>
          )}

          {result.detected_skills.length > 0 && (
            <div className="mb-4">
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">
                Detected skills {result.track_name && `(${result.track_name})`}
              </p>
              <div className="flex flex-col gap-1.5">
                {result.detected_skills.map((s) => (
                  <div key={s.node_id} className="flex items-center gap-2 text-sm">
                    <CheckCircle2 size={14} className="shrink-0 text-success-500" />
                    <span className="font-medium text-ink">{s.name}</span>
                    <span className="text-xs text-muted">— {s.evidence}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.recommendations.length > 0 && (
            <div>
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Recommendations</p>
              <ul className="flex flex-col gap-1.5 text-sm text-ink-soft">
                {result.recommendations.map((r, i) => (
                  <li key={i} className="flex gap-2">
                    <span className="text-brand-500">•</span> {r}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </Card>
  );
}

// ---------------------------------------------------------------------------
export default function StudentResume() {
  const [resume, setResume] = useState(null);
  const [score, setScore] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    Promise.all([resumeApi.me(), resumeApi.score()])
      .then(([resumeRes, scoreRes]) => {
        setResume(resumeRes.data);
        setScore(scoreRes.data);
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading || !resume) return <Loader full />;

  return (
    <div>
      <PageHeader title="Resume Builder" subtitle="Build once, reuse everywhere. AI can sharpen your wording — it never invents skills, numbers, or achievements you didn't have." />

      <div className="flex flex-col gap-5">
        <ScoreCard score={score} />
        <ProfileSection resume={resume} onSaved={(updated) => { setResume({ ...resume, ...updated }); load(); }} />
        <EducationSection resume={resume} onChanged={load} />
        <ExperienceSection resume={resume} onChanged={load} />
        <ProjectsSection resume={resume} onChanged={load} />
        <CertificationsSection resume={resume} onChanged={load} />
        <JDMatchSection />
        <GithubAnalyzerSection />
      </div>
    </div>
  );
}
