from fastapi import APIRouter, Depends
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Career, College, Course, Resource, User

router = APIRouter(prefix="/api/research", tags=["research"])


@router.get("/search")
def research_search(
    q: str = "",
    kind: str = "all",
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    term = q.strip()
    like = f"%{term}%" if term else "%"
    results: dict[str, list] = {"courses": [], "colleges": [], "careers": [], "resources": []}

    if kind in ("all", "courses"):
        query = db.query(Course)
        if term:
            query = query.filter(
                or_(Course.name.ilike(like), Course.description.ilike(like), Course.category.ilike(like))
            )
        results["courses"] = [
            {"id": r.id, "name": r.name, "category": r.category, "education_level": r.education_level, "summary": r.description}
            for r in query.limit(20).all()
        ]
    if kind in ("all", "colleges"):
        query = db.query(College)
        if term:
            query = query.filter(
                or_(College.name.ilike(like), College.city.ilike(like), College.college_type.ilike(like))
            )
        results["colleges"] = [
            {
                "id": r.id,
                "name": r.name,
                "city": r.city,
                "state": r.state,
                "college_type": r.college_type,
                "official_url": r.official_url,
            }
            for r in query.limit(20).all()
        ]
    if kind in ("all", "careers"):
        query = db.query(Career)
        if term:
            query = query.filter(or_(Career.name.ilike(like), Career.description.ilike(like)))
        results["careers"] = [
            {"id": r.id, "name": r.name, "education_level": r.education_level, "summary": r.description}
            for r in query.limit(20).all()
        ]
    if kind in ("all", "resources"):
        query = db.query(Resource)
        if term:
            query = query.filter(or_(Resource.title.ilike(like), Resource.category.ilike(like)))
        results["resources"] = [
            {"id": r.id, "title": r.title, "category": r.category, "url": r.url, "provider": r.provider}
            for r in query.limit(20).all()
        ]
    return {
        "query": term,
        "disclaimer": "Search results are guidance content, not rankings.",
        "results": results,
    }
