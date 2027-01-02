from fastapi import APIRouter, Request, Response, Query

from app.core.config import get_settings
from app.core.deps import CurrentUserDep, DbSession
from app.modules.auth.schemas import (
    CurrentUser,
    MfaLoginRequest,
    RootLoginRequest,
    SchoolLoginRequest,
    TokenResponse,
)
from app.modules.auth.service import (
    authenticate_root,
    authenticate_school,
    verify_mfa_login,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def set_session_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.jwt_expire_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )


async def log_sign_in(db, token):
    from app.core.security import decode_access_token
    from app.modules.auth.models import User
    from app.modules.auth.schemas import AuthenticatedUser
    from app.modules.root.models import School
    from app.modules.audit.service import audit
    import uuid

    payload = decode_access_token(token.access_token)
    account = await db.get(User, uuid.UUID(payload["sub"]))
    actor = AuthenticatedUser(
        account.id, account.school_id, payload["role"], account.email, account.full_name
    )
    school = await db.get(School, account.school_id) if account.school_id else None
    audit(
        db,
        actor,
        "Authentication",
        "LOGIN",
        f"Signed in as {account.full_name}",
        school.school_code if school else "Platform",
    )
    await db.commit()


@router.post("/root/login", response_model=TokenResponse)
async def root_login(
    payload: RootLoginRequest, db: DbSession, request: Request, response: Response
) -> TokenResponse:
    token = await authenticate_root(db, payload.email, payload.password, request)
    if not token.mfa_required:
        set_session_cookie(response, token.access_token)
        await log_sign_in(db, token)
    return token


@router.post("/login", response_model=TokenResponse)
async def school_login(
    payload: SchoolLoginRequest, db: DbSession, request: Request, response: Response
) -> TokenResponse:
    token = await authenticate_school(
        db, payload.school_code, payload.email, payload.password, request
    )
    if not token.mfa_required:
        set_session_cookie(response, token.access_token)
        await log_sign_in(db, token)
    return token


@router.post("/mfa/verify", response_model=TokenResponse)
async def verify_login_mfa(
    payload: MfaLoginRequest, db: DbSession, request: Request, response: Response
) -> TokenResponse:
    token = await verify_mfa_login(db, payload, request)
    set_session_cookie(response, token.access_token)
    await log_sign_in(db, token)
    return token


@router.post("/logout", status_code=204)
async def logout(response: Response, request: Request) -> Response:
    from app.core.session_tokens import revoke_session
    settings = get_settings()
    authorization = request.headers.get("authorization", "")
    token = authorization[7:] if authorization.lower().startswith("bearer ") else request.cookies.get(settings.session_cookie_name)
    await revoke_session(token)
    response.status_code = 204
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        httponly=True,
    )
    return response


@router.get("/me", response_model=CurrentUser)
async def me(user: CurrentUserDep) -> CurrentUser:
    return CurrentUser(
        id=user.id,
        school_id=user.school_id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        must_set_password=getattr(user, "must_set_password", False),
        mfa_setup_required=getattr(user, "mfa_setup_required", False),
    )


@router.get("/school-branding")
async def login_branding(
    db: DbSession, response: Response, school_code: str = Query("", max_length=32)
):
    from sqlalchemy import select
    from app.modules.root.models import School, SchoolStatus

    school = await db.scalar(
        select(School).where(
            School.school_code == school_code.strip().upper(),
            School.status == SchoolStatus.ACTIVE,
        )
    )
    theme = school.theme_config if school else {}
    response.headers["Cache-Control"] = "no-store"
    return {
        "school_code": school.school_code if school else "",
        "primary": theme.get("primary", "#2563EB"),
        "accent": theme.get("accent", "#0EA5E9"),
        "cover_data": theme.get("login_cover_data", ""),
    }
