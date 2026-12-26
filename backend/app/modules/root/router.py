from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import func, select

from app.core.deps import DbSession, RootUser
from app.modules.root.models import School, SchoolStatus
from app.modules.root.schemas import SchoolCreate, SchoolCreated, SchoolDeleteAllRequest, SchoolDeleteRequest, SchoolRead, SchoolStatusUpdate
from app.modules.root.service import create_school, delete_all_schools, delete_school, set_school_status
from app.shared.pagination import Page

router = APIRouter(prefix="/root/schools", tags=["Root schools"])


async def get_school_or_404(db: DbSession, school_code: str) -> School:
    school = await db.scalar(select(School).where(School.school_code == school_code.upper()))
    if not school:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "School not found")
    return school


@router.post("", response_model=SchoolCreated, status_code=status.HTTP_201_CREATED)
async def create(payload: SchoolCreate, db: DbSession, _: RootUser) -> SchoolCreated:
    school, temporary_password = await create_school(db, payload)
    data = SchoolRead.model_validate(school).model_dump()
    return SchoolCreated(**data, temporary_password=temporary_password)


@router.get("", response_model=Page[SchoolRead])
async def list_schools(db: DbSession, _: RootUser, offset: int = 0, limit: int = 100) -> Page[SchoolRead]:
    items = list((await db.scalars(select(School).order_by(School.created_at.desc()).offset(offset).limit(min(limit, 100)))).all())
    total = await db.scalar(select(func.count()).select_from(School)) or 0
    return Page(items=items, total=total)


@router.get("/{school_code}", response_model=SchoolRead)
async def get_school(school_code: str, db: DbSession, _: RootUser) -> School:
    return await get_school_or_404(db, school_code)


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
