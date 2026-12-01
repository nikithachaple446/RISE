import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import LEVEL_LABELS, Career, College, Course, Goal, IdentifySession, Pathway, Profile, Skill, User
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


def _recommend(tags: list[str], db: Session, current_user: User) -> dict:
    level = current_user.education_level
    scores: dict[str, int] = {}
    for tag in tags:
        scores[tag] = scores.get(tag, 0) + 1

    signals = {"answers": set(tags), "profile": set(), "active goals": set()}
    tag_keywords = {
        "analytical": ("math", "data", "logic", "statistics", "analysis"),
        "technical": ("computer", "coding", "software", "engineering", "technology", "technical"),
        "science": ("biology", "chem", "science", "laboratory", "medical", "health"),
        "business": ("commerce", "business", "finance", "account", "economics", "market"),
        "people": ("teaching", "teacher", "helping", "community", "care", "people"),
        "creative": ("design", "creative", "writing", "art", "visual"),
    }

    def infer_tags(value: str) -> set[str]:
        normalized = value.lower()
        return {
            tag
            for tag, keywords in tag_keywords.items()
            if any(keyword in normalized for keyword in keywords)
        }

    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if profile:
        signals["profile"] = infer_tags(" ".join(filter(None, [profile.interests, profile.stream])))
    active_goals = (
        db.query(Goal)
        .filter(Goal.user_id == current_user.id, Goal.status == "active")
        .all()
    )
    for goal in active_goals:
        signals["active goals"].update(infer_tags(" ".join(filter(None, [goal.title, goal.notes]))))
    for source, source_tags in signals.items():
        if source != "answers":
            for tag in source_tags:
                scores[tag] = scores.get(tag, 0) + 1

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    top = [name for name, _ in ranked[:3]]

    def matches(tag_field: str) -> int:
        parts = {part.strip() for part in (tag_field or "").split(",") if part.strip()}
        return sum(1 for tag in top if tag in parts)

    def text_matches(value: str) -> list[str]:
        normalized = value.lower()
        return [
            tag
            for tag in top
            if any(keyword in normalized for keyword in tag_keywords.get(tag, ()))
        ]

    def matching_sources(overlap: list[str]) -> list[str]:
        return [
            source
            for source, source_tags in signals.items()
            if any(tag in source_tags for tag in overlap)
        ]

    def why(tag_field: str, catalogue_level: str | None = None) -> str:
        parts = {part.strip() for part in (tag_field or "").split(",") if part.strip()}
        overlap = [tag for tag in top if tag in parts]
        source_names = matching_sources(overlap)
        if overlap and source_names:
            reason = "Matches your " + " and ".join(source_names) + ": " + ", ".join(overlap) + "."
        elif overlap:
            reason = "Matches these selected interest themes: " + ", ".join(overlap) + "."
        else:
            reason = "General exploration option; it did not directly match the themes in your answers, profile, or active goals."
        if catalogue_level:
            label = LEVEL_LABELS.get(catalogue_level, catalogue_level)
            if catalogue_level == recommendation_level:
                if level == "ssc":
                    reason += " It is listed for the Intermediate stage you may be considering."
                else:
                    reason += " It is listed for your current education level (" + label + ")."
            else:
                reason += " It is listed for the " + label + " stage; confirm the current entry requirements."
        return reason

    courses = db.query(Course).all()
    careers = db.query(Career).all()
    skills = db.query(Skill).all()

    recommendation_level = "intermediate" if level == "ssc" else level
    relevant_courses = [c for c in courses if c.education_level == recommendation_level]
    relevant_careers = [c for c in careers if c.education_level == recommendation_level]
    course_pool = relevant_courses or courses
    career_pool = relevant_careers or careers
    course_hits = sorted(course_pool, key=lambda c: matches(c.tags), reverse=True)[:4]
    career_hits = sorted(career_pool, key=lambda c: matches(c.tags), reverse=True)[:4]
    pathway_hits = db.query(Pathway).filter(Pathway.education_level == level).all()
    pathway_hits = sorted(
        pathway_hits,
        key=lambda item: len(text_matches(" ".join([item.title, item.summary, item.details]))),
        reverse=True,
    )[:3]
    skill_hits = []
    for skill in skills:
        levels = {part.strip() for part in skill.education_levels.split(",")}
        if level in levels or level == "other":
            skill_hits.append(skill)
    skill_hits = skill_hits[:5]

    college_hits = []
    if level in ("ssc", "intermediate"):
        category_terms = {
            "engineering": ("engineering", "b.tech", "b.e."),
            "science": ("b.sc", "science"),
            "commerce": ("b.com", "commerce"),
            "management": ("bba", "management"),
            "arts": ("b.a.", "arts"),
            "health": ("pharmacy", "health"),
        }
        target_categories = {course.category for course in course_hits}
        for college in db.query(College).order_by(College.name).all():
            offered = college.courses_offered.lower()
            matched_categories = [
                category
                for category in target_categories
                if any(term in offered for term in category_terms.get(category, ()))
            ]
            if matched_categories:
                college_hits.append(
                    {
                        "id": college.id,
                        "name": college.name,
                        "city": college.city,
                        "official_url": college.official_url,
                        "why_recommended": "Its published programme summary mentions "
                        + ", ".join(matched_categories)
                        + " options among your course matches. This is not a ranking; verify current eligibility and admission routes on the official site.",
                    }
                )
            if len(college_hits) == 3:
                break

    pathway_recommendations = []
    for item in pathway_hits:
        text_overlap = text_matches(" ".join([item.title, item.summary, item.details]))
        source_names = matching_sources(text_overlap)
        if text_overlap and source_names:
            reason = "Matches your " + " and ".join(source_names) + ": " + ", ".join(text_overlap) + "."
        elif text_overlap:
            reason = "Connects to these themes from your answers: " + ", ".join(text_overlap) + "."
        else:
            reason = "This is a level-relevant exploration option; verify subject requirements with the current official programme notice."
        pathway_recommendations.append(
            {
                "id": item.id,
                "title": item.title,
                "summary": item.summary,
                "why_recommended": reason,
            }
        )

    return {
        "interest_scores": scores,
        "top_interests": top,
        "education_level": level,
        "pathways": pathway_recommendations,
        "colleges": college_hits,
        "courses": [
            {
                "id": c.id,
                "name": c.name,
                "education_level": c.education_level,
                "description": c.description,
                "why_recommended": why(c.tags, c.education_level),
            }
            for c in course_hits
        ],
        "careers": [
            {
                "id": c.id,
                "name": c.name,
                "education_level": c.education_level,
                "description": c.description,
                "why_recommended": why(c.tags, c.education_level),
            }
            for c in career_hits
        ],
        "skills": [
            {
                "id": s.id,
                "name": s.name,
                "description": s.description,
                "roadmap": s.roadmap,
                "why_recommended": why(s.category),
            }
            for s in skill_hits
        ],
        "next_steps": [
            "Compare these options with your subjects and the current official eligibility notice.",
            "Choose one suggested skill roadmap and set a small practice goal in Evolve.",
        ],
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
    expected_questions = {question["id"] for question in QUESTIONS}
    if {item.question_id for item in payload.answers} != expected_questions:
        raise HTTPException(status_code=422, detail="Answer every questionnaire question exactly once.")
    if len({item.question_id for item in payload.answers}) != len(payload.answers):
        raise HTTPException(status_code=422, detail="Each questionnaire question must be answered once.")
    valid_options = {
        question["id"]: {option["id"] for option in question["options"]}
        for question in QUESTIONS
    }
    if any(item.option_id not in valid_options[item.question_id] for item in payload.answers):
        raise HTTPException(status_code=422, detail="One or more questionnaire answers are invalid.")

    tags = [item.option_id for item in payload.answers]
    recs = _recommend(tags, db, current_user)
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
