from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import EDUCATION_LEVELS, LEVEL_LABELS, Career, College, Course, Guide, Pathway, Resource, Skill, User

router = APIRouter(prefix="/api", tags=["catalog"])


def _row(model, extra: dict | None = None) -> dict:
    data = {c.name: getattr(model, c.name) for c in model.__table__.columns}
    if extra:
        data.update(extra)
    return data


@router.get("/meta/levels")
def education_levels() -> dict:
    return {
        "levels": [
            {"id": key, "label": label} for key, label in LEVEL_LABELS.items()
        ]
    }


@router.get("/pathways")
def list_pathways(
    education_level: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    level = education_level or current_user.education_level
    rows = db.query(Pathway).filter(Pathway.education_level == level).all()
    return {"education_level": level, "items": [_row(r) for r in rows]}


@router.get("/courses")
def list_courses(
    q: str | None = None,
    education_level: str | None = None,
    category: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    query = db.query(Course)
    if education_level:
        query = query.filter(Course.education_level == education_level)
    if category:
        query = query.filter(Course.category == category)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Course.name.ilike(like), Course.description.ilike(like)))
    return {"items": [_row(r) for r in query.order_by(Course.name).all()]}


@router.get("/colleges")
def list_colleges(
    q: str | None = None,
    city: str | None = None,
    college_type: str | None = None,
    state: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    query = db.query(College)
    if city:
        query = query.filter(College.city.ilike(f"%{city}%"))
    if state:
        query = query.filter(College.state.ilike(f"%{state}%"))
    if college_type:
        query = query.filter(College.college_type.ilike(f"%{college_type}%"))
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                College.name.ilike(like),
                College.city.ilike(like),
                College.courses_offered.ilike(like),
            )
        )
    items = [_row(r) for r in query.order_by(College.name).all()]
    return {
        "disclaimer": "College facts here are limited to public institutional identity and official process links. Cutoffs and fees are not invented; verify on official portals.",
        "items": items,
    }


@router.get("/colleges/{college_id}")
def get_college(
    college_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    college = db.get(College, college_id)
    if not college:
        raise HTTPException(status_code=404, detail="College not found.")
    return {"disclaimer": "Verify cutoffs and fees on official sources.", "item": _row(college)}


@router.get("/careers")
def list_careers(
    education_level: str | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    query = db.query(Career)
    if education_level:
        query = query.filter(Career.education_level == education_level)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Career.name.ilike(like), Career.description.ilike(like)))
    return {"items": [_row(r) for r in query.order_by(Career.name).all()]}


@router.get("/guides")
def list_guides(
    education_level: str | None = None,
    topic: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    level = education_level or current_user.education_level
    query = db.query(Guide).filter(Guide.education_level == level)
    if topic:
        query = query.filter(Guide.topic == topic)
    return {"education_level": level, "items": [_row(r) for r in query.all()]}


@router.get("/skills")
def list_skills(
    category: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    query = db.query(Skill)
    if category:
        query = query.filter(Skill.category == category)
    rows = []
    for skill in query.order_by(Skill.name).all():
        levels = [part.strip() for part in skill.education_levels.split(",")]
        if current_user.education_level in levels or current_user.education_level == "other":
            rows.append(_row(skill, {"relevant": True}))
        else:
            rows.append(_row(skill, {"relevant": False}))
    relevant = [r for r in rows if r["relevant"]]
    return {"items": relevant or rows}


@router.get("/resources")
def list_resources(
    category: str | None = None,
    q: str | None = Query(default=None),
    education_level: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    level = education_level or current_user.education_level
    if level not in EDUCATION_LEVELS:
        raise HTTPException(status_code=422, detail="Choose a valid educational level.")
    query = db.query(Resource)
    if category:
        query = query.filter(Resource.category == category)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Resource.title.ilike(like),
                Resource.description.ilike(like),
                Resource.provider.ilike(like),
                Resource.skill_name.ilike(like),
            )
        )
    items = []
    for resource in query.order_by(Resource.title).all():
        levels = [part.strip() for part in resource.education_levels.split(",")]
        if level in levels or "other" in levels:
            items.append(_row(resource))
    return {"education_level": level, "items": items}


@router.get("/level/overview")
def level_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    level = current_user.education_level
    return {
        "education_level": level,
        "label": LEVEL_LABELS.get(level, level),
        "pathways": [_row(r) for r in db.query(Pathway).filter(Pathway.education_level == level).all()],
        "guides": [_row(r) for r in db.query(Guide).filter(Guide.education_level == level).all()],
        "courses": [
            _row(r)
            for r in db.query(Course)
            .filter(Course.education_level == level)
            .all()
        ],
    }
