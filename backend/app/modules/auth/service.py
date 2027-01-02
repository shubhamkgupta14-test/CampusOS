from app.core.permissions import SCHOOL_ROLES
from fastapi import HTTPException, Request, status
import pyotp
import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, decode_access_token, verify_password
from app.core.config import get_settings
from app.core.rate_limit import attempt_key, clear_failures, ensure_allowed, record_failure
from app.modules.auth.models import User
from app.modules.auth.schemas import MfaLoginRequest, TokenResponse
from app.modules.root.models import School, SchoolStatus


def issue_token(user: User, role: str) -> TokenResponse:
    settings = get_settings()
    if settings.app_env != "development" and not user.mfa_enabled:
        setup_token = create_access_token(
            user_id=str(user.id), session_version=getattr(user,"session_version",0) or 0, role=role, school_id=str(user.school_id) if user.school_id else None, mfa_setup_required=True
        )
        return TokenResponse(access_token=setup_token, must_set_password=user.must_set_password and get_settings().force_first_login_password_set, mfa_setup_required=True)
    if user.mfa_enabled and settings.mfa_enabled:
        challenge = create_access_token(
            user_id=str(user.id), session_version=getattr(user,"session_version",0) or 0, role=role, school_id=str(user.school_id) if user.school_id else None, mfa_pending=True
        )
        return TokenResponse(access_token=challenge, must_set_password=user.must_set_password and get_settings().force_first_login_password_set, mfa_required=True, mfa_challenge_token=challenge)
    return TokenResponse(
        access_token=create_access_token(
            user_id=str(user.id), session_version=getattr(user,"session_version",0) or 0, role=role, school_id=str(user.school_id) if user.school_id else None
        ),
        must_set_password=user.must_set_password and get_settings().force_first_login_password_set,
    )


def request_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


async def authenticate_root(db: AsyncSession, email: str, password: str, request: Request) -> TokenResponse:
    key = attempt_key("password", f"root:{email}", request_ip(request))
    await ensure_allowed(key)
    user = await db.scalar(select(User).where(User.school_id.is_(None), User.email == email.lower()))
    if not user or not user.is_active or not verify_password(password, user.password_hash):
        await record_failure(key)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    if "ROOT" not in {role.code for role in user.roles}:
        await record_failure(key)
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Root access required")
    await clear_failures(key)
    return issue_token(user, "ROOT")


async def authenticate_school(
    db: AsyncSession, school_code: str, email: str, password: str, request: Request
) -> TokenResponse:
    key = attempt_key("password", f"school:{school_code}:{email}", request_ip(request))
    await ensure_allowed(key)
    school = await db.scalar(select(School).where(School.school_code == school_code.upper()))
    if not school:
        await record_failure(key)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    if school.status == SchoolStatus.DISABLED:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "School access is disabled")
    user = await db.scalar(
        select(User).where(User.school_id == school.id, User.email == email.lower(), User.is_active.is_(True))
    )
    if not user or not verify_password(password, user.password_hash):
        await record_failure(key)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    roles = {role.code for role in user.roles}
    role = next((code for code in SCHOOL_ROLES if code in roles), None)
    if not role or (role != "GLOBAL_ADMIN" and school.bundle_code != "BASIC"):
        await record_failure(key)
        raise HTTPException(status.HTTP_403_FORBIDDEN, "School access required")
    await clear_failures(key)
    return issue_token(user, role)


async def verify_mfa_login(db: AsyncSession, payload: MfaLoginRequest, request: Request) -> TokenResponse:
    try:
        claims = decode_access_token(payload.challenge_token)
        if not claims.get("mfa_pending"):
            raise ValueError("not a challenge")
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired MFA challenge") from exc
    user = await db.get(User, claims["sub"])
    if not user or not user.is_active or not user.mfa_enabled:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "MFA verification is unavailable")
    from app.core.session_tokens import require_live_session
    await require_live_session(payload.challenge_token)
    if claims.get("sv", 0) != user.session_version:
        raise HTTPException(401, "Session has ended. Sign in again")
    if claims.get("role") not in {role.code for role in user.roles}:
        raise HTTPException(401, "Role is no longer assigned")
    if user.school_id:
        school = await db.get(School, user.school_id)
        if not school or school.status != SchoolStatus.ACTIVE:
            raise HTTPException(403, "School access is disabled")
    key = attempt_key("mfa", str(user.id), request_ip(request))
    await ensure_allowed(key)
    valid = bool(user.mfa_secret and payload.otp and pyotp.TOTP(user.mfa_secret).verify(payload.otp, valid_window=1))
    if not valid and payload.recovery_code and user.mfa_recovery_codes:
        for index, encoded in enumerate(user.mfa_recovery_codes):
            if verify_password(payload.recovery_code.upper(), encoded):
                user.mfa_recovery_codes = user.mfa_recovery_codes[:index] + user.mfa_recovery_codes[index + 1:]
                valid = True
                break
    if not valid:
        await record_failure(key)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid authenticator or recovery code")
    await clear_failures(key)
    await db.commit()
    return TokenResponse(
        access_token=create_access_token(user_id=str(user.id), session_version=getattr(user,"session_version",0) or 0, role=claims["role"], school_id=claims.get("school_id")),
        must_set_password=user.must_set_password and get_settings().force_first_login_password_set,
    )
