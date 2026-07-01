"""D6 Model Guardian — Authentication & Authorization.

JWT RS256 validation with Keycloak integration.
RBAC scope-based access control.
"""
from __future__ import annotations
from typing import Optional, List
import structlog
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from pydantic import BaseModel, Field
from d6_guard.core.config import get_settings

logger = structlog.get_logger()
security = HTTPBearer(auto_error=False)

class TokenPayload(BaseModel):
    sub: str = Field(...)
    email: Optional[str] = Field(default=None)
    roles: List[str] = Field(default_factory=list)
    scope: str = Field(default="")
    exp: Optional[int] = Field(default=None)
    iss: Optional[str] = Field(default=None)
    aud: Optional[str] = Field(default=None)

class User(BaseModel):
    user_id: str = Field(...)
    email: Optional[str] = Field(default=None)
    roles: List[str] = Field(default_factory=list)
    scopes: List[str] = Field(default_factory=list)
    is_authenticated: bool = Field(default=True)

async def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> User:
    settings = get_settings()
    if not settings.require_auth:
        return User(user_id="anonymous", email="dev@gai-observe.local", roles=["admin"], scopes=["read", "write", "admin", "monitor", "audit"], is_authenticated=True)
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required", headers={"WWW-Authenticate": "Bearer"})
    token = credentials.credentials
    try:
        payload = jwt.decode(token, key=settings.jwt_public_key, algorithms=[settings.jwt_algorithm], audience=settings.jwt_audience, issuer=settings.jwt_issuer)
        token_payload = TokenPayload(**payload)
    except JWTError as exc:
        logger.warning("auth.jwt_error", error=str(exc))
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid token: {exc}", headers={"WWW-Authenticate": "Bearer"})
    scopes = token_payload.scope.split() if token_payload.scope else []
    return User(user_id=token_payload.sub, email=token_payload.email, roles=token_payload.roles, scopes=scopes, is_authenticated=True)

def require_scope(required_scope: str):
    async def _check_scope(user: User = Depends(get_current_user)) -> User:
        if "admin" in user.scopes or required_scope in user.scopes:
            return user
        logger.warning("auth.scope_denied", user_id=user.user_id, required=required_scope, granted=user.scopes)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Insufficient scope. Required: {required_scope}")
    return _check_scope
