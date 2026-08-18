"""
Skill Graph engine — Career Intelligence module.

Deterministic-first, by design (see project spec):
  - Every proficiency roll-up, gap calculation, and "next best action" pick
    below is plain arithmetic over the database. Nothing here calls an LLM.
  - This keeps skill-gap numbers trustworthy and reproducible, and leaves
    room for an LLM to later sit *on top* of this data (e.g. to phrase a
    friendlier "why", or generate a project brief) without ever being the
    thing that decides whether a student's SIEM proficiency is 35% or 80%.

Data model recap (see app/models.py):
  - SkillNode: a node in a career's skill tree. Category nodes (e.g.
    "Networking") group leaf nodes (e.g. "TCP/IP"). Role nodes (e.g.
    "SOC Analyst") are terminal markers, not skills.
  - StudentSkillProficiency: a (student, leaf node) -> proficiency_pct row.
    Only leaf nodes are ever written here; category/role proficiency is
    always computed, never stored, so there is exactly one source of truth.
"""
from collections import defaultdict
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import SkillNode, StudentSkillProficiency

MASTERED_THRESHOLD = 80.0
LEARNING_THRESHOLD = 40.0

PRACTICE_SESSION_GAIN = 12.0  # deterministic bump from "Log Practice Session"


def slugify(text: str) -> str:
    slug = "".join(c.lower() if c.isalnum() else "-" for c in text)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")


# Deterministic icon lookup by track name — no DB column needed, no migration risk.
TRACK_ICONS = {
    "Cybersecurity": "🔐",
    "AI/ML": "🤖",
    "Cloud Computing": "☁️",
    "DevOps": "⚙️",
    "Software Development": "💻",
    "Data Science": "📊",
}


def track_icon(track_name: str) -> str:
    return TRACK_ICONS.get(track_name, "🎯")


def track_slug(track_name: str) -> str:
    return slugify(track_name)


class ComputedNode:
    """A SkillNode joined with this student's computed proficiency/status."""

    def __init__(self, node: SkillNode):
        self.node = node
        self.proficiency_pct: float = 0.0
        self.gap: float = 0.0
        self.status: str = "missing"  # mastered | learning | missing | role
        self.is_recommended_next: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.node.id,
            "slug": self.node.slug,
            "name": self.node.name,
            "category": self.node.category,
            "parent_id": self.node.parent_id,
            "required_level": self.node.required_level,
            "order_index": self.node.order_index,
            "is_role": self.node.is_role,
            "proficiency_pct": round(self.proficiency_pct, 1),
            "gap": round(self.gap, 1),
            "status": self.status,
            "is_recommended_next": self.is_recommended_next,
        }


def _status_for(proficiency: float) -> str:
    if proficiency >= MASTERED_THRESHOLD:
        return "mastered"
    if proficiency >= LEARNING_THRESHOLD:
        return "learning"
    return "missing"


def _load_nodes(db: Session, track_id: str) -> List[SkillNode]:
    return (
        db.query(SkillNode)
        .filter(SkillNode.track_id == track_id)
        .order_by(SkillNode.order_index)
        .all()
    )


def _roll_up(db: Session, student_id: str, nodes: List[SkillNode]) -> Dict[str, ComputedNode]:
    """
    Core recursive roll-up shared by every entry point below:
    category proficiency = avg(children), role proficiency = avg(top-level
    categories), leaf proficiency = the student's stored value (0 if none).
    """
    by_id: Dict[str, SkillNode] = {n.id: n for n in nodes}
    children: Dict[Optional[str], List[SkillNode]] = defaultdict(list)
    for n in nodes:
        children[n.parent_id].append(n)

    leaf_ids = [n.id for n in nodes if not children[n.id] and not n.is_role]
    prof_rows = (
        db.query(StudentSkillProficiency)
        .filter(
            StudentSkillProficiency.student_id == student_id,
            StudentSkillProficiency.node_id.in_(leaf_ids),
        )
        .all()
        if leaf_ids
        else []
    )
    leaf_proficiency = {r.node_id: r.proficiency_pct for r in prof_rows}
    computed: Dict[str, ComputedNode] = {n.id: ComputedNode(n) for n in nodes}

    # Categories that hold role nodes (e.g. "Career Roles") are excluded from
    # the "overall readiness" average below — otherwise a role node and its
    # own parent category would recurse into each other forever.
    role_bearing_category_ids = {
        n.parent_id for n in nodes if n.is_role and n.parent_id
    }
    top_level_skill_categories = [
        n for n in nodes if n.parent_id is None and not n.is_role and n.id not in role_bearing_category_ids
    ]

    def resolve(node_id: str) -> float:
        node = by_id[node_id]
        cnode = computed[node_id]
        kids = children[node_id]

        if node.is_role:
            values = [resolve(n.id) for n in top_level_skill_categories] or [0.0]
            prof = sum(values) / len(values)
        elif kids:
            values = [resolve(k.id) for k in kids]
            prof = sum(values) / len(values)
        else:
            prof = leaf_proficiency.get(node_id, 0.0)

        cnode.proficiency_pct = prof
        cnode.gap = max(0.0, node.required_level - prof)
        cnode.status = "role" if node.is_role else _status_for(prof)
        return prof

    for n in nodes:
        resolve(n.id)
    return computed


def pick_next_best_action(
    db: Session,
    track_id: str,
    student_id: str,
    nodes: Optional[List[SkillNode]] = None,
    computed: Optional[Dict[str, ComputedNode]] = None,
) -> Optional[dict]:
    """
    Picks exactly one leaf skill to recommend next.

    Rule (deterministic): among leaf skills that still have a gap, always
    prefer the EARLIEST category (by order_index) that isn't fully mastered
    yet. Within that category, this is prerequisite-aware: any leaf that is
    still effectively unstarted (proficiency below LEARNING_THRESHOLD) is
    treated as a foundation the later leaves in that same category depend
    on, and is picked first by order_index — even if a later leaf in the
    category has a numerically larger gap. Only once every leaf has cleared
    that foundational bar does selection fall back to "largest remaining
    gap" within the category. This mirrors a natural learning order
    (Networking before Cloud Security) without needing a full separate
    multi-parent prerequisite graph/table.
    """
    if nodes is None:
        nodes = _load_nodes(db, track_id)
    if not nodes:
        return None
    if computed is None:
        computed = _roll_up(db, student_id, nodes)

    children = defaultdict(list)
    for n in nodes:
        children[n.parent_id].append(n)

    top_categories = sorted(
        [n for n in nodes if n.parent_id is None and not n.is_role],
        key=lambda n: n.order_index,
    )

    for category in top_categories:
        candidates = [computed[leaf.id] for leaf in children[category.id] if computed[leaf.id].gap > 0]
        if not candidates:
            continue

        foundational = sorted(
            [c for c in candidates if c.proficiency_pct < LEARNING_THRESHOLD],
            key=lambda c: c.node.order_index,
        )
        is_prerequisite_pick = False
        if foundational:
            pick = foundational[0]
            # Only frame this as a "prerequisite" when there's a later,
            # more-advanced leaf in the same category actually waiting on
            # it — otherwise it's just the normal next skill, not a block.
            is_prerequisite_pick = any(c.node.order_index > pick.node.order_index for c in candidates)
        else:
            candidates.sort(key=lambda c: (-c.gap, c.node.order_index))
            pick = candidates[0]

        reward_xp = int(min(60, max(20, round(pick.gap / 2) + 20)))
        if is_prerequisite_pick:
            why = (
                f"{pick.node.name} is a foundation other skills in {category.name} build on, and it's "
                f"currently your weakest spot there ({pick.proficiency_pct:.0f}% vs a {pick.node.required_level:.0f}% target). "
                "Strengthening it first will make the more advanced skills in this category easier."
            )
        else:
            why = (
                f"Your path requires {pick.node.name} at {pick.node.required_level:.0f}%, "
                f"and your current level is {pick.proficiency_pct:.0f}%."
            )
        return {
            "title": f"Master {pick.node.name}",
            "why": why,
            "reward_xp": reward_xp,
            "node_id": pick.node.id,
            "node_slug": pick.node.slug,
            "category": category.name,
            "current_proficiency": round(pick.proficiency_pct, 1),
            "required_level": pick.node.required_level,
            "is_prerequisite": is_prerequisite_pick,
        }

    return None  # every leaf is at/above its required level


def compute_graph(db: Session, track_id: str, student_id: str) -> List[ComputedNode]:
    """Full skill graph for a track: every node, this student's proficiency,
    status, and which single node is the current Next Best Action."""
    nodes = _load_nodes(db, track_id)
    if not nodes:
        return []
    computed = _roll_up(db, student_id, nodes)

    nba = pick_next_best_action(db, track_id, student_id, nodes=nodes, computed=computed)
    if nba and nba.get("node_id") in computed:
        computed[nba["node_id"]].is_recommended_next = True

    return list(computed.values())


def skill_gap_summary(computed_nodes: List[ComputedNode]) -> dict:
    """Overall readiness % + a flat gap table, leaf skills only (categories/roles excluded from the average)."""
    child_parent_ids = {c.node.parent_id for c in computed_nodes if c.node.parent_id}
    leaves = [c for c in computed_nodes if c.status != "role" and c.node.id not in child_parent_ids]

    overall_gap = (sum(c.gap for c in leaves) / len(leaves)) if leaves else 0.0
    overall_readiness = round(max(0.0, 100.0 - overall_gap), 1)

    rows = sorted(
        [
            {
                "node_id": c.node.id,
                "name": c.node.name,
                "category": c.node.category,
                "required_level": c.node.required_level,
                "proficiency_pct": round(c.proficiency_pct, 1),
                "gap": round(c.gap, 1),
            }
            for c in leaves
        ],
        key=lambda r: -r["gap"],
    )
    return {"overall_readiness_pct": overall_readiness, "overall_gap_pct": round(overall_gap, 1), "rows": rows}


def log_practice_session(db: Session, student_id: str, node_id: str) -> StudentSkillProficiency:
    """Deterministic '+12% proficiency' bump. Honest placeholder for a future real
    assessment/IRT quiz engine — this endpoint does not pretend to grade anything."""
    row = (
        db.query(StudentSkillProficiency)
        .filter(StudentSkillProficiency.student_id == student_id, StudentSkillProficiency.node_id == node_id)
        .first()
    )
    if not row:
        row = StudentSkillProficiency(student_id=student_id, node_id=node_id, proficiency_pct=0.0)
        db.add(row)
    row.proficiency_pct = min(100.0, row.proficiency_pct + PRACTICE_SESSION_GAIN)
    db.commit()
    db.refresh(row)
    return row
