from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.common import InternStatus, BaseSchema


class Skill(BaseModel):
    name: str
    proficiency: str = "beginner"  # beginner, intermediate, advanced
    years_experience: Optional[int] = None


class Availability(BaseModel):
    days_per_week: int = Field(ge=1, le=7)
    hours_per_day: int = Field(ge=1, le=24)
    timezone: str = "UTC"


class InternBase(BaseModel):
    user_id: str
    bio: Optional[str] = None
    skills: List[Skill] = []
    availability: Optional[Availability] = None
    status: InternStatus = InternStatus.AVAILABLE
    domain: Optional[str] = None
    experience_level: Optional[str] = None
    interests: List[str] = []
    profile_status: Optional[str] = "draft"


class InternCreate(InternBase):
    pass


class InternUpdate(BaseModel):
    bio: Optional[str] = None
    skills: Optional[List[Skill]] = None
    availability: Optional[Availability] = None
    status: Optional[InternStatus] = None
    domain: Optional[str] = None
    experience_level: Optional[str] = None
    interests: Optional[List[str]] = None
    profile_status: Optional[str] = None


class InternInDB(InternBase, BaseSchema):
    team_id: Optional[str] = None
    performance_rating: Optional[float] = None
    notes: Optional[str] = None


class InternResponse(InternBase, BaseSchema):
    team_id: Optional[str] = None
    performance_rating: Optional[float] = None
    notes: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None
