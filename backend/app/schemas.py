"""
Pydantic schemas — the request/response "shapes" for every endpoint.
Grouped by feature area to mirror app/models.py.
"""
from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field

from app.models import (
    AttendanceStatus,
    DisputeStatus,
    ExamType,
    FeedbackCategory,
    FeedbackStatus,
    NoticeCategory,
    NoticeSource,
    OpportunityType,
    ProficiencyLevel,
    RiskLevel,
    SkillEvidenceStatus,
    UserRole,
)


class ORMBase(BaseModel):
    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Resume Builder
# ---------------------------------------------------------------------------
class ResumeEducationIn(BaseModel):
    institution: str
    degree: str
    field_of_study: Optional[str] = None
    start_year: Optional[int] = None
    end_year: Optional[int] = None
    gpa: Optional[str] = None


class ResumeEducationOut(ORMBase):
    id: str
    institution: str
    degree: str
    field_of_study: Optional[str]
    start_year: Optional[int]
    end_year: Optional[int]
    gpa: Optional[str]


class ResumeExperienceIn(BaseModel):
    title: str
    organization: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    is_current: bool = False
    bullets: List[str] = Field(default_factory=list)
    sort_order: int = 0


class ResumeExperienceOut(ORMBase):
    id: str
    title: str
    organization: str
    start_date: Optional[str]
    end_date: Optional[str]
    is_current: bool
    bullets: List[str]
    sort_order: int


class ResumeProjectIn(BaseModel):
    title: str
    tech_stack: List[str] = Field(default_factory=list)
    link: Optional[str] = None
    bullets: List[str] = Field(default_factory=list)
    sort_order: int = 0


class ResumeProjectOut(ORMBase):
    id: str
    title: str
    tech_stack: List[str]
    link: Optional[str]
    bullets: List[str]
    sort_order: int


class ResumeCertificationIn(BaseModel):
    name: str
    issuer: Optional[str] = None
    year: Optional[int] = None
    credential_url: Optional[str] = None


class ResumeCertificationOut(ORMBase):
    id: str
    name: str
    issuer: Optional[str]
    year: Optional[int]
    credential_url: Optional[str]


class ResumeUpdateIn(BaseModel):
    headline: Optional[str] = None
    summary: Optional[str] = None
    github_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    portfolio_url: Optional[str] = None


class ResumeOut(ORMBase):
    id: str
    headline: Optional[str]
    summary: Optional[str]
    github_url: Optional[str]
    linkedin_url: Optional[str]
    portfolio_url: Optional[str]
    updated_at: datetime
    education: List[ResumeEducationOut]
    experience: List[ResumeExperienceOut]
    projects: List[ResumeProjectOut]
    certifications: List[ResumeCertificationOut]


class ResumeScoreSection(BaseModel):
    key: str
    label: str
    score_pct: float
    weight_pct: int


class ResumeScoreOut(BaseModel):
    overall_pct: float
    sections: List[ResumeScoreSection]


class ImproveTextIn(BaseModel):
    text: str
    section_type: str = "bullet"  # "bullet" | "summary"


class ImproveTextOut(BaseModel):
    improved_text: str
    ai_used: bool
    note: Optional[str] = None


class BulkImproveIn(BaseModel):
    bullets: List[str]
    section_type: str = "bullet"


class JDAnalyzeIn(BaseModel):
    job_description: str


class JDDetectedSkill(BaseModel):
    node_id: str
    name: str
    category: str
    required_level: float
    proficiency_pct: float
    status: str  # matched | partial | missing
    claimed_in_resume: bool


class JDImprovementItem(BaseModel):
    node_id: str
    name: str
    why: str
    action_label: str
    action_link: str


class JDAnalyzeOut(BaseModel):
    track_id: str
    track_name: str
    overall_match_pct: float
    detected_skills: List[JDDetectedSkill]
    matched_count: int
    partial_count: int
    missing_count: int
    biggest_gaps: List[JDDetectedSkill]
    improvement_plan: List[JDImprovementItem]
    note: Optional[str] = None


# ---------------------------------------------------------------------------
# GitHub / Project Analyzer
# ---------------------------------------------------------------------------
class GithubAnalyzeIn(BaseModel):
    repo_url: str


class GithubLanguageEntry(BaseModel):
    language: str
    pct: float


class GithubDetectedSkill(BaseModel):
    node_id: str
    name: str
    category: str
    evidence: str


class GithubMissingSkill(BaseModel):
    node_id: str
    name: str
    category: str


class GithubScores(BaseModel):
    documentation: float
    completeness: float
    activity: float
    career_alignment: Optional[float] = None
    overall: float


class GithubAnalyzeOut(BaseModel):
    repo_full_name: str
    description: Optional[str] = None
    primary_language: Optional[str] = None
    languages: List[GithubLanguageEntry]
    topics: List[str]
    stars: int
    is_archived: bool
    is_fork: bool
    last_pushed_at: Optional[str] = None
    license: Optional[str] = None
    html_url: Optional[str] = None
    scores: GithubScores
    track_name: Optional[str] = None
    detected_skills: List[GithubDetectedSkill]
    missing_recommended_skills: List[GithubMissingSkill]
    recommendations: List[str]


# ---------------------------------------------------------------------------
# Mock Interview
# ---------------------------------------------------------------------------
class InterviewQuestionOut(BaseModel):
    question_id: str
    index: int
    total: int
    category: str
    question_text: str


class InterviewStartIn(BaseModel):
    track_id: Optional[str] = None


class InterviewStartOut(BaseModel):
    attempt_id: str
    track_id: str
    track_name: str
    total_questions: int
    question: InterviewQuestionOut


class InterviewAnswerIn(BaseModel):
    question_id: str
    answer_text: str


class InterviewAnswerOut(BaseModel):
    model_config = {"protected_namespaces": ()}

    score_pct: float
    strengths: List[str]
    improvements: List[str]
    model_answer_notes: Optional[str] = None
    ai_used: bool
    answered_so_far: int
    total_questions: int
    next_question: Optional[InterviewQuestionOut] = None
    is_complete: bool


class InterviewBreakdownItem(BaseModel):
    question_text: str
    category: str
    score_pct: float
    strengths: List[str]
    improvements: List[str]


class InterviewResultOut(BaseModel):
    attempt_id: str
    overall_score_pct: float
    readiness_label: str
    total_questions: int
    breakdown: List[InterviewBreakdownItem]


class InterviewHistoryItem(BaseModel):
    attempt_id: str
    track_name: str
    overall_score_pct: float
    completed_at: Optional[datetime]


class InterviewReadinessOut(BaseModel):
    readiness_pct: Optional[float] = None
    based_on_attempts: int
    note: Optional[str] = None


# ---------------------------------------------------------------------------
# Skill Passport
# ---------------------------------------------------------------------------
class SkillPassportOverview(BaseModel):
    has_track: bool
    overall_score: float
    strong_skills_count: int
    needs_improvement_count: int
    evidence_backed_count: int
    recently_improved_count: int
    total_skills: int


class SkillPassportEntry(BaseModel):
    node_id: str
    name: str
    category: str
    required_level: float
    score: float
    proficiency_level: ProficiencyLevel
    confidence: float
    status: SkillEvidenceStatus
    evidence_count: int
    calculated_at: Optional[datetime] = None


class SkillPassportOut(BaseModel):
    track_id: Optional[str] = None
    track_name: Optional[str] = None
    overview: SkillPassportOverview
    skills: List[SkillPassportEntry]
    note: Optional[str] = None


class SkillEvidenceContribution(BaseModel):
    source: str
    strength: float
    weight: float
    detail: str
    occurred_at: Optional[str] = None


class SkillPassportDetailOut(BaseModel):
    node_id: str
    name: str
    category: str
    required_level: float
    score: float
    proficiency_level: ProficiencyLevel
    confidence: float
    status: SkillEvidenceStatus
    evidence_count: int
    calculated_at: Optional[datetime] = None
    contributions: List[SkillEvidenceContribution]
    missing_evidence_sources: List[str]
    recommended_action: str
    score_history: List[dict]


class SkillEvidenceTimelineItem(BaseModel):
    node_id: str
    skill_name: str
    source: str
    detail: str
    occurred_at: str


class SkillGapEntry(BaseModel):
    node_id: str
    name: str
    category: str
    score: float
    required_level: float
    status: str
    evidence_count: int


class SkillGapRecommendation(BaseModel):
    node_id: str
    name: str
    text: str


class JDHighValueMissing(BaseModel):
    node_id: str
    name: str
    status_at_analysis: str
    required_level: float
    analyzed_at: Optional[datetime] = None


class SkillGapsOut(BaseModel):
    weak_skills: List[SkillGapEntry]
    missing_skills: List[SkillGapEntry]
    insufficient_evidence_skills: List[SkillGapEntry]
    stale_evidence_skills: List[dict]
    high_value_missing_from_jd: List[JDHighValueMissing]
    recommendations: List[SkillGapRecommendation]


# ---------------------------------------------------------------------------
# Auth / Users
# ---------------------------------------------------------------------------
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: str
    role: UserRole = UserRole.student
    branch: Optional[str] = "CSE"
    semester: Optional[int] = 1


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(ORMBase):
    id: str
    email: EmailStr
    full_name: str
    role: UserRole
    branch: Optional[str]
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------------------------------------------------------------------------
# Student Profile
# ---------------------------------------------------------------------------
class StudentProfileUpdate(BaseModel):
    enrollment_no: Optional[str] = None
    branch: Optional[str] = None
    semester: Optional[int] = None
    phone: Optional[str] = None
    skills: Optional[List[str]] = None
    career_goal_track_id: Optional[str] = None
    bio: Optional[str] = None


class StudentProfileOut(ORMBase):
    id: str
    user_id: str
    enrollment_no: Optional[str]
    branch: str
    semester: int
    phone: Optional[str]
    skills: List[str] = []
    career_goal_track_id: Optional[str]
    bio: Optional[str]
    updated_at: datetime


class StudentFullProfile(BaseModel):
    user: UserOut
    profile: Optional[StudentProfileOut]


# ---------------------------------------------------------------------------
# Subjects / Enrollment
# ---------------------------------------------------------------------------
class SyllabusTopic(BaseModel):
    topic: str
    unit: Optional[int] = None
    pyq_frequency: int = 0  # how many past papers included this topic


class SubjectCreate(BaseModel):
    code: str
    name: str
    branch: str
    semester: int
    credits: int = 3
    syllabus_topics: List[SyllabusTopic] = []


class SubjectOut(ORMBase):
    id: str
    code: str
    name: str
    branch: str
    semester: int
    credits: int
    syllabus_topics: list = []


class EnrollmentCreate(BaseModel):
    student_id: str
    subject_id: str
    semester: int


class EnrollmentOut(ORMBase):
    id: str
    student_id: str
    subject_id: str
    semester: int
    subject: SubjectOut


# ---------------------------------------------------------------------------
# Notices
# ---------------------------------------------------------------------------
class NoticeCreate(BaseModel):
    title: str
    description: Optional[str] = None
    category: Optional[NoticeCategory] = None  # auto-classified if omitted
    source: NoticeSource = NoticeSource.manual
    source_url: Optional[str] = None
    branch_tags: List[str] = []
    semester_tags: List[int] = []


class NoticeOut(ORMBase):
    id: str
    title: str
    description: Optional[str]
    category: NoticeCategory
    source: NoticeSource
    source_url: Optional[str]
    branch_tags: list = []
    semester_tags: list = []
    published_at: datetime
    is_active: bool


# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------
class AttendanceMarkIn(BaseModel):
    student_id: str
    subject_id: str
    date: date
    status: AttendanceStatus


class AttendanceBulkMarkIn(BaseModel):
    subject_id: str
    date: date
    records: List[dict] = Field(
        description='[{"student_id": "...", "status": "present|absent|leave"}]'
    )


class AttendanceRecordOut(ORMBase):
    id: str
    student_id: str
    subject_id: str
    date: date
    status: AttendanceStatus
    marked_by: Optional[str]
    subject: SubjectOut


class SubjectAttendanceSummary(BaseModel):
    subject_id: str
    subject_name: str
    subject_code: str
    total_classes: int
    attended: int
    percentage: float
    required_percentage: float = 75.0
    classes_needed_to_recover: int  # how many MUST-attend to hit target
    safe_to_miss: int  # how many can still be missed and stay above target
    status: str  # "safe" | "warning" | "critical"


class AttendanceOverview(BaseModel):
    overall_percentage: float
    subjects: List[SubjectAttendanceSummary]


# ---------------------------------------------------------------------------
# Attendance Disputes
# ---------------------------------------------------------------------------
class DisputeCreate(BaseModel):
    attendance_record_id: str
    reason: str


class DisputeReview(BaseModel):
    status: DisputeStatus
    faculty_comment: Optional[str] = None


class DisputeOut(ORMBase):
    id: str
    attendance_record_id: str
    student_id: str
    reason: str
    status: DisputeStatus
    faculty_comment: Optional[str]
    reviewed_by: Optional[str]
    created_at: datetime
    resolved_at: Optional[datetime]


# ---------------------------------------------------------------------------
# Marks / Assignments
# ---------------------------------------------------------------------------
class MarkCreate(BaseModel):
    student_id: str
    subject_id: str
    exam_type: ExamType
    score: float
    max_score: float = 100


class MarkOut(ORMBase):
    id: str
    student_id: str
    subject_id: str
    exam_type: ExamType
    score: float
    max_score: float
    recorded_at: datetime
    subject: SubjectOut


class AssignmentCreate(BaseModel):
    subject_id: str
    title: str
    due_date: Optional[date] = None
    max_score: float = 100


class AssignmentOut(ORMBase):
    id: str
    subject_id: str
    title: str
    due_date: Optional[date]
    max_score: float


class AssignmentSubmissionIn(BaseModel):
    assignment_id: str
    is_submitted: bool = True
    score: Optional[float] = None


# ---------------------------------------------------------------------------
# Academic Risk Predictor
# ---------------------------------------------------------------------------
class RiskSnapshotOut(BaseModel):
    subject_id: str
    subject_name: str
    risk_score: float
    risk_level: RiskLevel
    factors: dict
    computed_at: datetime

    class Config:
        from_attributes = True


class RiskOverview(BaseModel):
    overall_risk_score: float
    overall_risk_level: RiskLevel
    subjects: List[RiskSnapshotOut]


# ---------------------------------------------------------------------------
# AI Academic Coach
# ---------------------------------------------------------------------------
class StudyPlanItemOut(BaseModel):
    id: str
    subject_id: str
    subject_name: str
    week_start_date: date
    topic: str
    priority_rank: int
    reason: Optional[str]
    is_completed: bool

    class Config:
        from_attributes = True


class StudyPlanGenerateRequest(BaseModel):
    subject_ids: Optional[List[str]] = None  # defaults to all enrolled subjects
    items_per_subject: int = 3


# ---------------------------------------------------------------------------
# Career & Skill Roadmap
# ---------------------------------------------------------------------------
class CareerTrackOut(ORMBase):
    id: str
    name: str
    description: Optional[str]
    slug: str = ""  # computed in the router — see services/skill_graph_engine.track_slug
    icon: str = "🎯"  # computed in the router — see services/skill_graph_engine.track_icon


class CareerMilestoneOut(ORMBase):
    id: str
    track_id: str
    semester: int
    title: str
    description: Optional[str]
    required_skills: list = []


class RoadmapMilestoneProgress(BaseModel):
    milestone: CareerMilestoneOut
    is_current_or_past: bool
    matched_skills: List[str]
    missing_skills: List[str]
    skill_match_percentage: float


class RoadmapOut(BaseModel):
    track: CareerTrackOut
    milestones: List[RoadmapMilestoneProgress]


class CareerGoalSelect(BaseModel):
    track_id: str


# --- Skill Graph (Career Intelligence module) -------------------------
class SkillNodeOut(BaseModel):
    id: str
    slug: str
    name: str
    category: str
    parent_id: Optional[str]
    required_level: float
    order_index: int
    is_role: bool
    proficiency_pct: float
    gap: float
    status: str  # mastered | learning | missing | role
    is_recommended_next: bool


class SkillGraphOut(BaseModel):
    track: CareerTrackOut
    nodes: List[SkillNodeOut]


class NextBestActionOut(BaseModel):
    title: str
    why: str
    reward_xp: int
    node_id: str
    node_slug: str
    category: str
    current_proficiency: float
    required_level: float
    is_prerequisite: bool = False


class CareerReadinessComponent(BaseModel):
    key: str
    label: str
    score_pct: float
    weight_pct: float


class CareerReadinessOut(BaseModel):
    score: float
    level: str
    breakdown: List[CareerReadinessComponent]
    computed_at: str
    has_track: bool
    notes: List[str]


class SkillGapRow(BaseModel):
    node_id: str
    name: str
    category: str
    required_level: float
    proficiency_pct: float
    gap: float


class SkillGapSummaryOut(BaseModel):
    track: CareerTrackOut
    overall_readiness_pct: float
    overall_gap_pct: float
    rows: List[SkillGapRow]


class PracticeLogOut(BaseModel):
    node_id: str
    proficiency_pct: float
    next_best_action: Optional[NextBestActionOut] = None


# ---------------------------------------------------------------------------
# 15-Minute Skill Challenge
# ---------------------------------------------------------------------------
class QuizQuestionCreate(BaseModel):
    node_id: str
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    correct_option: str = Field(..., pattern="^[A-Da-d]$")
    explanation: Optional[str] = None
    difficulty: str = "medium"


class QuizQuestionOut(ORMBase):
    """Admin/faculty view only — includes the answer key. Never returned from
    student-facing challenge endpoints (see ChallengeQuestionOut)."""

    id: str
    node_id: str
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    correct_option: str
    explanation: Optional[str]
    difficulty: str


class ChallengeQuestionOut(BaseModel):
    """Student-facing question shape — no correct_option, no explanation."""

    question_id: str
    index: int
    total: int
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str


class ChallengeStartIn(BaseModel):
    track_id: Optional[str] = None
    node_id: Optional[str] = None


class ChallengeStartOut(BaseModel):
    attempt_id: str
    node_id: str
    node_name: str
    track_id: str
    track_name: str
    total_questions: int
    time_limit_seconds: int
    question: ChallengeQuestionOut


class ChallengeAnswerIn(BaseModel):
    question_id: str
    selected_option: str = Field(..., pattern="^[A-Da-d]$")


class ChallengeAnswerOut(BaseModel):
    is_correct: bool
    correct_option: str
    explanation: Optional[str]
    correct_count_so_far: int
    answered_so_far: int
    total_questions: int
    next_question: Optional[ChallengeQuestionOut] = None
    is_complete: bool


class ChallengeResultOut(BaseModel):
    attempt_id: str
    node_id: str
    node_name: str
    correct_count: int
    total_questions: int
    score_pct: float
    xp_earned: int
    proficiency_before: float
    proficiency_after: float
    mastery_gain: float
    next_best_action: Optional[NextBestActionOut] = None


class ChallengeHistoryItem(BaseModel):
    attempt_id: str
    node_name: str
    track_name: str
    correct_count: int
    total_questions: int
    score_pct: float
    xp_earned: int
    completed_at: Optional[datetime]


# ---------------------------------------------------------------------------
# Opportunity Radar
# ---------------------------------------------------------------------------
class OpportunityCreate(BaseModel):
    title: str
    type: OpportunityType
    description: Optional[str] = None
    branch_tags: List[str] = []
    semester_min: int = 1
    semester_max: int = 8
    required_skills: List[str] = []
    deadline: Optional[date] = None
    link: Optional[str] = None


class OpportunityOut(ORMBase):
    id: str
    title: str
    type: OpportunityType
    description: Optional[str]
    branch_tags: list = []
    semester_min: int
    semester_max: int
    required_skills: list = []
    deadline: Optional[date]
    link: Optional[str]
    created_at: datetime


class OpportunityMatchOut(BaseModel):
    opportunity: OpportunityOut
    match_percentage: float


# ---------------------------------------------------------------------------
# Campus Feedback
# ---------------------------------------------------------------------------
class FeedbackCreate(BaseModel):
    category: FeedbackCategory
    description: str
    location: Optional[str] = None


class FeedbackOut(ORMBase):
    id: str
    category: FeedbackCategory
    description: str
    location: Optional[str]
    status: FeedbackStatus
    created_at: datetime


class FeedbackStatusUpdate(BaseModel):
    status: FeedbackStatus


class CampusHealthCategoryStat(BaseModel):
    category: FeedbackCategory
    total: int
    open: int
    in_review: int
    resolved: int


class CampusHealthDashboard(BaseModel):
    total_reports: int
    by_category: List[CampusHealthCategoryStat]
    open_count: int
    resolved_count: int


# ---------------------------------------------------------------------------
# Admin — Campus-wide summaries
# ---------------------------------------------------------------------------
class AdminOverview(BaseModel):
    total_students: int
    total_faculty: int
    total_notices: int
    open_disputes: int
    at_risk_students: int
    open_feedback: int


# ---------------------------------------------------------------------------
# Weekly Mission
# ---------------------------------------------------------------------------
class WeeklyMissionItemOut(BaseModel):
    key: str
    title: str
    progress: float
    target: float
    is_complete: bool


class WeeklyMissionOut(BaseModel):
    week_start_date: str
    items: List[WeeklyMissionItemOut]
    completed_count: int
    total_count: int
