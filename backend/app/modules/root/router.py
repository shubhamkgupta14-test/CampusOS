import hashlib
from datetime import UTC, datetime
from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import func, select

from app.core.deps import DbSession, RootUser
from app.core.security import hash_password
from app.modules.auth.models import User
from app.modules.root.models import School, SchoolStatus
from app.modules.root.schemas import InvitationAcceptRequest, InvitationResponse, SchoolCreate, SchoolCreated, SchoolDeleteAllRequest, SchoolDeleteRequest, SchoolRead, SchoolStatusUpdate
from app.modules.root.service import create_school, delete_all_schools, delete_school, resend_invitation, set_school_status
from app.modules.admissions.models import Student
from app.modules.core_setup.models import AcademicSession, SchoolClass
from app.modules.users.models import Teacher
from app.shared.pagination import Page

router = APIRouter(prefix="/root/schools", tags=["Root schools"])


@router.post("/invitations/{token}/accept", status_code=204, include_in_schema=False)
async def accept_invitation(token: str, payload: InvitationAcceptRequest, db: DbSession) -> Response:
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    user = await db.scalar(select(User).where(User.invitation_token_hash == token_hash))
    if not user or not user.invitation_expires_at or user.invitation_expires_at <= datetime.now(UTC):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invitation is invalid or expired")
    user.password_hash = hash_password(payload.password)
    user.must_set_password = False
    user.invitation_accepted_at = datetime.now(UTC)
    user.invitation_token_hash = None
    await db.commit()
    return Response(status_code=204)


async def get_school_or_404(db: DbSession, school_code: str) -> School:
    school = await db.scalar(select(School).where(School.school_code == school_code.upper()))
    if not school:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "School not found")
    return school


@router.post("", response_model=SchoolCreated, status_code=status.HTTP_201_CREATED)
async def create(payload: SchoolCreate, db: DbSession, _: RootUser) -> SchoolCreated:
    school, temporary_password, invitation_token, invitation_expires_at = await create_school(db, payload)
    data = SchoolRead.model_validate(school).model_dump()
    data.update(
        temporary_password=temporary_password,
        invitation_link=f"/invite/{invitation_token}",
        admin_email=payload.admin_email,
        invitation_expires_at=invitation_expires_at,
        invitation_status="PENDING",
    )
    return SchoolCreated(**data)


@router.get("", response_model=Page[SchoolRead])
async def list_schools(db: DbSession, _: RootUser, offset: int = 0, limit: int = 100) -> Page[SchoolRead]:
    items = list((await db.scalars(select(School).order_by(School.created_at.desc()).offset(offset).limit(min(limit, 100)))).all())
    reads = []
    for school in items:
        admin = await db.scalar(select(User).where(User.school_id == school.id).order_by(User.created_at))
        read = SchoolRead.model_validate(school)
        read.admin_email = admin.email if admin else None
        read.invitation_expires_at = admin.invitation_expires_at if admin else None
        read.invitation_status = "ACCEPTED" if admin and admin.invitation_accepted_at else ("EXPIRED" if admin and admin.invitation_expires_at and admin.invitation_expires_at <= datetime.now(UTC) else "PENDING")
        read.teacher_count = await db.scalar(select(func.count()).select_from(Teacher).where(Teacher.school_id == school.id)) or 0
        read.student_count = await db.scalar(select(func.count()).select_from(Student).where(Student.school_id == school.id)) or 0
        read.class_count = await db.scalar(select(func.count()).select_from(SchoolClass).where(SchoolClass.school_id == school.id)) or 0
        session = await db.scalar(select(AcademicSession.name).where(AcademicSession.school_id == school.id, AcademicSession.is_active.is_(True)).limit(1))
        read.current_academic_session = session
        reads.append(read)
    total = await db.scalar(select(func.count()).select_from(School)) or 0
    return Page(items=reads, total=total)


@router.get("/{school_code}", response_model=SchoolRead)
async def get_school(school_code: str, db: DbSession, _: RootUser) -> School:
    return await get_school_or_404(db, school_code)


@router.post("/{school_code}/resend-invitation", response_model=InvitationResponse)
async def resend(school_code: str, db: DbSession, _: RootUser) -> InvitationResponse:
    school = await get_school_or_404(db, school_code)
    token, expires = await resend_invitation(db, school)
    admin = await db.scalar(select(User).where(User.school_id == school.id).order_by(User.created_at))
    return InvitationResponse(invitation_link=f"/invite/{token}", admin_email=admin.email, expires_at=expires)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def remove_all(payload: SchoolDeleteAllRequest, db: DbSession, _: RootUser) -> Response:
    if payload.confirmation_code != "DELETE ALL SCHOOLS":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Confirmation phrase does not match")
    await delete_all_schools(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/{school_code}/status", response_model=SchoolRead)
async def update_status(school_code: str, payload: SchoolStatusUpdate, db: DbSession, _: RootUser) -> School:
    school = await get_school_or_404(db, school_code)
    return await set_school_status(db, school, SchoolStatus(payload.status))


@router.delete("/{school_code}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_school(school_code: str, payload: SchoolDeleteRequest, db: DbSession, _: RootUser) -> Response:
    school = await get_school_or_404(db, school_code)
    if payload.confirmation_code != school.school_code:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Confirmation code does not match")
    await delete_school(db, school)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
