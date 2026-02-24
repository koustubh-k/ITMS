from fastapi import APIRouter, Depends, HTTPException, status, Response, Request, Query
from fastapi.security import OAuth2PasswordRequestForm
from typing import Optional
from datetime import datetime
import uuid
from pymongo import ReturnDocument

from app.models import UserCreate, UserResponse, UserUpdate, Token, Role
from app.services import auth_service
from app.services.auth_service import get_current_user, require_role
from app.database import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


def _get_db_or_503():
    db = get_db()
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        )
    return db


@router.post("/register", response_model=UserResponse)
async def register(user_data: UserCreate):
    """Register a new user."""
    # Check if user already exists
    db = _get_db_or_503()
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create user
    user = await auth_service.create_user(
        email=user_data.email,
        password=user_data.password,
        full_name=user_data.full_name,
        role=user_data.role
    )
    
    # If intern, create intern profile
    if user_data.role == Role.INTERN:
        await db.interns.insert_one({
            "_id": str(uuid.uuid4()),
            "user_id": str(user.id),
            "bio": None,
            "skills": [],
            "availability": None,
            "status": "available",
            "profile_status": "draft",
            "domain": "",
            "experience_level": "fresher",
            "interests": [],
            "team_id": None,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        })
    
    return UserResponse(**user.model_dump())


@router.post("/login", response_model=Token)
async def login(
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends()
):
    """Login with email and password. Returns tokens in httpOnly cookies."""
    user = await auth_service.authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create tokens
    access_token = auth_service.create_access_token(
        data={"sub": str(user.id), "role": user.role.value}
    )
    refresh_token = auth_service.create_refresh_token(
        data={"sub": str(user.id), "role": user.role.value}
    )
    
    # Update last login
    db = _get_db_or_503()
    await db.users.update_one(
        {"_id": user.id},
        {"$set": {"last_login": datetime.utcnow()}}
    )
    
    # Set cookies
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        samesite="lax",
        secure=False,  # Set to True in production with HTTPS
        max_age=30 * 60  # 30 minutes
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=7 * 24 * 60 * 60  # 7 days
    )
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token
    )


@router.post("/logout")
async def logout(response: Response):
    """Logout and clear cookies."""
    response.delete_cookie(key="access_token")
    response.delete_cookie(key="refresh_token")
    return {"message": "Logged out successfully"}


@router.post("/refresh", response_model=Token)
async def refresh_token(response: Response, request: Request):
    """Refresh access token using refresh token."""
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No refresh token provided"
        )
    
    try:
        token_data = auth_service.decode_token(refresh_token, is_refresh=True)
    except:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    # Create new tokens
    _get_db_or_503()
    access_token = auth_service.create_access_token(
        data={"sub": token_data.sub, "role": token_data.role.value}
    )
    new_refresh_token = auth_service.create_refresh_token(
        data={"sub": token_data.sub, "role": token_data.role.value}
    )
    
    # Update cookies
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=30 * 60
    )
    response.set_cookie(
        key="refresh_token",
        value=new_refresh_token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=7 * 24 * 60 * 60
    )
    
    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token
    )


@router.get("/me", response_model=UserResponse)
async def get_me(current_user = Depends(get_current_user)):
    """Get current user info."""
    return UserResponse(**current_user.model_dump())


@router.put("/me", response_model=UserResponse)
async def update_me(
    updates: UserUpdate,
    current_user=Depends(get_current_user),
):
    """Update current user's profile fields."""
    db = _get_db_or_503()
    update_data = updates.model_dump(exclude_unset=True)
    if not update_data:
        return UserResponse(**current_user.model_dump())

    update_data["updated_at"] = datetime.utcnow()
    updated_user = await db.users.find_one_and_update(
        {"_id": str(current_user.id)},
        {"$set": update_data},
        return_document=ReturnDocument.AFTER,
    )
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    normalized = auth_service._normalize_user_doc(updated_user)
    return UserResponse(**normalized)


@router.get("/users")
async def list_users(
    role: Optional[Role] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    current_user=Depends(require_role("admin")),
):
    """Admin-only user listing for management screens."""
    db = _get_db_or_503()
    query = {}
    if role:
        query["role"] = role.value

    users = await db.users.find(
        query,
        {
            "_id": 1,
            "email": 1,
            "full_name": 1,
            "role": 1,
            "avatar_url": 1,
            "is_active": 1,
            "last_login": 1,
            "created_at": 1,
            "updated_at": 1,
        },
    ).sort("created_at", -1).limit(limit).to_list(limit)

    return [UserResponse(**auth_service._normalize_user_doc(user)) for user in users]
