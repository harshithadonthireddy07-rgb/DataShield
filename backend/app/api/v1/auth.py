"""Authentication endpoints and server-side RBAC FastAPI dependencies."""

from collections.abc import Callable

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.app.core.security import (
    create_access_token,
    decode_access_token,
    login_rate_limiter,
    verify_password,
)
from backend.app.db.metadata_engine import get_metadata_db
from backend.app.db.metadata_models import User
from backend.app.db.repositories.auth_repo import get_user_by_username
from backend.app.schemas.auth import LoginRequest, TokenResponse, UserIdentityRead

router = APIRouter(prefix="/api/v1", tags=["auth"])
_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_metadata_db),
) -> User:
    """Authenticate Bearer JWT and resolve active user + roles from server-side DB."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    try:
        payload = decode_access_token(credentials.credentials)
        username = payload.get("sub")
        if not username:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token.",
            )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc

    user = get_user_by_username(db, username)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or does not exist.",
        )
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Dependency enforcing that the authenticated user holds at least one allowed role."""
    allowed = frozenset(allowed_roles)

    def _dependency(current_user: User = Depends(get_current_user)) -> User:
        user_roles = {r.role_name for r in current_user.roles}
        if not user_roles.intersection(allowed):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this operation.",
            )
        return current_user

    return _dependency


@router.post("/auth/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_metadata_db),
) -> TokenResponse:
    """Authenticate user credentials with rate limiting and issue a short-lived JWT."""
    client_host = request.client.host if request.client else "unknown"
    rate_key = f"{client_host}:{payload.username}"

    if not login_rate_limiter.is_allowed(rate_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts. Please try again later.",
        )

    user = get_user_by_username(db, payload.username)
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        login_rate_limiter.record_failure(rate_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    login_rate_limiter.reset(rate_key)
    token = create_access_token(subject=user.username)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserIdentityRead)
def read_me(current_user: User = Depends(get_current_user)) -> UserIdentityRead:
    """Return authenticated user identity and server-resolved roles."""
    return UserIdentityRead(
        id=current_user.id,
        username=current_user.username,
        is_active=current_user.is_active,
        roles=sorted(r.role_name for r in current_user.roles),
    )
