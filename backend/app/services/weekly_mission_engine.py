"""
Weekly Mission — Career Intelligence module.

Generates a small, real checklist of actions for the current week, tied to
the student's actual gaps and career goal, and tracks progress by counting
real evidence rows — never a stored "done" boolean that could go stale or
be faked. See models.WeeklyMission for what is and isn't persisted.

Mission items, this week:
  1. Complete 3 challenges           -> ChallengeAttempt.completed_at this week
  2. Improve <target skill> by +5%   -> StudentSkillProficiency vs the
                                         baseline captured when the mission
                                         was generated (target skill = the
                                         Next Best Action at generation time)
  3. Complete 1 mock interview       -> InterviewAttempt.completed_at this week
  4. Update your resume              -> Resume.updated_at this week
  5. Analyze a project or job desc.  -> GithubSkillSignal.detected_at OR
                                         JDGapSignal.analyzed_at this week

If the student has no career track selected yet, item 2 is omitted (there's
nothing to target) and the mission still generates with the other 4 items.
"""
from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.models import (
    ChallengeAttempt,
    ChallengeStatus,
    GithubSkillSignal,
    InterviewAttempt,
    InterviewAttemptStatus,
    JDGapSignal,
    Resume,
    StudentProfile,
    StudentSkillProficiency,
    WeeklyMission,
)
from app.services import skill_graph_engine as sge

CHALLENGES_TARGET = 3
SKILL_IMPROVEMENT_TARGET_PCT = 5.0


def _week_start(today: Optional[date] = None) -> date:
    today = today or date.today()
    return today - timedelta(days=today.weekday())  # Monday of this week


def get_or_create_weekly_mission(db: Session, student_id: str) -> WeeklyMission:
    week_start = _week_start()
    mission = (
        db.query(WeeklyMission)
        .filter(WeeklyMission.student_id == student_id, WeeklyMission.week_start_date == week_start)
        .first()
    )
    if mission:
        return mission

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == student_id).first()
    track_id = profile.career_goal_track_id if profile else None

    target_node_id = None
    target_baseline = None
    if track_id:
        nba = sge.pick_next_best_action(db, track_id, student_id)
        if nba:
            target_node_id = nba["node_id"]
            row = (
                db.query(StudentSkillProficiency)
                .filter(StudentSkillProficiency.student_id == student_id, StudentSkillProficiency.node_id == target_node_id)
                .first()
            )
            target_baseline = row.proficiency_pct if row else 0.0

    mission = WeeklyMission(
        student_id=student_id,
        week_start_date=week_start,
        track_id=track_id,
        target_node_id=target_node_id,
        target_node_baseline_pct=target_baseline,
    )
    db.add(mission)
    db.commit()
    db.refresh(mission)
    return mission


def weekly_mission_status(db: Session, student_id: str) -> dict:
    mission = get_or_create_weekly_mission(db, student_id)
    week_start_dt = datetime.combine(mission.week_start_date, datetime.min.time())

    items = []

    # 1. Complete N challenges this week
    challenges_done = (
        db.query(ChallengeAttempt)
        .filter(
            ChallengeAttempt.student_id == student_id,
            ChallengeAttempt.status == ChallengeStatus.completed,
            ChallengeAttempt.completed_at >= week_start_dt,
        )
        .count()
    )
    items.append(
        {
            "key": "complete_challenges",
            "title": f"Complete {CHALLENGES_TARGET} challenges",
            "progress": min(challenges_done, CHALLENGES_TARGET),
            "target": CHALLENGES_TARGET,
            "is_complete": challenges_done >= CHALLENGES_TARGET,
        }
    )

    # 2. Improve target skill (only if a track/target was set at generation)
    if mission.target_node_id:
        row = (
            db.query(StudentSkillProficiency)
            .filter(
                StudentSkillProficiency.student_id == student_id,
                StudentSkillProficiency.node_id == mission.target_node_id,
            )
            .first()
        )
        current = row.proficiency_pct if row else 0.0
        baseline = mission.target_node_baseline_pct or 0.0
        gained = max(0.0, current - baseline)
        node_name = mission.target_node.name if mission.target_node else "your target skill"
        items.append(
            {
                "key": "improve_target_skill",
                "title": f"Improve {node_name} by {SKILL_IMPROVEMENT_TARGET_PCT:.0f}%",
                "progress": round(min(gained, SKILL_IMPROVEMENT_TARGET_PCT), 1),
                "target": SKILL_IMPROVEMENT_TARGET_PCT,
                "is_complete": gained >= SKILL_IMPROVEMENT_TARGET_PCT,
            }
        )

    # 3. Complete 1 mock interview this week
    interview_done = (
        db.query(InterviewAttempt)
        .filter(
            InterviewAttempt.student_id == student_id,
            InterviewAttempt.status == InterviewAttemptStatus.completed,
            InterviewAttempt.completed_at >= week_start_dt,
        )
        .count()
    )
    items.append(
        {
            "key": "mock_interview",
            "title": "Complete a mock interview",
            "progress": min(interview_done, 1),
            "target": 1,
            "is_complete": interview_done >= 1,
        }
    )

    # 4. Update resume this week
    resume = db.query(Resume).filter(Resume.student_id == student_id).first()
    resume_updated = bool(resume and resume.updated_at and resume.updated_at >= week_start_dt)
    items.append(
        {
            "key": "update_resume",
            "title": "Update your resume",
            "progress": 1 if resume_updated else 0,
            "target": 1,
            "is_complete": resume_updated,
        }
    )

    # 5. Analyze a project (GitHub) or a job description this week
    github_this_week = (
        db.query(GithubSkillSignal)
        .filter(GithubSkillSignal.student_id == student_id, GithubSkillSignal.detected_at >= week_start_dt)
        .count()
    )
    jd_this_week = (
        db.query(JDGapSignal)
        .filter(JDGapSignal.student_id == student_id, JDGapSignal.analyzed_at >= week_start_dt)
        .count()
    )
    analyzed_something = (github_this_week + jd_this_week) > 0
    items.append(
        {
            "key": "analyze_project_or_jd",
            "title": "Analyze a GitHub project or job description",
            "progress": 1 if analyzed_something else 0,
            "target": 1,
            "is_complete": analyzed_something,
        }
    )

    completed_count = sum(1 for i in items if i["is_complete"])
    return {
        "week_start_date": mission.week_start_date.isoformat(),
        "items": items,
        "completed_count": completed_count,
        "total_count": len(items),
    }
