from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime
from app.models.common import Role, BaseSchema


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: Role


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None


class UserInDB(UserBase, BaseSchema):
    password_hash: str
    avatar_url: Optional[str] = None
    is_active: bool = True
    last_login: Optional[datetime] = None


class UserResponse(UserBase, BaseSchema):
    avatar_url: Optional[str] = None
    is_active: bool = True
    last_login: Optional[datetime] = None


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str  # user_id
    role: Role
    exp: Optional[datetime] = None
