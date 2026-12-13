"""Pydantic schemas for authentication and server-side user identity."""

from pydantic import BaseModel


class LoginRequest(BaseModel):
    """Username and password credentials for login."""

    username: str
    password: str


class TokenResponse(BaseModel):
    """Bearer access token response."""

    access_token: str
    token_type: str = "bearer"


class UserIdentityRead(BaseModel):
    """Authenticated user identity and server-resolved roles."""

    id: int
    username: str
    is_active: bool
    roles: list[str]
