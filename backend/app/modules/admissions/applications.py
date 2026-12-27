import uuid
from typing import Literal
from datetime import datetime, UTC
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select
from app.core.deps import DbSession, SchoolAdmin
from app.core.human_id import make_human_id
from app.modules.root.models import School
from app.modules.admissions.models import AdmissionApplication, Student
from app.modules.admissions.schemas import StudentCreate
from app.modules.admissions.router import validate_placement

router = APIRouter(prefix='/school/admissions', tags=['Admissions applications'])
class ApplicationCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    guardian_name: str = Field(min_length=2, max_length=160)
    guardian_phone: str = Field(min_length=5, max_length=30)
class ApplicationRead(ApplicationCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    status: str
    documents_checked: bool
    student_id: uuid.UUID | None
class Transition(BaseModel):
    status: Literal['APPLICATION', 'DOCUMENT_CHECK', 'APPROVED']
    documents_checked: bool = False
@router.get('', response_model=list[ApplicationRead])
async def list_applications(db: DbSession, user: SchoolAdmin):
    return (await db.scalars(select(AdmissionApplication).where(AdmissionApplication.school_id == user.school_id).order_by(AdmissionApplication.created_at.desc()))).all()
@router.post('', response_model=ApplicationRead, status_code=201)
async def create_application(payload: ApplicationCreate, db: DbSession, user: SchoolAdmin):
    item = AdmissionApplication(school_id=user.school_id, **payload.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item
async def get_application(item_id, db, user):
    item = await db.scalar(select(AdmissionApplication).where(AdmissionApplication.id == item_id, AdmissionApplication.school_id == user.school_id).with_for_update())
    if not item:
        raise HTTPException(404, 'Application not found')
    return item
@router.patch('/{item_id}', response_model=ApplicationRead)
async def transition(item_id: uuid.UUID, payload: Transition, db: DbSession, user: SchoolAdmin):
    item = await get_application(item_id, db, user)
    allowed = {'INQUIRY': 'APPLICATION', 'APPLICATION': 'DOCUMENT_CHECK', 'DOCUMENT_CHECK': 'APPROVED'}
    if allowed.get(item.status) != payload.status or (payload.status == 'APPROVED' and not payload.documents_checked):
        raise HTTPException(400, 'Follow the application workflow and confirm documents before approval')
    item.status = payload.status
    item.documents_checked = payload.documents_checked
    await db.commit()
    return item
@router.post('/{item_id}/enroll', response_model=ApplicationRead)
async def enroll(item_id: uuid.UUID, payload: StudentCreate, db: DbSession, user: SchoolAdmin):
    item = await get_application(item_id, db, user)
    if item.status != 'APPROVED' or item.student_id:
        raise HTTPException(409, 'Only an approved, unenrolled application can be enrolled')
    await validate_placement(payload, db, user.school_id)
    school = await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    ids = (await db.scalars(select(Student.admission_no).where(Student.school_id == user.school_id))).all()
    sequence = max([int(value.split('-')[-2]) for value in ids if len(value.split('-')) >= 5 and value.split('-')[-2].isdigit()] or [0]) + 1
    values = payload.model_dump()
    values.update(full_name=item.full_name, guardian_name=item.guardian_name, guardian_phone=item.guardian_phone, admission_no=make_human_id(school.school_code, 'S', datetime.now(UTC).year, sequence))
    student = Student(school_id=user.school_id, **values)
    db.add(student)
    await db.flush()
    item.student_id = student.id
    item.status = 'ENROLLED'
    await db.commit()
    return item
