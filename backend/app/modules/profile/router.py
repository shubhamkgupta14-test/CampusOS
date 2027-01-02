import base64
import io
import secrets

import pyotp
import qrcode
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import CurrentUserDep, DbSession, require_role
from app.core.security import hash_password, verify_password
from app.modules.auth.models import User
from app.modules.profile.schemas import (
    MfaEnableRequest,
    MfaEnableResponse,
    MfaPasswordRequest,
    MfaSetupResponse,
    MfaStatus,
    PasswordUpdate,
    InitialPassword,
    ProfileRead,
    ProfileUpdate,
    RecoveryCodesResponse,
)

router = APIRouter(prefix="/profile", tags=["Profile"])


def recovery_code() -> str:
    return "-".join(secrets.token_hex(2).upper() for _ in range(3))


def qr_data_uri(uri: str) -> str:
    image = qrcode.make(uri)
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    encoded = base64.b64encode(stream.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


async def get_user(db: AsyncSession, current: CurrentUserDep) -> User:
    user = await db.get(User, current.id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Profile not found")
    return user


def profile_response(user: User, role: str) -> ProfileRead:
    return ProfileRead(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role,
        profile_image_url=user.profile_image_url,
        mfa_enabled=user.mfa_enabled,
        mfa_skipped=user.mfa_skipped,
    )


@router.get("", response_model=ProfileRead)
async def read_profile(db: DbSession, current: CurrentUserDep) -> ProfileRead:
    return profile_response(await get_user(db, current), current.role)


@router.patch("", response_model=ProfileRead, dependencies=[Depends(require_role('ROOT', 'GLOBAL_ADMIN'))])
async def update_profile(payload: ProfileUpdate, db: DbSession, current: CurrentUserDep) -> ProfileRead:
    user = await get_user(db, current)
    user.full_name = payload.full_name.strip()
    user.email = str(payload.email).lower()
    await db.commit()
    await db.refresh(user)
    return profile_response(user, current.role)


@router.patch("/password", status_code=status.HTTP_204_NO_CONTENT)
async def update_password(payload: PasswordUpdate, db: DbSession, current: CurrentUserDep, response: Response) -> None:
    user = await get_user(db, current)
    await confirm_password(user,payload.current_password,"Current password is incorrect")
    if payload.current_password == payload.new_password:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "New password must be different")
    user.password_hash = hash_password(payload.new_password)
    user.must_set_password = False
    user.session_version += 1
    await db.commit()
    refresh_password_session(response,user,current)


@router.get("/mfa", response_model=MfaStatus)
async def mfa_status(db: DbSession, current: CurrentUserDep) -> MfaStatus:
    user = await get_user(db, current)
    return MfaStatus(enabled=user.mfa_enabled, skipped=user.mfa_skipped)


@router.post("/mfa/setup", response_model=MfaSetupResponse)
async def setup_mfa(payload: MfaPasswordRequest, response: Response, db: DbSession, current: CurrentUserDep) -> MfaSetupResponse:
    user = await get_user(db, current)
    if not current.mfa_setup_required:
        await confirm_password(user,payload.password,"Password is incorrect")
    user.mfa_secret = pyotp.random_base32()
    user.mfa_enabled = False
    user.mfa_skipped = False
    user.mfa_recovery_codes = None
    user.session_version += 1
    await db.commit()
    from app.core.config import get_settings
    refresh_password_session(response, user, current, mfa_setup_required=get_settings().app_env != 'development')
    uri = pyotp.TOTP(user.mfa_secret).provisioning_uri(name=user.email, issuer_name="CampusOS")
    return MfaSetupResponse(enabled=False, skipped=False, qr_code_data_uri=qr_data_uri(uri), secret=user.mfa_secret, otpauth_uri=uri)


@router.post("/mfa/enable", response_model=MfaEnableResponse)
async def enable_mfa(payload: MfaEnableRequest, db: DbSession, current: CurrentUserDep) -> MfaEnableResponse:
    user = await get_user(db, current)
    if user.mfa_enabled:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "MFA is already enabled")
    from app.core.rate_limit import attempt_key, ensure_allowed, record_failure, clear_failures
    key = attempt_key('mfa_setup', str(user.id), 'account')
    await ensure_allowed(key)
    if not user.mfa_secret or not pyotp.TOTP(user.mfa_secret).verify(payload.otp, valid_window=1):
        await record_failure(key)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid authenticator code")
    await clear_failures(key)
    plain_codes = [recovery_code() for _ in range(8)]
    user.mfa_recovery_codes = [hash_password(code) for code in plain_codes]
    user.mfa_enabled = True
    user.mfa_skipped = False
    await db.commit()
    return MfaEnableResponse(enabled=True, skipped=False, recovery_codes=plain_codes)


@router.post("/mfa/skip", response_model=MfaStatus)
async def skip_mfa(db: DbSession, current: CurrentUserDep) -> MfaStatus:
    from app.core.config import get_settings
    if get_settings().app_env != 'development':
        raise HTTPException(403, 'MFA setup is required')
    user = await get_user(db, current)
    if user.mfa_enabled:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Disable MFA before skipping setup")
    user.mfa_skipped = True
    await db.commit()
    return MfaStatus(enabled=False, skipped=True)


@router.post("/mfa/recovery-codes", response_model=RecoveryCodesResponse)
async def generate_recovery_codes(payload: MfaPasswordRequest, db: DbSession, current: CurrentUserDep) -> RecoveryCodesResponse:
    user = await get_user(db, current)
    await confirm_password(user,payload.password,"Password is incorrect")
    if not user.mfa_enabled:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Enable MFA before generating recovery codes")
    plain_codes = [recovery_code() for _ in range(8)]
    user.mfa_recovery_codes = [hash_password(code) for code in plain_codes]
    await db.commit()
    return RecoveryCodesResponse(recovery_codes=plain_codes)



def refresh_password_session(response, user, current, *, mfa_setup_required=None):
    from app.core.security import create_access_token
    from app.modules.auth.router import set_session_cookie
    token = create_access_token(user_id=str(user.id), school_id=str(user.school_id) if user.school_id else None, role=current.role, mfa_setup_required=getattr(current,"mfa_setup_required",False) if mfa_setup_required is None else mfa_setup_required, session_version=user.session_version)
    set_session_cookie(response, token)


@router.post('/password/initial', status_code=204)
async def set_initial_password(payload: InitialPassword, response: Response, db: DbSession, current: CurrentUserDep):
    user = await get_user(db, current)
    if not user.must_set_password:
        raise HTTPException(409, 'Use the normal password-change form for this account')
    if verify_password(payload.new_password, user.password_hash):
        raise HTTPException(422, 'Choose a password different from the temporary password')
    user.password_hash = hash_password(payload.new_password)
    user.must_set_password = False
    user.session_version += 1
    await db.commit()
    refresh_password_session(response,user,current)


async def confirm_password(user,password,message):
    from app.core.rate_limit import attempt_key,ensure_allowed,record_failure,clear_failures
    key=attempt_key('profile_password',str(user.id),'account')
    await ensure_allowed(key)
    if not password or not verify_password(password,user.password_hash):
        await record_failure(key)
        raise HTTPException(400,message)
    await clear_failures(key)
