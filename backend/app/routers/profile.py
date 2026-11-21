from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Profile, User
from ..routers.auth import to_public
from ..schemas import ProfileResponse, ProfileUpdate

router = APIRouter(prefix="/api/profile", tags=["profile"])


def _get_or_create_profile(db: Session, user_id: int) -> Profile:
    profile = db.query(Profile).filter(Profile.user_id == user_id).first()
    if not profile:
        profile = Profile(user_id=user_id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.get("", response_model=ProfileResponse)
def read_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProfileResponse:
    profile = _get_or_create_profile(db, current_user.id)
    return ProfileResponse(user=to_public(current_user), **{
        "phone": profile.phone,
        "city": profile.city,
        "state": profile.state,
        "school_name": profile.school_name,
        "board": profile.board,
        "year_of_passing": profile.year_of_passing,
        "stream": profile.stream,
        "bio": profile.bio,
        "interests": profile.interests,
    })


@router.put("", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProfileResponse:
    profile = _get_or_create_profile(db, current_user.id)
    data = payload.model_dump(exclude_unset=True)
    full_name = data.pop("full_name", None)
    education_level = data.pop("education_level", None)
    if full_name:
        current_user.full_name = full_name.strip()
    if education_level:
        current_user.education_level = education_level
    for key, value in data.items():
        if hasattr(profile, key):
            setattr(profile, key, value)
    db.commit()
    db.refresh(current_user)
    db.refresh(profile)
    return ProfileResponse(
        user=to_public(current_user),
        phone=profile.phone,
        city=profile.city,
        state=profile.state,
        school_name=profile.school_name,
        board=profile.board,
        year_of_passing=profile.year_of_passing,
        stream=profile.stream,
        bio=profile.bio,
        interests=profile.interests,
    )
