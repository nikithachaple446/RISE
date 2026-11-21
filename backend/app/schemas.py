from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

EducationLevel = Literal["ssc", "intermediate", "degree", "btech", "other"]
ProgressStatus = Literal["not_started", "in_progress", "completed"]
GoalStatus = Literal["active", "completed"]


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)
    education_level: EducationLevel


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserPublic(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    education_level: EducationLevel
    education_level_label: str
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    education_level: EducationLevel | None = None
    phone: str | None = Field(default=None, max_length=32)
    city: str | None = Field(default=None, max_length=80)
    state: str | None = Field(default=None, max_length=80)
    school_name: str | None = Field(default=None, max_length=160)
    board: str | None = Field(default=None, max_length=80)
    year_of_passing: str | None = Field(default=None, max_length=8)
    stream: str | None = Field(default=None, max_length=80)
    bio: str | None = Field(default=None, max_length=1000)
    interests: str | None = Field(default=None, max_length=500)


class ProfileResponse(BaseModel):
    user: UserPublic
    phone: str | None = None
    city: str | None = None
    state: str | None = None
    school_name: str | None = None
    board: str | None = None
    year_of_passing: str | None = None
    stream: str | None = None
    bio: str | None = None
    interests: str | None = None


class IdentifyAnswer(BaseModel):
    question_id: str
    option_id: str


class IdentifySubmit(BaseModel):
    answers: list[IdentifyAnswer]


class ProgressUpdate(BaseModel):
    status: ProgressStatus


class GoalCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    notes: str | None = Field(default=None, max_length=1000)


class GoalUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    notes: str | None = None
    status: GoalStatus | None = None
