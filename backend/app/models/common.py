from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from enum import Enum


class Role(str, Enum):
    INTERN = "intern"
    TEAM_LEAD = "team_lead"
    ADMIN = "admin"


class InternStatus(str, Enum):
    AVAILABLE = "available"
    ASSIGNED = "assigned"
    ONBOARDING = "onboarding"
    INACTIVE = "inactive"


class NotificationType(str, Enum):
    MATCHING = "matching"
    TEAM_UPDATE = "team_update"
    SYSTEM = "system"
    ONBOARDING = "onboarding"


class AuditAction(str, Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    MATCH = "match"


class BaseSchema(BaseModel):
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
