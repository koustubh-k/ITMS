from datetime import datetime, timedelta
from typing import Iterable, Optional, Union
import uuid

import bcrypt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from app.config import settings
from app.database import get_db
from app.models import Role, TokenPayload, UserInDB

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_PREFIX}/auth/login", auto_error=False)
MAX_BCRYPT_PASSWORD_BYTES = 72


def _normalize_user_doc(user_doc: dict) -> dict:
    doc = dict(user_doc)
    if "_id" in doc and "id" not in doc:
        doc["id"] = str(doc["_id"])
    return doc


def _password_bytes(password: str) -> bytes:
    encoded = password.encode("utf-8")
    if len(encoded) > MAX_BCRYPT_PASSWORD_BYTES:
        raise ValueError("Password cannot be longer than 72 bytes.")
    return encoded


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        password_bytes = _password_bytes(plain_password)
        return bcrypt.checkpw(password_bytes, hashed_password.encode("utf-8"))
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    password_bytes = _password_bytes(password)
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str, is_refresh: bool = False) -> TokenPayload:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        token_type = payload.get("type")
        expected_type = "refresh" if is_refresh else "access"
        if token_type != expected_type:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token type: expected {expected_type}",
            )

        user_id: Optional[str] = payload.get("sub")
        role_value: Optional[str] = payload.get("role")
        if not user_id or not role_value:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload",
            )
        return TokenPayload(sub=user_id, role=Role(role_value), exp=payload.get("exp"))
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        ) from exc


async def authenticate_user(email: str, password: str) -> Optional[UserInDB]:
    db = get_db()
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        )
    user_doc = await db.users.find_one({"email": email})
    if not user_doc:
        return None
    user = UserInDB(**_normalize_user_doc(user_doc))
    if not verify_password(password, user.password_hash):
        return None
    return user


async def get_current_user(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme),
) -> UserInDB:
    auth_token = token or request.cookies.get("access_token")
    if not auth_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    token_data = decode_token(auth_token)
    db = get_db()
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        )
    user_doc = await db.users.find_one({"_id": token_data.sub})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return UserInDB(**_normalize_user_doc(user_doc))


async def create_user(email: str, password: str, full_name: str, role: Role) -> UserInDB:
    db = get_db()
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        )
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    try:
        password_hash = get_password_hash(password)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    now = datetime.utcnow()
    user_id = str(uuid.uuid4())
    user_doc = {
        "_id": user_id,
        "email": email,
        "full_name": full_name,
        "role": role.value if isinstance(role, Role) else str(role),
        "password_hash": password_hash,
        "avatar_url": None,
        "is_active": True,
        "last_login": None,
        "created_at": now,
        "updated_at": now,
    }
    await db.users.insert_one(user_doc)
    return UserInDB(**_normalize_user_doc(user_doc))


def require_role(*roles: Union[Role, str, Iterable[Union[Role, str]]]):
    allowed_values = set()
    if len(roles) == 1 and isinstance(roles[0], (list, tuple, set)):
        roles = tuple(roles[0])  # type: ignore[assignment]

    for role in roles:
        if isinstance(role, Role):
            allowed_values.add(role.value)
        else:
            allowed_values.add(str(role))

    async def role_dependency(current_user: UserInDB = Depends(get_current_user)) -> UserInDB:
        user_role = current_user.role.value if isinstance(current_user.role, Role) else str(current_user.role)
        if user_role not in allowed_values:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
        return current_user

    return role_dependency
