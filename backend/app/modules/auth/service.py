from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, verify_password
from app.modules.auth.models import User
from app.modules.auth.schemas import TokenResponse
from app.modules.root.models import School, SchoolStatus


def issue_token(user: User, role: str) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(
            user_id=str(user.id), role=role, school_id=str(user.school_id) if user.school_id else None
        ),
        must_set_password=user.must_set_password,
    )


async def authenticate_root(db: AsyncSession, email: str, password: str) -> TokenResponse:
    user = await db.scalar(select(User).where(User.school_id.is_(None), User.email == email.lower()))
    if not user or not user.is_active or not verify_password(password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    if "ROOT" not in {role.code for role in user.roles}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Root access required")
    return issue_token(user, "ROOT")


async def authenticate_school(
    db: AsyncSession, school_code: str, email: str, password: str
) -> TokenResponse:
    school = await db.scalar(select(School).where(School.school_code == school_code.upper()))
    if not school:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    if school.status == SchoolStatus.DISABLED:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "School access is disabled")
    user = await db.scalar(
        select(User).where(User.school_id == school.id, User.email == email.lower(), User.is_active.is_(True))
    )
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    roles = {role.code for role in user.roles}
    if "GLOBAL_ADMIN" not in roles:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "School administrator access required")
    return issue_token(user, "GLOBAL_ADMIN")
