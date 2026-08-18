# CSVTU Buddy

An AI-ready personal companion for CSVTU students — from university-wide information (notices) down to individual student action (attendance, risk, coaching, career, resume, interviews, opportunities, feedback) — anchored by a **Career Intelligence module**: a career picker students are never locked into, an interactive skill graph, a deterministic skill-gap engine, a graded 15-minute skill challenge, a mock interview simulator, a resume builder, a GitHub project analyzer, and a single evidence-backed "Next Best Action" recommendation.

This README is generated from the actual source code in this repository (routers, models, tests, configuration), not from a feature roadmap. Anything not yet implemented is labeled **Planned**, not described as working.

## 1. Overview

CSVTU Buddy is a full-stack web app for engineering students at CSVTU-affiliated colleges. It combines:

- **Academic tracking** — attendance, marks, assignments, notices, an explainable academic-risk score, and an attendance-dispute workflow between students and faculty.
- **Career Intelligence** — a skill graph per career track, a deterministic skill-gap/"Next Best Action" engine, a weekly mission generator, a graded 15-minute skill challenge, a mock interview simulator with deterministic scoring, a resume builder with a job-description gap matcher, a GitHub project analyzer, and a Skill Passport that rolls all of the above into one evidence-backed proficiency score per skill.
- **Role-based dashboards** for students, faculty, and admins, with JWT authentication and server-enforced RBAC.

The design principle running through the Career Intelligence module is **deterministic first, AI second**: every proficiency number, gap calculation, and recommendation is plain arithmetic over rows already in the database (see `app/services/skill_graph_engine.py`, `skill_passport_engine.py`, `career_readiness_engine.py`). An LLM (`OPENAI_API_KEY`, optional) is only ever used to *rephrase* wording — resume bullet points, coach explanations, mock-interview feedback — never to decide a score. If no key is configured, the app falls back to the deterministic/rules-based text automatically; nothing breaks.

## 2. Features

Status legend: **Implemented** (working end-to-end, backend + frontend + tests where applicable) · **Partial** (backend logic exists but is simplified/rules-based rather than the more advanced version implied by the name) · **Planned** (not in the codebase yet).

### Academic Intelligence
- Attendance tracking, subject-wise records, shortage detection — **Implemented**
- Attendance dispute workflow (student raises → faculty reviews) — **Implemented**
- Marks and assignments (record, submit, grade) — **Implemented**
- Notices (post/list/deactivate, admin + faculty authoring) — **Implemented**
- Academic risk score — an **explainable weighted formula** over attendance/marks/assignments, not a trained ML model — **Implemented** (labeled honestly as rules-based, not AI)
- AI Academic Coach — PYQ-frequency + risk-weighted study plan ranking, works fully offline; an optional `OPENAI_API_KEY` call rewrites the *reasoning text* only, with a silent fallback to the deterministic reason if unset or if the call fails — **Implemented**

### Career Intelligence
- Career Hub with a persistent, no-lock-in career switcher across 6 tracks (Cybersecurity, AI/ML, Cloud Computing, DevOps, Software Development, Data Science) — **Implemented**
- Interactive Skill Graph (category → leaf skill DAG) with mastered/learning/missing/recommended-next states — **Implemented**
- Deterministic Skill Gap table and single-pick Next Best Action recommender (`app/services/skill_graph_engine.py`) — **Implemented**
- Semester-wise career roadmap (`CareerMilestone`) — **Implemented**
- **15-Minute Skill Challenge** — a real graded quiz (up to 10 questions per attempt from a per-skill question bank, correct answers withheld from the client, performance-weighted proficiency gain) — **Implemented**, replacing the earlier flat "+12% on click" placeholder (that flat bump still exists as `skill_graph_engine.log_practice_session`, kept only as a fallback path)
- Weekly Mission — a 4-5 item weekly checklist generated from real evidence rows (challenges completed, skill improvement, interview taken, resume updated, GitHub/JD analyzed this week), not a stored "done" flag — **Implemented**
- Career Readiness Indicator — a transparent weighted blend (Technical Skills 30% / Career Skills 10% / Projects 20% / Resume 15% / Interview 15% / GitHub 10%) of scores each already computed elsewhere in the app — **Implemented**
- Skill Passport — a 0-100 evidence-backed score, proficiency level, and status per skill, computed from challenge attempts, interview answers, resume claims, and GitHub signals, with a timeline of evidence and gap list — **Implemented**

### Interview Intelligence
- Mock Interview simulator — question bank per career track (technical + behavioral), one question at a time, no timer — **Implemented**
- Deterministic scoring against author-defined key points (substring match), with matched/missing points shown back to the student — **Implemented**
- Optional LLM rewrite of the strengths/improvements bullets (same fed-facts, no-hallucination pattern as the AI Coach); silently falls back to the deterministic bullets without a key — **Implemented**
- Interview Readiness score (average of the last 3 completed attempts) and attempt history — **Implemented**

### Resume Intelligence
- Resume builder — education, experience, projects, certifications (full CRUD) — **Implemented**
- Deterministic resume completeness score — **Implemented**
- AI wording improvement for bullet points via `OPENAI_API_KEY`, with the original text returned unmodified (and a note) when no key is configured — **Implemented**
- Job Description gap matcher — matches pasted JD text against the student's *actual* Skill Graph nodes for their selected track (word-boundary substring match, no separate skill taxonomy, no LLM); a skill mentioned in the JD but outside the student's track is reported as "unmapped" rather than guessed at — **Implemented**

### GitHub Intelligence
- GitHub Project Analyzer — given a public repo URL, detects skill signals from repo languages/topics/README against the student's Skill Graph nodes — **Implemented**, surfaced inside the Resume and Skill Passport pages (no standalone page)
- Works unauthenticated (60 req/hr GitHub API limit) or with an optional `GITHUB_TOKEN` (5,000 req/hr) — **Implemented**
- Deliberately does not persist full analysis results — only a small evidence receipt (`GithubSkillSignal`) is stored so the Skill Passport has something to point to without duplicating GitHub's data

### Faculty / Admin
- Faculty dashboard: attendance marking (single + bulk), dispute review queue, assignment grading — **Implemented**
- Admin dashboard: platform overview, user list/deactivation, opportunities and feedback moderation — **Implemented**
- Campus feedback with a "campus health" aggregate dashboard — **Implemented**

### Other
- Opportunity matching (internships/hackathons/scholarships) against a student's profile — **Implemented**
- Real-time alerts over a native FastAPI WebSocket endpoint — **Implemented**, in-memory connection manager (single-instance only — see §12 Known Limitations)
- JWT authentication + role-based access control (student/faculty/admin), enforced server-side via `require_role` dependencies, not just hidden in frontend routing — **Implemented**
- Demo data for 6 branches, 12 students, 6 faculty, and a full career-intelligence question bank (interview + quiz questions) across all 6 career tracks — **Implemented**

### Explicitly not built
- AI Career Advisor chat, AI Project Generator, and a side-by-side "what-if" Career Switch Simulator (distinct from the career switcher, which *is* built) — **Planned**
- Adaptive/IRT-style question selection for the 15-Minute Challenge (question order is currently randomized, not ability-adapted) — **Planned**
- Gamification beyond the XP number already returned by challenges/Next Best Action (no levels/streaks/badges) — **Planned**
- Database migrations via Alembic (currently `Base.metadata.create_all()` only — see §11) — **Planned**

## 3. Tech Stack

This is what the codebase actually runs on today:

| Layer | Technology | Notes |
|---|---|---|
| Frontend | **React 19**, Vite 8, Tailwind CSS v4, React Router 7, Axios, Recharts, Lucide Icons, date-fns | SPA, no SSR/Next.js |
| Backend | **FastAPI 0.115**, Pydantic v2.9 (`pydantic-settings`), Uvicorn | REST + a native WebSocket endpoint for live alerts |
| ORM / DB access | **SQLAlchemy 2.0** (declarative Core/ORM) | `Base.metadata.create_all()` on boot — see §11 |
| Database | SQLite by default (zero-setup local dev) → **PostgreSQL** in production / via `docker-compose` | Swapping is a single `DATABASE_URL` change; `psycopg2-binary` is in `requirements.txt` |
| Auth | JWT access tokens (`python-jose`) + bcrypt password hashing (`passlib`/`bcrypt`) + role-based access control | Enforced server-side, see §9 |
| Real-time | Native FastAPI WebSocket endpoint (`app/routers/ws.py`) | In-memory connection manager — single-instance only, see §12 |
| AI / LLM | Optional `OPENAI_API_KEY` (OpenAI Chat Completions API via `requests`) enhances AI Coach reasoning, resume wording, and mock-interview feedback | Every deterministic score/number stays LLM-free; see §10 |
| GitHub | Optional `GITHUB_TOKEN` raises the unauthenticated GitHub REST API rate limit | Public repos work without it |
| Testing | `pytest` (backend, 48 tests), `oxlint` (frontend lint) | See §8 |
| CI | GitHub Actions (`.github/workflows/ci.yml`) | Backend tests + frontend lint/build on push/PR to `main`/`master` |
| Deployment | Render (backend, via Dockerfile) + Vercel (frontend) | See §7 |

**On `alembic`:** it's listed in `requirements.txt` but not wired up (no `alembic.ini`, no migrations folder). Schema changes in this project are additive-only — new tables are picked up automatically by `create_all()`; changing an *existing* table's columns is avoided to prevent breaking anyone's already-seeded database.

## 4. Project Structure

```text
csvtu-buddy/
├── .env.example                    # Docker Compose / full-stack variables
├── .github/workflows/ci.yml        # backend tests + frontend lint/build
├── docker-compose.yml              # Postgres + backend (frontend runs separately)
├── backend/
│   ├── app/
│   │   ├── core/                   # config.py, security.py, deps.py (JWT + RBAC)
│   │   ├── routers/                # auth, students, subjects, notices, attendance,
│   │   │                           # academics, disputes, risk, coach, career,
│   │   │                           # challenges, resume, opportunities, feedback,
│   │   │                           # github, interview, skill_passport, admin, ws
│   │   ├── services/
│   │   │   ├── skill_graph_engine.py       # deterministic skill-graph / gap / NBA
│   │   │   ├── challenge_engine.py         # 15-minute graded quiz engine
│   │   │   ├── interview_engine.py         # mock interview + deterministic scoring
│   │   │   ├── resume_engine.py            # resume score + AI wording (optional)
│   │   │   ├── jd_analyzer.py              # job-description gap matcher
│   │   │   ├── github_analyzer.py          # GitHub repo skill-signal detector
│   │   │   ├── skill_passport_engine.py    # evidence-backed per-skill score
│   │   │   ├── career_readiness_engine.py  # weighted readiness blend
│   │   │   ├── weekly_mission_engine.py    # weekly checklist generator
│   │   │   ├── attendance_engine.py, coach_engine.py, risk_engine.py, notice_engine.py
│   │   │   ├── opportunity_matcher.py, connection_manager.py (WebSocket)
│   │   ├── db.py, models.py, schemas.py
│   │   ├── seed.py                 # demo data: users, subjects, 6 career skill
│   │   │                           # trees, interview + quiz question banks
│   │   └── main.py
│   ├── tests/                      # pytest — 48 tests across 6 files
│   ├── requirements.txt
│   ├── .env.example
│   ├── Dockerfile, .dockerignore
│   └── .gitignore
├── frontend/
│   ├── src/
│   │   ├── api/                    # client.js, endpoints.js (one export per feature area)
│   │   ├── context/                # AuthContext, CareerContext
│   │   ├── hooks/                  # useRealtimeAlerts.js (WebSocket)
│   │   ├── components/
│   │   │   └── career/             # SkillGraph, NextBestAction, WeeklyMission, CareerReadiness
│   │   └── pages/
│   │       ├── student/            # Dashboard, Career, Challenge, Interview, Resume,
│   │       │                       # SkillPassport, Attendance, Risk, Coach, Disputes,
│   │       │                       # Opportunities, Feedback, Notices, Profile
│   │       ├── faculty/            # Dashboard, Attendance, Disputes
│   │       ├── admin/              # Dashboard, Users, Opportunities, Feedback
│   │       └── shared/             # NoticesManage
│   ├── package.json, package-lock.json
│   ├── vercel.json, vite.config.js
│   ├── .env.example
│   └── .gitignore
└── LICENSE, .gitignore
```

## 5. Architecture

```text
React 19 / Vite SPA  (frontend/)
        │  Axios (REST) + native WebSocket
        ▼
FastAPI backend  (backend/app/)
        │
        ├── JWT auth + RBAC (core/deps.py, core/security.py)
        │
        ├── Deterministic engines (services/*_engine.py, jd_analyzer.py)
        │       — skill graph, gap, next-best-action, challenge scoring,
        │         interview scoring, resume score, career readiness,
        │         skill passport, weekly mission — all plain arithmetic
        │         over SQLAlchemy models, no LLM in the loop
        │
        ├── Optional AI calls (OpenAI Chat Completions, `requests`)
        │       — resume wording, coach reasoning, interview feedback
        │       — graceful, silent fallback to deterministic text if
        │         OPENAI_API_KEY is unset or the call fails
        │
        └── Optional GitHub REST API calls (github_analyzer.py)
                — public repos work unauthenticated; GITHUB_TOKEN raises
                  the rate limit
        │
        ▼
SQLAlchemy ORM → SQLite (local dev) or PostgreSQL (docker-compose / production)
```

No message queue, no separate AI microservice, no Next.js SSR — a single FastAPI process and a single SPA build, matching what's actually configured in `docker-compose.yml` / `vercel.json`.

## 6. Environment Variables

All variables below are read by the code (verified against `app/core/config.py` and `frontend/src/api/client.js`) — nothing here is aspirational.

### `backend/.env.example` — for running FastAPI locally (`uvicorn app.main:app --reload`)

| Variable | Required | Purpose |
|---|---|---|
| `ENV` | No (default `development`) | `production` enables stricter startup validation — see §11 |
| `DATABASE_URL` | No (default `sqlite:///./csvtu_buddy.db`) | SQLAlchemy connection string; swap to a `postgresql://...` URL for Postgres |
| `JWT_SECRET_KEY` | **Yes in production** | Signs JWT access tokens. Startup fails fast if `ENV=production` and this is still the placeholder default |
| `JWT_ALGORITHM` | No (default `HS256`) | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No (default `1440`) | Token lifetime |
| `CORS_ORIGINS` | **Yes in production** | Comma-separated allowed frontend origins |
| `OPENAI_API_KEY` | No | Enables AI wording for Coach/Resume/Interview feedback; app works fully without it |
| `OPENAI_MODEL` | No (default `gpt-4o-mini`) | Model used for the optional AI calls above |
| `GITHUB_TOKEN` | No | Raises GitHub API rate limit from 60/hr to 5,000/hr for the project analyzer |
| `SEED_DEMO_DATA` | No (default `true`) | Seeds demo users/data on startup; set `false` for a real deployment |

### `.env.example` (root) — for `docker compose up`

Same backend variables as above, plus `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB`, which `docker-compose.yml` reads directly (not through the FastAPI settings object) to configure the `db` service.

### `frontend/.env.example` — for `npm run dev` / `npm run build`

| Variable | Required | Purpose |
|---|---|---|
| `VITE_API_URL` | No (default `http://127.0.0.1:8000`) | Backend base URL. Only `VITE_*` variables are exposed to browser code — never put a backend secret here |
| `VITE_WS_URL` | No (default `ws://127.0.0.1:8000`) | WebSocket base URL for live alerts |

**Never commit a real `.env` file, database password, or API key.** `.gitignore` ignores `.env` and `.env.*` everywhere while explicitly allow-listing the three `.env.example` files above so they stay trackable.

## 7. Local Setup

### 7.1 Backend

Recommended Python version: **Python 3.12**

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python --version
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create your environment file:

```powershell
copy .env.example .env
```

This copies `backend/.env.example` (SQLite, zero setup) when run from the `backend` directory.

Start FastAPI:

```powershell
uvicorn app.main:app --reload
```

- API: `http://127.0.0.1:8000`
- Interactive docs (Swagger UI): `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

On startup, the backend creates the local SQLite database and seeds demo data automatically when `SEED_DEMO_DATA=true` (the default).

### 7.2 Frontend

Open a second terminal:

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open `http://localhost:5173`.

## 8. Testing

### Backend

```bash
cd backend
python -m compileall -q app tests
pytest -q
```

Verified in this repository: `python -m compileall` passes with no errors, and **48 tests pass** across `tests/test_career_readiness_api.py`, `test_challenge_flow.py`, `test_next_best_action_prerequisites.py`, `test_production_config.py`, `test_skill_passport_api.py`, `test_skill_passport_engine.py`, and `test_weekly_mission_api.py`. Tests run against an isolated SQLite database (no external services required).

### Frontend

```bash
cd frontend
npm ci
npm run lint     # oxlint
npm run build    # vite build → frontend/dist
```

Verified in this repository: lint reports 0 errors (2 harmless Fast Refresh warnings on files that export both a context and a hook — a common React pattern, not a bug), and the production build completes successfully.

### CI

`.github/workflows/ci.yml` runs on every push/PR to `main`/`master`: a `backend` job (`compileall` + `pytest`) and a `frontend` job (`npm ci`, `npm run lint`, `npm run build`). No secrets are required for CI — tests use a local SQLite database and the optional AI/GitHub features degrade gracefully without keys.

## 9. Authentication & Security

- Passwords are hashed with bcrypt (`passlib`); plaintext passwords are never stored.
- Access tokens are signed JWTs (`python-jose`) with a configurable expiry (`ACCESS_TOKEN_EXPIRE_MINUTES`).
- Role-based access control is enforced **server-side** via a `require_role(...)` FastAPI dependency checked on protected routes (e.g. faculty-only attendance marking, admin-only user management) — not just hidden in frontend routing.
- `app/core/config.py` fails fast at startup if `ENV=production` and `JWT_SECRET_KEY` is still the placeholder default, or if `CORS_ORIGINS` is empty. The `JWT_SECRET_KEY` check is covered by `tests/test_production_config.py`; the `CORS_ORIGINS` check is present in the same validator but does not have a dedicated test yet.
- CORS origins are explicit and configurable, not wildcarded, in the deployed configuration guidance below.
- Demo credentials (`seed.py`) are for local development/demo only — set `SEED_DEMO_DATA=false` for a real deployment.

## 10. AI Integration

AI is used narrowly, and only where it can't silently corrupt a score:

| Feature | What the AI does | Context given to it | Fallback if no `OPENAI_API_KEY` |
|---|---|---|---|
| AI Academic Coach | Rewrites the *reason* a study item was recommended | The already-computed item + its deterministic reason | Shows the deterministic reason as-is |
| Resume wording | Rewrites a bullet point for clarity/impact | The student's own bullet text | Returns the original text with a note that AI enhancement isn't configured |
| Mock Interview feedback | Rewrites strengths/improvements into more natural phrasing | The question, the student's answer, and the **already-detected** matched/missing key points (the AI cannot add facts beyond what was deterministically detected) | Returns the deterministic bullets ("Covered: X", "Consider mentioning: Y") |

In every case above, the underlying **score is computed deterministically before the AI call**, and the AI call can only affect wording, never the number. All three call the OpenAI Chat Completions API directly via `requests` (no SDK) and fail silently — a timeout, bad response, or missing key never breaks the endpoint, it just returns the deterministic version.

The GitHub Project Analyzer and Job Description matcher use **no LLM at all** — both are deterministic pattern/substring matching against the student's real Skill Graph nodes, by design (see the module docstrings in `jd_analyzer.py` / `github_analyzer.py`), specifically to avoid a model hallucinating a skill that isn't actually in the analyzed text.

## 11. Database / Migrations

This project uses SQLAlchemy's `Base.metadata.create_all()` on startup — **there are no Alembic migrations**, despite `alembic` being listed in `requirements.txt` (unused: no `alembic.ini`, no migrations folder). This means:

- New tables are created automatically on first boot against an empty database.
- Changes to an *existing* table's columns are not supported without manually altering the database — the codebase avoids doing this anywhere, adding new tables instead when new data is needed.
- For a hosted Postgres database (e.g. Neon), the same `create_all()` call runs on backend startup and creates any missing tables; it will not migrate an existing table's schema.

## 12. Docker Compose

From the project root:

```bash
cp .env.example .env
docker compose up --build
```

This starts PostgreSQL (`csvtu_buddy` db/user) and the backend on `http://localhost:8000`. The Compose file falls back to local-development defaults if `.env` is omitted, but any shared/staging environment should supply its own database password and JWT secret. Run the frontend separately with `npm run dev` (see §7.2) — it is intentionally not containerized, for fast hot-reload; a commented-out `frontend` service is included in `docker-compose.yml` for anyone who wants to containerize a production preview build instead.

> **Note on this environment:** Docker itself could not be exercised in the environment used to prepare this repository (no `docker` binary available), so `docker compose config`/`build` were not run here. `docker-compose.yml` and `.github/workflows/ci.yml` were validated as syntactically correct YAML, and the equivalent Python environment (same dependencies, same `Base.metadata.create_all()` + seed path) was run directly against SQLite and Postgres-compatible SQLAlchemy code with no errors. Please run `docker compose up --build` yourself before relying on it in a new environment.

## 13. Deployment

### Backend → Render

1. Create a new Web Service on Render and connect the GitHub repository.
2. Set the root directory to `backend`.
3. Deploy using the existing `Dockerfile`.
4. Configure `ENV=production`, `DATABASE_URL` (e.g. a Neon Postgres connection string), a strong random `JWT_SECRET_KEY`, `CORS_ORIGINS` (the deployed Vercel URL), and any optional `OPENAI_API_KEY`/`GITHUB_TOKEN`.
5. Keep `SEED_DEMO_DATA=false` for a real production database unless you intentionally want the demo accounts/data.

### Frontend → Vercel

1. Import the GitHub repository into Vercel.
2. Set the root directory to `frontend`.
3. Build command `npm run build`, output directory `dist` (already configured via `vercel.json`'s SPA rewrite rule).
4. Configure `VITE_API_URL` and `VITE_WS_URL` to point at the Render backend (`https://...`/`wss://...`). Never add backend secrets (JWT key, database URL, GitHub token) to Vercel.
5. Deploy, then make sure the backend `CORS_ORIGINS` contains the exact Vercel frontend URL.

## 14. Career Intelligence Module — Specification

### 14.1 Data model (additive only — no existing table was altered)

```text
CareerTrack (existing)
  └── CareerMilestone (existing — powers the Roadmap tab)

SkillNode                                StudentSkillProficiency
  id, track_id, parent_id (self-FK),       id, student_id, node_id,
  slug, name, category,                    proficiency_pct, updated_at
  required_level, order_index, is_role

QuizQuestion (15-min Challenge)          InterviewQuestion / InterviewAttempt / InterviewAnswer
  id, node_id, question_text,              id, track_id, category, question_text,
  option_a..d, correct_option,             key_points, model_answer_notes /
  explanation, difficulty                  attempt + answer records with scores
```

- **Category nodes** (e.g. "Version Control") group **leaf nodes** (e.g. "Git"). Only leaves get a `StudentSkillProficiency` row — a category's displayed proficiency is the *computed* average of its children, never stored.
- **Role nodes** (e.g. "DevOps Engineer") are terminal markers, not skills; their "proficiency" is a computed overall-readiness reading.
- The same leaf **name** can legitimately exist on more than one track's tree as a *distinct* `SkillNode` row (e.g. "CLI" appears under Cybersecurity, Cloud Computing, and DevOps; "Docker" under Cloud Computing and DevOps; "Git" under DevOps and Software Development). Question retrieval always filters by `node_id`, so each track-specific node needs, and has, its own seeded question bank — `seed.py`'s `_seed_quiz_questions` seeds every matching node for a given leaf name, not just the first one found.

### 14.2 Next Best Action — the recommendation rule

Among leaf skills that still have a gap, always prefer the **earliest category** (by `order_index`) that isn't fully mastered yet, then within that category pick the leaf with the **largest gap**. Reward XP scales with gap size, also computed, not hardcoded per skill.

## 15. Known Limitations

- **WebSocket state is in-memory** (`connection_manager.py`) — fine for a single backend instance; multiple Render instances would need shared pub/sub (e.g. Redis) to broadcast alerts consistently.
- **No Alembic migrations** — see §11. `create_all()` only adds new tables; existing-column changes require a manual database change.
- **GitHub API rate limits** — 60 requests/hour unauthenticated; set `GITHUB_TOKEN` to raise this to 5,000/hour.
- **AI features require an external API key** (`OPENAI_API_KEY`) to go beyond the deterministic fallback text; the app is fully functional and honestly labeled without one.
- **Demo/seed data** (`SEED_DEMO_DATA=true`) is meant for local development and demos — disable it for a real deployment.
- **`datetime.utcnow()` deprecation warnings** appear during tests (Python 3.12 deprecates naive-UTC datetimes in favor of timezone-aware ones). These are warnings only — all 48 backend tests still pass — but the codebase has not yet been migrated to `datetime.now(timezone.utc)` throughout.
- **Question banks are curated, not adaptive** — the 15-Minute Challenge and Mock Interview draw a random subset from a fixed per-skill/per-track question bank; there is no IRT/adaptive difficulty selection.

## 16. Roadmap

### Implemented
Everything listed as **Implemented** in §2.

### Planned
- AI Career Advisor chat, AI Project Generator
- Side-by-side Career Switch Simulator
- Adaptive/IRT-based question selection
- Gamification (levels, streaks, badges) beyond the existing XP number
- Alembic-based schema migrations
- Redis-backed WebSocket pub/sub for multi-instance deployment

## 17. Repository Safety Checklist

Before making the repository public:

- Do not commit `.env` files, database files, API keys, JWT secrets, or private tokens — `.gitignore` covers `.env`/`.env.*` (allow-listing only the three `.env.example` files), `*.db`/`*.sqlite*`, `node_modules/`, Python caches, and IDE/OS files.
- Replace all production secrets in Render/Vercel/GitHub settings rather than storing them in source.
- Review the demo credentials in `backend/app/seed.py`; set `SEED_DEMO_DATA=false` in production.
- This MVP uses `Base.metadata.create_all()` rather than Alembic migrations (§11).
- WebSocket state is in-memory, so multiple backend replicas require shared pub/sub infrastructure (§15).
- **Renamed identifiers:** this project was renamed from "Student 360 AI" to "CSVTU Buddy" throughout, including the SQLite filename (`student360.db` → `csvtu_buddy.db`), Postgres user/db/volume names in `docker-compose.yml`, and the `localStorage` auth keys (`s360_token`/`s360_user` → `csvtu_buddy_token`/`csvtu_buddy_user`). Anyone with an existing local SQLite file or Postgres volume under the old names starts fresh under the new ones.

## 18. License

Released under the [MIT License](LICENSE) — see the `LICENSE` file for the full text and copyright notice.
