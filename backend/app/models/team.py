from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.common import BaseSchema


class RequiredSkill(BaseModel):
    name: str
    min_proficiency: str = "intermediate"  # beginner, intermediate, advanced
    priority: int = 1  # 1 = critical, 2 = important, 3 = nice to have


class TeamBase(BaseModel):
    name: str
    description: Optional[str] = None
    required_skills: List[RequiredSkill] = []
    max_capacity: int = Field(ge=1, le=20)


class TeamCreate(TeamBase):
    team_lead_id: Optional[str] = None


class TeamUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    required_skills: Optional[List[RequiredSkill]] = None
    max_capacity: Optional[int] = None
    status: Optional[str] = None
    team_lead_id: Optional[str] = None


class TeamInDB(TeamBase, BaseSchema):
    team_lead_id: Optional[str] = None
    member_ids: List[str] = []
    status: str = "active"


class TeamResponse(TeamBase, BaseSchema):
    team_lead_id: Optional[str] = None
    member_ids: List[str] = []
    status: str = "active"
    current_capacity: int = 0


class TeamMember(BaseModel):
    user_id: str
    role: str = "member"  # lead, member
    joined_at: datetime = None


class TeamWithMembers(TeamResponse):
    members: List[dict] = []
