import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import DbSession, SchoolAdmin
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject
from app.modules.core_setup.schemas import (
    ClassCreate, ClassRead, SectionCreate, SectionRead, SessionCreate, SessionRead, SubjectCreate, SubjectRead,
)

router = APIRouter(prefix="/school/setup", tags=["Core setup"])


async def tenant_item(db: AsyncSession, model: type, item_id: uuid.UUID, school_id: uuid.UUID):
    item = await db.scalar(select(model).where(model.id == item_id, model.school_id == school_id))
    if not item:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Record not found")
    return item


async def ensure_class(db: AsyncSession, class_id: uuid.UUID, school_id: uuid.UUID) -> None:
    await tenant_item(db, SchoolClass, class_id, school_id)


async def create_item(db: AsyncSession, model: type, payload: BaseModel, school_id: uuid.UUID):
    item = model(school_id=school_id, **payload.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


async def update_item(db: AsyncSession, item: Any, payload: BaseModel):
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    await db.commit()
    await db.refresh(item)
    return item


@router.get("/sessions", response_model=list[SessionRead])
async def sessions(db: DbSession, user: SchoolAdmin):
    return (await db.scalars(select(AcademicSession).where(AcademicSession.school_id == user.school_id).order_by(AcademicSession.start_date.desc()))).all()


@router.post("/sessions", response_model=SessionRead, status_code=201)
async def add_session(payload: SessionCreate, db: DbSession, user: SchoolAdmin):
    return await create_item(db, AcademicSession, payload, user.school_id)


@router.put("/sessions/{item_id}", response_model=SessionRead)
async def edit_session(item_id: uuid.UUID, payload: SessionCreate, db: DbSession, user: SchoolAdmin):
    return await update_item(db, await tenant_item(db, AcademicSession, item_id, user.school_id), payload)


@router.post("/sessions/{item_id}/activate", response_model=SessionRead)
async def activate_session(item_id: uuid.UUID, db: DbSession, user: SchoolAdmin):
    item = await tenant_item(db, AcademicSession, item_id, user.school_id)
    await db.execute(update(AcademicSession).where(AcademicSession.school_id == user.school_id).values(is_active=False))
    item.is_active = True
    await db.commit()
    await db.refresh(item)
    return item


@router.get("/classes", response_model=list[ClassRead])
async def classes(db: DbSession, user: SchoolAdmin):
    return (await db.scalars(select(SchoolClass).where(SchoolClass.school_id == user.school_id).order_by(SchoolClass.display_order, SchoolClass.name))).all()


@router.post("/classes", response_model=ClassRead, status_code=201)
async def add_class(payload: ClassCreate, db: DbSession, user: SchoolAdmin):
    return await create_item(db, SchoolClass, payload, user.school_id)


@router.put("/classes/{item_id}", response_model=ClassRead)
async def edit_class(item_id: uuid.UUID, payload: ClassCreate, db: DbSession, user: SchoolAdmin):
    return await update_item(db, await tenant_item(db, SchoolClass, item_id, user.school_id), payload)


@router.get("/sections", response_model=list[SectionRead])
async def sections(db: DbSession, user: SchoolAdmin):
    return (await db.scalars(select(Section).where(Section.school_id == user.school_id).order_by(Section.name))).all()


@router.post("/sections", response_model=SectionRead, status_code=201)
async def add_section(payload: SectionCreate, db: DbSession, user: SchoolAdmin):
    await ensure_class(db, payload.class_id, user.school_id)
    return await create_item(db, Section, payload, user.school_id)


@router.put("/sections/{item_id}", response_model=SectionRead)
async def edit_section(item_id: uuid.UUID, payload: SectionCreate, db: DbSession, user: SchoolAdmin):
    await ensure_class(db, payload.class_id, user.school_id)
    return await update_item(db, await tenant_item(db, Section, item_id, user.school_id), payload)


@router.get("/subjects", response_model=list[SubjectRead])
async def subjects(db: DbSession, user: SchoolAdmin):
    return (await db.scalars(select(Subject).where(Subject.school_id == user.school_id).order_by(Subject.name))).all()


@router.post("/subjects", response_model=SubjectRead, status_code=201)
async def add_subject(payload: SubjectCreate, db: DbSession, user: SchoolAdmin):
    payload.code = payload.code.upper()
    return await create_item(db, Subject, payload, user.school_id)


@router.put("/subjects/{item_id}", response_model=SubjectRead)
async def edit_subject(item_id: uuid.UUID, payload: SubjectCreate, db: DbSession, user: SchoolAdmin):
    payload.code = payload.code.upper()
    return await update_item(db, await tenant_item(db, Subject, item_id, user.school_id), payload)


@router.delete("/{resource}/{item_id}", status_code=204)
async def remove(resource: str, item_id: uuid.UUID, db: DbSession, user: SchoolAdmin):
    models = {"sessions": AcademicSession, "classes": SchoolClass, "sections": Section, "subjects": Subject}
    model = models.get(resource)
    if not model:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resource not found")
    item = await tenant_item(db, model, item_id, user.school_id)
    await db.delete(item)
    await db.commit()
    return Response(status_code=204)
