import uuid
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.config import get_settings
from app.core.security import decode_access_token
from app.modules.auth.models import User
from app.modules.auth.schemas import AuthenticatedUser
from app.core.permissions import SCHOOL_ROLES, allowed, request_resource
from app.modules.root.models import School, SchoolStatus

bearer = HTTPBearer(auto_error=False)
DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    request: Request,
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> AuthenticatedUser:
    token = credentials.credentials if credentials else request.cookies.get(get_settings().session_cookie_name)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")
    try:
        payload = decode_access_token(token)
        if payload.get("mfa_pending"):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "MFA verification required")
        user_id = uuid.UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token") from exc
    from app.core.session_tokens import require_live_session
    await require_live_session(token)
    user = await db.scalar(select(User).where(User.id == user_id, User.is_active.is_(True)))
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Account is unavailable")
    if payload.get("sv", 0) != getattr(user, "session_version", 0):
        raise HTTPException(401, "Session has ended. Sign in again")
    password_required = bool(user.must_set_password and get_settings().force_first_login_password_set)
    if password_required and not (request.url.path.startswith("/api/v1/profile") or request.url.path in {"/api/v1/auth/me", "/api/v1/auth/logout"}):
        raise HTTPException(403, "Set your permanent password to continue")
    mfa_setup_required = not user.mfa_enabled and (bool(payload.get("mfa_setup_required")) or get_settings().app_env != 'development')
    if mfa_setup_required and not (
        request.url.path.startswith("/api/v1/profile") or request.url.path in {"/api/v1/auth/me", "/api/v1/auth/logout"}
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Complete MFA setup to continue")
    role = payload.get("role")
    if role not in {item.code for item in user.roles}:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Role is no longer assigned")
    if user.school_id:
        school = await db.get(School, user.school_id)
        if not school or school.status != SchoolStatus.ACTIVE:
            raise HTTPException(403, 'School access is disabled')
        if role != 'GLOBAL_ADMIN' and (school.bundle_code != 'BASIC' or role not in SCHOOL_ROLES):
            raise HTTPException(403, 'This school role is unavailable')
    if hasattr(db, 'info'):
        db.info['audit_actor'] = AuthenticatedUser(user.id, user.school_id, role, user.email, user.full_name)
    return AuthenticatedUser(user.id, user.school_id, role, user.email, user.full_name, mfa_setup_required, password_required)


CurrentUserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]


def require_role(*allowed: str):
    async def dependency(user: CurrentUserDep) -> AuthenticatedUser:
        if user.role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return user

    return dependency


RootUser = Annotated[AuthenticatedUser, Depends(require_role("ROOT"))]
SchoolAdmin = Annotated[AuthenticatedUser, Depends(require_role("GLOBAL_ADMIN"))]


async def require_school_access(request: Request, user: CurrentUserDep, db: DbSession):
    resource = request_resource(request.url.path, request.method)
    if not user.school_id or not allowed(user.role, resource, request.method not in {'GET', 'HEAD', 'OPTIONS'}):
        raise HTTPException(403, 'Insufficient permissions')
    return user


SchoolAccess = Annotated[AuthenticatedUser, Depends(require_school_access)]
