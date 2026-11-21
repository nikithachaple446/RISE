import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Career, Course, IdentifySession, Skill, User
from ..schemas import IdentifySubmit

router = APIRouter(prefix="/api/identify", tags=["identify"])

QUESTIONS = [
    {
        "id": "enjoy",
        "prompt": "Which kind of work sounds most engaging right now?",
        "options": [
            {"id": "analytical", "label": "Solving problems, puzzles or numbers"},
            {"id": "technical", "label": "Building or fixing things, including software"},
            {"id": "science", "label": "Understanding living systems or the natural world"},
            {"id": "business", "label": "Organising, trading or managing resources"},
            {"id": "people", "label": "Helping, teaching or caring for people"},
            {"id": "creative", "label": "Writing, design or expressing ideas"},
        ],
    },
    {
        "id": "subjects",
        "prompt": "Which school / college subjects do you tolerate well enough to study further?",
        "options": [
            {"id": "analytical", "label": "Mathematics"},
            {"id": "technical", "label": "Computers or workshop / engineering drawing"},
            {"id": "science", "label": "Biology or chemistry labs"},
            {"id": "business", "label": "Commerce, accounts or economics"},
            {"id": "people", "label": "Languages or social studies"},
            {"id": "creative", "label": "Arts or design-related work"},
        ],
    },
    {
        "id": "setting",
        "prompt": "Where would you rather spend most of a workday?",
        "options": [
            {"id": "technical", "label": "At a computer or in a lab / workshop"},
            {"id": "people", "label": "With students, patients or customers"},
            {"id": "business", "label": "In an office, shop or organisation"},
            {"id": "science", "label": "In a clinic, field or research setting"},
            {"id": "creative", "label": "On open-ended projects with visible output"},
            {"id": "analytical", "label": "With data, documents or careful analysis"},
        ],
    },
    {
        "id": "horizon",
        "prompt": "What matters more in the next 2–3 years?",
        "options": [
            {"id": "technical", "label": "A professional technical degree"},
            {"id": "science", "label": "A health or science professional path"},
            {"id": "business", "label": "Employable commerce / management skills"},
            {"id": "people", "label": "A degree that keeps teaching or public service open"},
            {"id": "analytical", "label": "Keeping quantitative options open"},
            {"id": "creative", "label": "Building a portfolio of work"},
        ],
    },
]


def _recommend(tags: list[str], db: Session, level: str) -> dict:
    scores: dict[str, int] = {}
    for tag in tags:
        scores[tag] = scores.get(tag, 0) + 1
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    top = [name for name, _ in ranked[:3]]

    def matches(tag_field: str) -> int:
        parts = {part.strip() for part in (tag_field or "").split(",") if part.strip()}
        return sum(1 for tag in top if tag in parts)

    courses = db.query(Course).all()
    careers = db.query(Career).all()
    skills = db.query(Skill).all()

    course_hits = sorted(courses, key=lambda c: (matches(c.tags), c.education_level == level), reverse=True)[:4]
    career_hits = sorted(careers, key=lambda c: matches(c.tags), reverse=True)[:4]
    skill_hits = []
    for skill in skills:
        levels = {part.strip() for part in skill.education_levels.split(",")}
        if level in levels or level == "other":
            skill_hits.append(skill)
    skill_hits = skill_hits[:5]

    return {
        "interest_scores": scores,
        "top_interests": top,
        "courses": [{"id": c.id, "name": c.name, "description": c.description} for c in course_hits],
        "careers": [{"id": c.id, "name": c.name, "description": c.description} for c in career_hits],
        "skills": [{"id": s.id, "name": s.name, "description": s.description} for s in skill_hits],
        "disclaimer": "These suggestions come from a short interest questionnaire. They are not a scientifically validated career assessment, aptitude test or counselling diagnosis.",
    }


@router.get("/questions")
def questions(_: User = Depends(get_current_user)) -> dict:
    return {
        "disclaimer": "This is a simple interest questionnaire for exploration, not a psychometric test.",
        "questions": QUESTIONS,
    }


@router.post("/submit")
def submit(
    payload: IdentifySubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    tags = [item.option_id for item in payload.answers]
    recs = _recommend(tags, db, current_user.education_level)
    session = IdentifySession(
        user_id=current_user.id,
        answers=json.dumps([item.model_dump() for item in payload.answers]),
        recommendations=json.dumps(recs),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {"id": session.id, "created_at": session.created_at, **recs}


@router.get("/latest")
def latest(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    row = (
        db.query(IdentifySession)
        .filter(IdentifySession.user_id == current_user.id)
        .order_by(IdentifySession.created_at.desc())
        .first()
    )
    if not row:
        return {"session": None}
    return {
        "session": {
            "id": row.id,
            "created_at": row.created_at,
            "answers": json.loads(row.answers),
            **json.loads(row.recommendations),
        }
    }
