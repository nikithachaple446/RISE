import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Goal, IdentifySession, Skill, SkillProgress, User
from ..schemas import GoalCreate, GoalUpdate, ProgressUpdate

router = APIRouter(prefix="/api", tags=["progress"])

NEXT_STEPS = {
    "ssc": [
        "Compare Intermediate streams using the 10th module, not only college prestige.",
        "Talk to two seniors from different streams about weekly study load.",
        "Complete the Identify questionnaire if you are undecided.",
    ],
    "intermediate": [
        "Read the counselling guide and bookmark the official portal for your stream.",
        "Shortlist colleges using affiliation and official closing ranks — not WhatsApp PDFs.",
        "Start one foundation skill (maths, English, or programming) that your target course needs.",
    ],
    "degree": [
        "Add one internship or faculty project this year.",
        "Pick a postgraduate or job track and list its real eligibility rules.",
        "Track two skills in the Skill module.",
    ],
    "btech": [
        "Keep a programming or core-tool habit and one project you can explain.",
        "Write a one-page resume and get it reviewed.",
        "Set a placement or GATE/higher-study goal in Evolve.",
    ],
    "other": [
        "Write down your last qualification and a realistic next credential.",
        "Use Research to browse courses and official learning portals.",
        "Set one 30-day learning goal.",
    ],
}


@router.get("/dashboard")
def dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    skills = db.query(Skill).all()
    progress_rows = db.query(SkillProgress).filter(SkillProgress.user_id == current_user.id).all()
    relevant_skills = [
        skill
        for skill in skills
        if current_user.education_level in skill.education_levels.split(",")
        or current_user.education_level == "other"
    ]
    relevant_skill_ids = {skill.id for skill in relevant_skills}
    by_skill = {
        row.skill_id: row.status
        for row in progress_rows
        if row.skill_id in relevant_skill_ids
    }
    completed = sum(1 for status in by_skill.values() if status == "completed")
    in_progress = sum(1 for status in by_skill.values() if status == "in_progress")
    goals = db.query(Goal).filter(Goal.user_id == current_user.id).order_by(Goal.created_at.desc()).all()
    identified = (
        db.query(IdentifySession)
        .filter(IdentifySession.user_id == current_user.id)
        .order_by(IdentifySession.created_at.desc())
        .first()
    )
    total = max(len(relevant_skills), 1)
    percent = round(((completed + 0.5 * in_progress) / total) * 100)
    return {
        "user": {
            "full_name": current_user.full_name,
            "education_level": current_user.education_level,
        },
        "progress": {
            "completed_skills": completed,
            "in_progress_skills": in_progress,
            "tracked_skills": sum(1 for value in by_skill.values() if value != "not_started"),
            "percent": min(percent, 100),
        },
        "goals_count": len(goals),
        "active_goals": sum(1 for g in goals if g.status == "active"),
        "goal_preview": [
            {"id": goal.id, "title": goal.title, "notes": goal.notes}
            for goal in goals
            if goal.status == "active"
        ][:3],
        "has_identify": identified is not None,
        "latest_recommendations": json.loads(identified.recommendations) if identified else None,
        "next_steps": NEXT_STEPS.get(current_user.education_level, NEXT_STEPS["other"]),
    }


@router.get("/progress")
def list_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    skills = db.query(Skill).all()
    rows = {
        row.skill_id: row
        for row in db.query(SkillProgress).filter(SkillProgress.user_id == current_user.id).all()
    }
    items = []
    for skill in skills:
        levels = [part.strip() for part in skill.education_levels.split(",")]
        if current_user.education_level not in levels and current_user.education_level != "other":
            continue
        row = rows.get(skill.id)
        items.append(
            {
                "skill_id": skill.id,
                "name": skill.name,
                "category": skill.category,
                "status": row.status if row else "not_started",
            }
        )
    return {"items": items}


@router.put("/progress/{skill_id}")
def update_progress(
    skill_id: int,
    payload: ProgressUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    skill = db.get(Skill, skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found.")
    levels = {part.strip() for part in skill.education_levels.split(",")}
    if current_user.education_level != "other" and current_user.education_level not in levels:
        raise HTTPException(status_code=404, detail="Skill not found.")
    row = (
        db.query(SkillProgress)
        .filter(SkillProgress.user_id == current_user.id, SkillProgress.skill_id == skill_id)
        .first()
    )
    if not row:
        row = SkillProgress(user_id=current_user.id, skill_id=skill_id, status=payload.status)
        db.add(row)
    else:
        row.status = payload.status
    db.commit()
    return {"skill_id": skill_id, "status": row.status}


@router.get("/goals")
def list_goals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    rows = db.query(Goal).filter(Goal.user_id == current_user.id).order_by(Goal.created_at.desc()).all()
    return {
        "items": [
            {
                "id": g.id,
                "title": g.title,
                "notes": g.notes,
                "status": g.status,
                "created_at": g.created_at,
            }
            for g in rows
        ]
    }


@router.post("/goals", status_code=201)
def create_goal(
    payload: GoalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    goal = Goal(user_id=current_user.id, title=payload.title.strip(), notes=payload.notes)
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return {"id": goal.id, "title": goal.title, "notes": goal.notes, "status": goal.status}


@router.put("/goals/{goal_id}")
def update_goal(
    goal_id: int,
    payload: GoalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == current_user.id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(goal, key, value)
    db.commit()
    db.refresh(goal)
    return {"id": goal.id, "title": goal.title, "notes": goal.notes, "status": goal.status}


@router.delete("/goals/{goal_id}", status_code=204)
def delete_goal(
    goal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == current_user.id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    db.delete(goal)
    db.commit()
