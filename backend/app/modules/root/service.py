import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.redis import clear_school_cache
from app.core.security import hash_password
from app.modules.auth.models import Role, User
from app.modules.root.models import Bundle, School, SchoolModule, SchoolStatus
from app.modules.root.schemas import SchoolCreate

THEMES = {
    "ocean_blue": {"preset": "ocean_blue", "primary": "#2563EB", "accent": "#0EA5E9", "sidebar": "#0F172A"},
    "emerald": {"preset": "emerald", "primary": "#059669", "accent": "#10B981", "sidebar": "#064E3B"},
    "royal_indigo": {"preset": "royal_indigo", "primary": "#4F46E5", "accent": "#818CF8", "sidebar": "#1E1B4B"},
    "sunset_amber": {"preset": "sunset_amber", "primary": "#D97706", "accent": "#F59E0B", "sidebar": "#292524"},
    "crimson_classic": {"preset": "crimson_classic", "primary": "#DC2626", "accent": "#F87171", "sidebar": "#1F2937"},
    "slate_dark": {"preset": "slate_dark", "primary": "#3B82F6", "accent": "#38BDF8", "sidebar": "#09090B"},
}


def invitation_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def create_school(db: AsyncSession, payload: SchoolCreate) -> tuple[School, str | None, str, datetime]:
    if await db.scalar(select(School.id).where(School.school_code == payload.school_code)):
        raise HTTPException(status.HTTP_409_CONFLICT, "School code already exists")
    bundle = await db.scalar(
        select(Bundle).options(selectinload(Bundle.modules)).where(Bundle.code == payload.bundle_code)
    )
    if not bundle:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bundle catalog is not seeded")
    admin_role = await db.get(Role, "GLOBAL_ADMIN")
    if not admin_role:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Role catalog is not seeded")
    settings = get_settings()
    dev_invitation_prefill = (
        settings.app_env == "development"
        and settings.dev_fixed_password_enabled
        and settings.dev_auto_prefill_password
    )
    temporary_password = settings.dev_fixed_password if dev_invitation_prefill else secrets.token_urlsafe(14)
    invitation_token = secrets.token_urlsafe(32)
    invitation_expires_at = datetime.now(UTC) + timedelta(hours=settings.invitation_expiry_hours)
    school = School(
        school_code=payload.school_code,
        name=payload.name,
        bundle_code=payload.bundle_code,
        theme_config={**THEMES[payload.theme_preset], "board_type": payload.board_type},
    )
    db.add(school)
    await db.flush()
    module_codes = {module.code for module in bundle.modules} | set(payload.add_on_modules)
    db.add_all(SchoolModule(school_id=school.id, module_code=code) for code in module_codes)
    db.add(
        User(
            school_id=school.id,
            email=str(payload.admin_email).lower(),
            full_name=payload.admin_name,
            password_hash=hash_password(temporary_password),
            must_set_password=settings.force_first_login_password_set,
            invitation_token_hash=invitation_hash(invitation_token),
            invitation_expires_at=invitation_expires_at,
            roles=[admin_role],
        )
    )
    await db.commit()
    await db.refresh(school)
    return school, temporary_password if settings.app_env == "development" else None, invitation_token, invitation_expires_at


async def resend_invitation(db: AsyncSession, school: School) -> tuple[str, datetime]:
    admin = await db.scalar(select(User).where(User.school_id == school.id).order_by(User.created_at))
    if not admin:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Global Admin not found")
    token = secrets.token_urlsafe(32)
    expires = datetime.now(UTC) + timedelta(hours=get_settings().invitation_expiry_hours)
    admin.invitation_token_hash = invitation_hash(token)
    admin.invitation_expires_at = expires
    admin.invitation_accepted_at = None
    admin.must_set_password = True
    await db.commit()
    return token, expires


async def set_school_status(db: AsyncSession, school: School, new_status: SchoolStatus) -> School:
    school.status = new_status
    await db.commit()
    await db.refresh(school)
    try:
        await clear_school_cache(str(school.id))
    except Exception:
        pass
    return school


async def delete_school(db: AsyncSession, school: School) -> None:
    school_id = str(school.id)
    actor=db.info.get('audit_actor')
    if actor:
        from app.modules.audit.service import audit
        audit(db,actor,'Schools','DELETE',f'Deleted school {school.name} ({school.school_code})',school.school_code)
    await db.execute(delete(School).where(School.id == school.id))
    await db.commit()
    from app.modules.uploads.storage import remove_school_files
    await remove_school_files(school_id)
    try:
        await clear_school_cache(school_id)
    except Exception:
        pass


async def delete_all_schools(db: AsyncSession) -> None:
    from app.modules.uploads.storage import remove_school_files
    school_ids = (await db.scalars(select(School.id))).all()
    actor=db.info.get('audit_actor')
    if actor:
        from app.modules.audit.service import audit
        audit(db,actor,'Schools','DELETE','Deleted all schools')
    await db.execute(delete(School))
    await db.commit()
    for school_id in school_ids:
        await remove_school_files(school_id)
    try:
        await clear_school_cache("*")
    except Exception:
        pass
