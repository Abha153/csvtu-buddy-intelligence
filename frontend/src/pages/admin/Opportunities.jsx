import { useEffect, useState } from "react";
import { Rocket } from "lucide-react";
import { opportunitiesApi } from "../../api/endpoints";
import { PageHeader, Card, Button, Input, Select, Textarea, EmptyState } from "../../components/Primitives";

const BRANCHES = ["CSE", "IT", "ECE", "EE", "ME", "CE"];

const EMPTY_FORM = {
  title: "",
  type: "internship",
  description: "",
  branch_tags: [],
  semester_min: 1,
  semester_max: 8,
  required_skills: [],
  deadline: "",
  link: "",
};

export default function AdminOpportunities() {
  const [opportunities, setOpportunities] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [skillInput, setSkillInput] = useState("");
  const [posting, setPosting] = useState(false);

  function load() {
    opportunitiesApi.listAll().then((res) => setOpportunities(res.data));
  }

  useEffect(() => {
    load();
  }, []);

  function toggleBranch(b) {
    setForm((f) => ({
      ...f,
      branch_tags: f.branch_tags.includes(b) ? f.branch_tags.filter((x) => x !== b) : [...f.branch_tags, b],
    }));
  }

  function addSkill() {
    if (!skillInput.trim()) return;
    setForm((f) => ({ ...f, required_skills: [...new Set([...f.required_skills, skillInput.trim()])] }));
    setSkillInput("");
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setPosting(true);
    try {
      await opportunitiesApi.create({ ...form, deadline: form.deadline || null });
      setForm(EMPTY_FORM);
      load();
    } finally {
      setPosting(false);
    }
  }

  return (
    <div>
      <PageHeader title="Opportunities" subtitle="Post internships, hackathons, and scholarships. Students see a personalized match %." />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <h3 className="mb-3 font-display text-base font-semibold text-ink">Post an opportunity</h3>
          <form onSubmit={handleSubmit} className="flex flex-col gap-3">
            <Input label="Title" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
            <Select label="Type" value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>
              <option value="internship">Internship</option>
              <option value="hackathon">Hackathon</option>
              <option value="scholarship">Scholarship</option>
              <option value="workshop">Workshop</option>
            </Select>
            <Textarea label="Description" rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />

            <div>
              <label className="mb-1.5 block text-sm font-medium text-ink-soft">Eligible branches (none = all)</label>
              <div className="flex flex-wrap gap-2">
                {BRANCHES.map((b) => (
                  <button
                    type="button"
                    key={b}
                    onClick={() => toggleBranch(b)}
                    className={`rounded-full border px-2.5 py-1 text-xs ${
                      form.branch_tags.includes(b) ? "border-brand-500 bg-brand-50 text-brand-600" : "border-border text-ink-soft"
                    }`}
                  >
                    {b}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <Input label="Min semester" type="number" min={1} max={8} value={form.semester_min} onChange={(e) => setForm({ ...form, semester_min: Number(e.target.value) })} />
              <Input label="Max semester" type="number" min={1} max={8} value={form.semester_max} onChange={(e) => setForm({ ...form, semester_max: Number(e.target.value) })} />
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-ink-soft">Required skills</label>
              <div className="mb-2 flex flex-wrap gap-2">
                {form.required_skills.map((s) => (
                  <span key={s} className="rounded-full bg-brand-50 px-2.5 py-1 text-xs text-brand-600">
                    {s}
                  </span>
                ))}
              </div>
              <div className="flex gap-2">
                <Input value={skillInput} onChange={(e) => setSkillInput(e.target.value)} className="flex-1" />
                <Button type="button" variant="secondary" onClick={addSkill}>
                  Add
                </Button>
              </div>
            </div>

            <Input label="Deadline" type="date" value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} />
            <Input label="Link" value={form.link} onChange={(e) => setForm({ ...form, link: e.target.value })} placeholder="https://…" />

            <Button type="submit" disabled={posting}>
              {posting ? "Posting…" : "Post opportunity"}
            </Button>
          </form>
        </Card>

        <div className="lg:col-span-2">
          <h3 className="mb-3 font-display text-base font-semibold text-ink">All opportunities</h3>
          {opportunities.length === 0 ? (
            <EmptyState icon={Rocket} title="Nothing posted yet" />
          ) : (
            <div className="flex flex-col gap-3">
              {opportunities.map((o) => (
                <Card key={o.id}>
                  <p className="text-xs font-medium capitalize text-brand-600">{o.type}</p>
                  <p className="mt-1 font-medium text-ink">{o.title}</p>
                  <p className="mt-1 text-sm text-muted">{o.description}</p>
                  <p className="mt-2 text-xs text-muted">
                    Semesters {o.semester_min}–{o.semester_max} · {o.branch_tags?.length ? o.branch_tags.join(", ") : "All branches"}
                  </p>
                </Card>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
