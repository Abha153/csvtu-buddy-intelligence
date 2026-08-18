"""
All database models for CSVTU Buddy.

Grouped by feature area (matches the pitch deck's "Complete Feature Set"
slide) rather than split into one-file-per-model, so the whole schema can be
read top-to-bottom in one place. Each section is self-contained.
"""
import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Users & Roles  (Auth & Access — JWT + RBAC for Student / Faculty / Admin)
# ---------------------------------------------------------------------------
class UserRole(str, enum.Enum):
    student = "student"
    faculty = "faculty"
    admin = "admin"


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_uuid)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.student, index=True)
    branch = Column(String, nullable=True)  # e.g. CSE, ECE, ME
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    profile = relationship("StudentProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# Single Student Profile — entered once, used across every module
# ---------------------------------------------------------------------------
class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"), unique=True, nullable=False)
    enrollment_no = Column(String, unique=True, nullable=True)
    branch = Column(String, nullable=False, default="CSE")
    semester = Column(Integer, nullable=False, default=1)
    phone = Column(String, nullable=True)
    skills = Column(JSON, default=list)  # e.g. ["Python", "React", "SQL"]
    career_goal_track_id = Column(String, ForeignKey("career_tracks.id"), nullable=True)
    bio = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="profile")
    career_goal_track = relationship("CareerTrack")


# ---------------------------------------------------------------------------
# Resume Builder
#
# One Resume per student (like StudentProfile), with four child tables for
# the sections a real resume needs. Bullet points are stored as JSON string
# lists rather than one row per bullet — they're always read/written as a
# whole per entry, never queried individually, so a child table would just
# add joins with no real benefit.
# ---------------------------------------------------------------------------
class Resume(Base):
    __tablename__ = "resumes"

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), unique=True, nullable=False)
    headline = Column(String, nullable=True)  # e.g. "Aspiring SOC Analyst | CSE, CSVTU"
    summary = Column(Text, nullable=True)
    github_url = Column(String, nullable=True)
    linkedin_url = Column(String, nullable=True)
    portfolio_url = Column(String, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    education = relationship("ResumeEducation", back_populates="resume", cascade="all, delete-orphan", order_by="desc(ResumeEducation.end_year)")
    experience = relationship("ResumeExperience", back_populates="resume", cascade="all, delete-orphan")
    projects = relationship("ResumeProject", back_populates="resume", cascade="all, delete-orphan")
    certifications = relationship("ResumeCertification", back_populates="resume", cascade="all, delete-orphan")


class ResumeEducation(Base):
    __tablename__ = "resume_education"

    id = Column(String, primary_key=True, default=gen_uuid)
    resume_id = Column(String, ForeignKey("resumes.id"), nullable=False, index=True)
    institution = Column(String, nullable=False)
    degree = Column(String, nullable=False)
    field_of_study = Column(String, nullable=True)
    start_year = Column(Integer, nullable=True)
    end_year = Column(Integer, nullable=True)
    gpa = Column(String, nullable=True)

    resume = relationship("Resume", back_populates="education")


class ResumeExperience(Base):
    __tablename__ = "resume_experience"

    id = Column(String, primary_key=True, default=gen_uuid)
    resume_id = Column(String, ForeignKey("resumes.id"), nullable=False, index=True)
    title = Column(String, nullable=False)
    organization = Column(String, nullable=False)
    start_date = Column(String, nullable=True)  # free-text ("Jun 2025") — resumes rarely need real Date math
    end_date = Column(String, nullable=True)
    is_current = Column(Boolean, default=False)
    bullets = Column(JSON, default=list)  # list[str]
    sort_order = Column(Integer, default=0)

    resume = relationship("Resume", back_populates="experience")


class ResumeProject(Base):
    __tablename__ = "resume_projects"

    id = Column(String, primary_key=True, default=gen_uuid)
    resume_id = Column(String, ForeignKey("resumes.id"), nullable=False, index=True)
    title = Column(String, nullable=False)
    tech_stack = Column(JSON, default=list)  # list[str]
    link = Column(String, nullable=True)
    bullets = Column(JSON, default=list)  # list[str]
    sort_order = Column(Integer, default=0)

    resume = relationship("Resume", back_populates="projects")


class ResumeCertification(Base):
    __tablename__ = "resume_certifications"

    id = Column(String, primary_key=True, default=gen_uuid)
    resume_id = Column(String, ForeignKey("resumes.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    issuer = Column(String, nullable=True)
    year = Column(Integer, nullable=True)
    credential_url = Column(String, nullable=True)

    resume = relationship("Resume", back_populates="certifications")


# ---------------------------------------------------------------------------
# Mock Interview
#
# Tied to CareerTrack (not SkillNode) — interview questions are role-level
# ("Tell me about a time you..."), not single-skill-level like quiz
# questions. Evaluation is keyword/key-point matching against
# InterviewQuestion.key_points by default (transparent, deterministic, no
# hidden randomness), with an optional LLM pass for richer feedback that
# follows the exact same graceful-fallback pattern as resume_engine's
# improve_wording() — see services/interview_engine.py.
# ---------------------------------------------------------------------------
class InterviewCategory(str, enum.Enum):
    technical = "technical"
    behavioral = "behavioral"


class InterviewAttemptStatus(str, enum.Enum):
    in_progress = "in_progress"
    completed = "completed"


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(String, primary_key=True, default=gen_uuid)
    track_id = Column(String, ForeignKey("career_tracks.id"), nullable=False, index=True)
    category = Column(Enum(InterviewCategory), nullable=False, default=InterviewCategory.technical)
    question_text = Column(Text, nullable=False)
    # Key points a strong answer should touch on — used for deterministic
    # keyword-based scoring AND shown back to the student as "what a strong
    # answer covers" so the score is never a black box.
    key_points = Column(JSON, default=list)  # list[str]
    model_answer_notes = Column(Text, nullable=True)  # optional short guidance shown after answering
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    track = relationship("CareerTrack")


class InterviewAttempt(Base):
    __tablename__ = "interview_attempts"

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    track_id = Column(String, ForeignKey("career_tracks.id"), nullable=False)
    question_ids = Column(JSON, nullable=False, default=list)  # fixed order at start, same pattern as ChallengeAttempt
    status = Column(Enum(InterviewAttemptStatus), default=InterviewAttemptStatus.in_progress, index=True)
    overall_score_pct = Column(Float, nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    track = relationship("CareerTrack")


class InterviewAnswer(Base):
    __tablename__ = "interview_answers"
    __table_args__ = (UniqueConstraint("attempt_id", "question_id", name="uq_interview_attempt_question"),)

    id = Column(String, primary_key=True, default=gen_uuid)
    attempt_id = Column(String, ForeignKey("interview_attempts.id"), nullable=False, index=True)
    question_id = Column(String, ForeignKey("interview_questions.id"), nullable=False)
    answer_text = Column(Text, nullable=False)
    score_pct = Column(Float, nullable=False)
    matched_key_points = Column(JSON, default=list)  # list[str] — which key_points were actually found
    strengths = Column(JSON, default=list)  # list[str]
    improvements = Column(JSON, default=list)  # list[str]
    ai_used = Column(Boolean, default=False)
    answered_at = Column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Subjects & Enrollment (shared reference data used by attendance/risk/coach)
# ---------------------------------------------------------------------------
class Subject(Base):
    __tablename__ = "subjects"

    id = Column(String, primary_key=True, default=gen_uuid)
    code = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    branch = Column(String, nullable=False)
    semester = Column(Integer, nullable=False)
    credits = Column(Integer, default=3)
    # Syllabus units + how often each has appeared in previous-year papers.
    # e.g. [{"topic": "Normalization", "pyq_frequency": 5, "unit": 2}, ...]
    syllabus_topics = Column(JSON, default=list)


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("student_id", "subject_id", name="uq_student_subject"),)

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False)
    subject_id = Column(String, ForeignKey("subjects.id"), nullable=False)
    semester = Column(Integer, nullable=False)

    subject = relationship("Subject")


# ---------------------------------------------------------------------------
# Automatic Notice Engine
# ---------------------------------------------------------------------------
class NoticeCategory(str, enum.Enum):
    exam = "exam"
    fee = "fee"
    result = "result"
    circular = "circular"
    general = "general"


class NoticeSource(str, enum.Enum):
    website = "website"
    drive = "drive"
    manual = "manual"


class Notice(Base):
    __tablename__ = "notices"

    id = Column(String, primary_key=True, default=gen_uuid)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    category = Column(Enum(NoticeCategory), default=NoticeCategory.general, index=True)
    source = Column(Enum(NoticeSource), default=NoticeSource.manual)
    source_url = Column(String, nullable=True)
    branch_tags = Column(JSON, default=list)  # empty list = applies to everyone
    semester_tags = Column(JSON, default=list)
    published_at = Column(DateTime, default=datetime.utcnow, index=True)
    created_by = Column(String, ForeignKey("users.id"), nullable=True)
    is_active = Column(Boolean, default=True)


# ---------------------------------------------------------------------------
# Attendance Intelligence + Dispute Workflow
# ---------------------------------------------------------------------------
class AttendanceStatus(str, enum.Enum):
    present = "present"
    absent = "absent"
    leave = "leave"


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    subject_id = Column(String, ForeignKey("subjects.id"), nullable=False, index=True)
    date = Column(Date, nullable=False, default=datetime.utcnow)
    status = Column(Enum(AttendanceStatus), nullable=False)
    marked_by = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    subject = relationship("Subject")


class DisputeStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class AttendanceDispute(Base):
    __tablename__ = "attendance_disputes"

    id = Column(String, primary_key=True, default=gen_uuid)
    attendance_record_id = Column(String, ForeignKey("attendance_records.id"), nullable=False)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    reason = Column(Text, nullable=False)
    status = Column(Enum(DisputeStatus), default=DisputeStatus.pending, index=True)
    faculty_comment = Column(Text, nullable=True)
    reviewed_by = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    attendance_record = relationship("AttendanceRecord")


# ---------------------------------------------------------------------------
# Marks & Assignments (fuel the Academic Risk Predictor)
# ---------------------------------------------------------------------------
class ExamType(str, enum.Enum):
    quiz = "quiz"
    midterm = "midterm"
    endsem = "endsem"
    assignment = "assignment"


class Mark(Base):
    __tablename__ = "marks"

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    subject_id = Column(String, ForeignKey("subjects.id"), nullable=False, index=True)
    exam_type = Column(Enum(ExamType), nullable=False)
    score = Column(Float, nullable=False)
    max_score = Column(Float, nullable=False, default=100)
    recorded_at = Column(DateTime, default=datetime.utcnow)

    subject = relationship("Subject")


class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(String, primary_key=True, default=gen_uuid)
    subject_id = Column(String, ForeignKey("subjects.id"), nullable=False)
    title = Column(String, nullable=False)
    due_date = Column(Date, nullable=True)
    max_score = Column(Float, default=100)
    created_by = Column(String, ForeignKey("users.id"), nullable=True)

    subject = relationship("Subject")


class AssignmentSubmission(Base):
    __tablename__ = "assignment_submissions"
    __table_args__ = (UniqueConstraint("assignment_id", "student_id", name="uq_assignment_student"),)

    id = Column(String, primary_key=True, default=gen_uuid)
    assignment_id = Column(String, ForeignKey("assignments.id"), nullable=False)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    is_submitted = Column(Boolean, default=False)
    score = Column(Float, nullable=True)
    submitted_at = Column(DateTime, nullable=True)

    assignment = relationship("Assignment")


# ---------------------------------------------------------------------------
# Academic Risk Predictor (output snapshots, recomputed on demand)
# ---------------------------------------------------------------------------
class RiskLevel(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"


class RiskSnapshot(Base):
    __tablename__ = "risk_snapshots"

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    subject_id = Column(String, ForeignKey("subjects.id"), nullable=False)
    risk_score = Column(Float, nullable=False)  # 0-100, higher = riskier
    risk_level = Column(Enum(RiskLevel), nullable=False)
    factors = Column(JSON, default=dict)  # breakdown used for explainability
    computed_at = Column(DateTime, default=datetime.utcnow, index=True)

    subject = relationship("Subject")


# ---------------------------------------------------------------------------
# AI Academic Coach — weekly "study this first" list
# ---------------------------------------------------------------------------
class StudyPlanItem(Base):
    __tablename__ = "study_plan_items"

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    subject_id = Column(String, ForeignKey("subjects.id"), nullable=False)
    week_start_date = Column(Date, nullable=False, index=True)
    topic = Column(String, nullable=False)
    priority_rank = Column(Integer, nullable=False)  # 1 = highest priority
    reason = Column(String, nullable=True)  # e.g. "Appeared in 5/6 previous papers"
    is_completed = Column(Boolean, default=False)

    subject = relationship("Subject")


# ---------------------------------------------------------------------------
# Career & Skill Roadmap
# ---------------------------------------------------------------------------
class CareerTrack(Base):
    __tablename__ = "career_tracks"

    id = Column(String, primary_key=True, default=gen_uuid)
    name = Column(String, unique=True, nullable=False)  # Cybersecurity, AI/ML, Placement...
    description = Column(Text, nullable=True)


class CareerMilestone(Base):
    __tablename__ = "career_milestones"

    id = Column(String, primary_key=True, default=gen_uuid)
    track_id = Column(String, ForeignKey("career_tracks.id"), nullable=False)
    semester = Column(Integer, nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    required_skills = Column(JSON, default=list)

    track = relationship("CareerTrack")


# ---------------------------------------------------------------------------
# Skill Graph (Career Intelligence module)
#
# Deliberately separate from CareerTrack/CareerMilestone above rather than
# replacing them: CareerMilestone stays as the semester-wise roadmap, this
# is the finer-grained proficiency DAG that powers the Skill Graph, the
# Skill Gap table, and the Next Best Action engine. Both hang off the same
# CareerTrack so one career hub can show both views.
#
# No columns were added to any existing table (CareerTrack included) to
# avoid a migration step — this app has no Alembic wiring, only
# `Base.metadata.create_all()` on boot, which creates missing TABLES but
# will not ALTER existing ones. These two tables are brand new, so
# create_all() picks them up safely on the next startup.
# ---------------------------------------------------------------------------
class SkillNode(Base):
    __tablename__ = "skill_nodes"
    __table_args__ = (UniqueConstraint("track_id", "slug", name="uq_track_skill_slug"),)

    id = Column(String, primary_key=True, default=gen_uuid)
    track_id = Column(String, ForeignKey("career_tracks.id"), nullable=False, index=True)
    parent_id = Column(String, ForeignKey("skill_nodes.id"), nullable=True, index=True)
    slug = Column(String, nullable=False)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False)  # top-level grouping label, e.g. "Networking"
    required_level = Column(Float, nullable=False, default=70.0)  # target proficiency %
    order_index = Column(Integer, nullable=False, default=0)  # learning sequence within the track
    # Terminal job-title nodes (e.g. "SOC Analyst"). Rendered distinctly and
    # never have their own tracked proficiency — see skill_graph_engine.py.
    is_role = Column(Boolean, default=False)

    track = relationship("CareerTrack")
    parent = relationship("SkillNode", remote_side=[id])


class StudentSkillProficiency(Base):
    __tablename__ = "student_skill_proficiency"
    __table_args__ = (UniqueConstraint("student_id", "node_id", name="uq_student_node"),)

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    node_id = Column(String, ForeignKey("skill_nodes.id"), nullable=False, index=True)
    proficiency_pct = Column(Float, nullable=False, default=0.0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    node = relationship("SkillNode")


# ---------------------------------------------------------------------------
# 15-Minute Skill Challenge
#
# Replaces the flat "+12% on click" placeholder in skill_graph_engine.py's
# log_practice_session() with a real quiz engine: 10 questions pulled from a
# skill node's question bank, answered one at a time (no correct_option ever
# sent to the client), scored, and turned into a performance-weighted
# proficiency gain instead of a fixed bump.
#
# QuizQuestion hangs off SkillNode (not Subject) because the challenge is
# driven by the career Skill Graph, not the academic syllabus — a student
# practices "SIEM" because their Cybersecurity path needs it, independent of
# which CSVTU subject that maps to.
# ---------------------------------------------------------------------------
class ChallengeStatus(str, enum.Enum):
    in_progress = "in_progress"
    completed = "completed"
    abandoned = "abandoned"


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id = Column(String, primary_key=True, default=gen_uuid)
    node_id = Column(String, ForeignKey("skill_nodes.id"), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    option_a = Column(String, nullable=False)
    option_b = Column(String, nullable=False)
    option_c = Column(String, nullable=False)
    option_d = Column(String, nullable=False)
    correct_option = Column(String, nullable=False)  # "A" | "B" | "C" | "D" — never sent to students
    explanation = Column(Text, nullable=True)
    difficulty = Column(String, nullable=False, default="medium")  # easy | medium | hard
    created_by = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    node = relationship("SkillNode")


class ChallengeAttempt(Base):
    __tablename__ = "challenge_attempts"

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    node_id = Column(String, ForeignKey("skill_nodes.id"), nullable=False, index=True)
    track_id = Column(String, ForeignKey("career_tracks.id"), nullable=False)
    # Fixed at start so the question order/set can't shift mid-attempt even
    # if the question bank changes while the student is answering.
    question_ids = Column(JSON, nullable=False, default=list)
    status = Column(Enum(ChallengeStatus), default=ChallengeStatus.in_progress, index=True)
    correct_count = Column(Integer, default=0)
    xp_earned = Column(Integer, default=0)
    proficiency_before = Column(Float, nullable=True)
    proficiency_after = Column(Float, nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    node = relationship("SkillNode")
    track = relationship("CareerTrack")


class ChallengeAnswer(Base):
    __tablename__ = "challenge_answers"
    __table_args__ = (UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question"),)

    id = Column(String, primary_key=True, default=gen_uuid)
    attempt_id = Column(String, ForeignKey("challenge_attempts.id"), nullable=False, index=True)
    question_id = Column(String, ForeignKey("quiz_questions.id"), nullable=False)
    selected_option = Column(String, nullable=False)
    is_correct = Column(Boolean, nullable=False)
    answered_at = Column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Skill Passport (Career Intelligence module)
#
# A persistent, evidence-backed read of the SAME SkillNode graph used by the
# Skill Graph / Skill Gap / Next Best Action views above — deliberately NOT
# a second skill taxonomy. What Skill Passport adds on top:
#
#   1. A transparent, deterministic 0-100 SCORE + PROFICIENCY LEVEL + STATUS
#      per leaf skill, computed from real evidence across every existing
#      feature (challenges, interviews, resume, GitHub) — see
#      services/skill_passport_engine.py for the full formula.
#   2. A small EVIDENCE RECEIPT for the two sources that aren't already
#      persisted anywhere (GitHub analysis, JD analysis are both "compute
#      fresh, don't store" by design — see those services' docstrings).
#      These two tables store only a node reference + a one-line detail,
#      never the full analysis payload, so nothing is duplicated.
#      Challenge and Interview evidence need no new table at all — they're
#      read directly from ChallengeAttempt/InterviewAnswer, which already
#      persist everything the passport needs. Resume evidence is likewise
#      read live from Resume/StudentProfile, exactly like jd_analyzer does.
#   3. A persisted, versioned ASSESSMENT SNAPSHOT (current) + HISTORY
#      (append-only) so scores are explainable after the fact and a future
#      change to the scoring formula can never silently reinterpret old
#      history — every row records which formula_version produced it.
# ---------------------------------------------------------------------------
class ProficiencyLevel(str, enum.Enum):
    beginner = "beginner"
    developing = "developing"
    intermediate = "intermediate"
    advanced = "advanced"
    expert = "expert"


class SkillEvidenceStatus(str, enum.Enum):
    verified = "verified"              # objective evidence (challenge/interview), score >= 70
    supported = "supported"            # objective evidence, score >= 40
    inferred = "inferred"              # only self-reported evidence (resume/GitHub claim)
    needs_improvement = "needs_improvement"  # objective evidence exists but score < 40
    missing = "missing"                # no evidence at all


class EvidenceSourceType(str, enum.Enum):
    challenge = "challenge"
    interview = "interview"
    resume = "resume"
    github = "github"


class GithubSkillSignal(Base):
    """One receipt per (student, node, repo): 'this repo's GitHub analysis
    detected this skill'. Upserted on re-analysis of the same repo so
    re-running the analyzer never inflates evidence count. The full
    analysis (languages, README, scores, ...) is intentionally NOT stored
    here — see services/github_analyzer.py; only the fact + a one-line
    reason that this counted as skill evidence."""
    __tablename__ = "github_skill_signals"
    __table_args__ = (UniqueConstraint("student_id", "node_id", "repo_full_name", name="uq_github_signal"),)

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    node_id = Column(String, ForeignKey("skill_nodes.id"), nullable=False, index=True)
    repo_full_name = Column(String, nullable=False)
    detail = Column(String, nullable=False)  # e.g. "Detected from repository language statistics (~62% of code)."
    detected_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, index=True)

    node = relationship("SkillNode")


class JDGapSignal(Base):
    """One receipt per (student, node): 'the most recent JD analysis that
    mentioned this skill found it missing/partial'. Used only for the
    Skill Passport's 'high-value missing skills from JD analysis' gap
    signal — never used as positive skill evidence. Upserted so only the
    latest analysis per skill is kept (a JD from months ago shouldn't keep
    driving today's recommendations)."""
    __tablename__ = "jd_gap_signals"
    __table_args__ = (UniqueConstraint("student_id", "node_id", name="uq_jd_gap_signal"),)

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    node_id = Column(String, ForeignKey("skill_nodes.id"), nullable=False, index=True)
    node_name = Column(String, nullable=False)
    status_at_analysis = Column(String, nullable=False)  # "missing" | "partial"
    required_level = Column(Float, nullable=False)
    analyzed_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, index=True)

    node = relationship("SkillNode")


class SkillAssessmentSnapshot(Base):
    """The CURRENT deterministic Skill Passport assessment for (student,
    node) — one row per skill, overwritten in place on recalculation.
    `explanation` carries the full score breakdown (per-source
    contributions) so the frontend never has to re-derive "why" from raw
    evidence rows."""
    __tablename__ = "skill_assessment_snapshots"
    __table_args__ = (UniqueConstraint("student_id", "node_id", name="uq_passport_student_node"),)

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    node_id = Column(String, ForeignKey("skill_nodes.id"), nullable=False, index=True)
    score = Column(Float, nullable=False, default=0.0)
    proficiency_level = Column(Enum(ProficiencyLevel), nullable=False, default=ProficiencyLevel.beginner)
    confidence = Column(Float, nullable=False, default=0.0)
    status = Column(Enum(SkillEvidenceStatus), nullable=False, default=SkillEvidenceStatus.missing)
    evidence_count = Column(Integer, nullable=False, default=0)
    formula_version = Column(String, nullable=False, default="v1")
    calculated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, index=True)
    explanation = Column(JSON, default=dict)  # {"contributions": [...], "notes": [...]}

    node = relationship("SkillNode")


class SkillAssessmentHistory(Base):
    """Append-only. One row is written per (student, node) every time
    recalculate() runs and the score actually changes, so 'Skill Progress
    Over Time' has real timestamped data points instead of a single
    mutable snapshot."""
    __tablename__ = "skill_assessment_history"

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    node_id = Column(String, ForeignKey("skill_nodes.id"), nullable=False, index=True)
    score = Column(Float, nullable=False)
    proficiency_level = Column(Enum(ProficiencyLevel), nullable=False)
    status = Column(Enum(SkillEvidenceStatus), nullable=False)
    formula_version = Column(String, nullable=False, default="v1")
    recorded_at = Column(DateTime, default=datetime.utcnow, index=True)

    node = relationship("SkillNode")


# ---------------------------------------------------------------------------
# Weekly Mission
# ---------------------------------------------------------------------------
class WeeklyMission(Base):
    """One row per (student, week_start_date) — generated once when the
    student first views their mission for that week (see
    weekly_mission_engine.get_or_create_weekly_mission). Only the target
    skill + its baseline proficiency are persisted, since that baseline has
    to be fixed at generation time to measure real progress against; every
    other mission item's progress is computed live from existing evidence
    tables (ChallengeAttempt, InterviewAttempt, Resume, GithubSkillSignal,
    JDGapSignal) each time the mission is fetched, never stored as a
    separate "done" flag that could drift out of sync with reality."""
    __tablename__ = "weekly_missions"
    __table_args__ = (UniqueConstraint("student_id", "week_start_date", name="uq_student_week"),)

    id = Column(String, primary_key=True, default=gen_uuid)
    student_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    week_start_date = Column(Date, nullable=False, index=True)
    track_id = Column(String, ForeignKey("career_tracks.id"), nullable=True)
    target_node_id = Column(String, ForeignKey("skill_nodes.id"), nullable=True)
    target_node_baseline_pct = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    target_node = relationship("SkillNode")


# ---------------------------------------------------------------------------
# Opportunity Radar
# ---------------------------------------------------------------------------
class OpportunityType(str, enum.Enum):
    internship = "internship"
    hackathon = "hackathon"
    scholarship = "scholarship"
    workshop = "workshop"


class Opportunity(Base):
    __tablename__ = "opportunities"

    id = Column(String, primary_key=True, default=gen_uuid)
    title = Column(String, nullable=False)
    type = Column(Enum(OpportunityType), nullable=False, index=True)
    description = Column(Text, nullable=True)
    branch_tags = Column(JSON, default=list)  # [] = all branches
    semester_min = Column(Integer, default=1)
    semester_max = Column(Integer, default=8)
    required_skills = Column(JSON, default=list)
    deadline = Column(Date, nullable=True)
    link = Column(String, nullable=True)
    posted_by = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Campus Feedback System  →  admin "Campus Health" dashboard
# ---------------------------------------------------------------------------
class FeedbackCategory(str, enum.Enum):
    wifi = "wifi"
    lab = "lab"
    library = "library"
    hostel = "hostel"
    academic = "academic"
    other = "other"


class FeedbackStatus(str, enum.Enum):
    open = "open"
    in_review = "in_review"
    resolved = "resolved"


class FeedbackReport(Base):
    __tablename__ = "feedback_reports"

    id = Column(String, primary_key=True, default=gen_uuid)
    # Kept for audit/anti-spam only. Admin-facing aggregate endpoints never
    # return this field, which is what makes the dashboard "anonymized".
    student_id = Column(String, ForeignKey("users.id"), nullable=False)
    category = Column(Enum(FeedbackCategory), nullable=False, index=True)
    description = Column(Text, nullable=False)
    location = Column(String, nullable=True)
    status = Column(Enum(FeedbackStatus), default=FeedbackStatus.open, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
