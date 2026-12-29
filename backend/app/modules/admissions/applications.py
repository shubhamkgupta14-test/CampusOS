import uuid
from typing import Literal
from datetime import datetime, UTC, date
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select, func
from app.modules.core_setup.models import SchoolClass, AcademicSession
from app.core.deps import DbSession, SchoolAccess
from app.core.human_id import make_human_id
from app.modules.root.models import School
from app.modules.admissions.models import AdmissionApplication, Student
from app.modules.admissions.profile_schemas import EnrollmentRequest
from app.modules.admissions.router import validate_placement
from app.modules.admissions.router import PLACEMENT_FIELDS
from app.modules.enrollments.models import StudentEnrollment

router = APIRouter(prefix='/school/admissions', tags=['Admissions applications'])
class ApplicationCreate(BaseModel):
    student_name: str = Field(min_length=2, max_length=160)
    target_class_id: uuid.UUID
    guardian_name: str = Field(min_length=2, max_length=160)
    guardian_phone: str = Field(min_length=5, max_length=30)
class ApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    student_name: str
    target_class_id: uuid.UUID | None
    guardian_name: str
    guardian_phone: str
    status: str
    documents_checked: bool
    student_id: uuid.UUID | None
class Transition(BaseModel):
    status: Literal['APPLIED', 'APPROVED', 'REJECTED']
    documents_checked: bool = False
@router.get('', response_model=list[ApplicationRead])
async def list_applications(db: DbSession, user: SchoolAccess):
    return (await db.scalars(select(AdmissionApplication).where(AdmissionApplication.school_id == user.school_id).order_by(AdmissionApplication.created_at.desc()))).all()
@router.post('', response_model=ApplicationRead, status_code=201)
async def create_application(payload: ApplicationCreate, db: DbSession, user: SchoolAccess):
    target = await db.scalar(select(SchoolClass.id).where(SchoolClass.id == payload.target_class_id, SchoolClass.school_id == user.school_id))
    if not target:
        raise HTTPException(400, 'Invalid target class')
    values = payload.model_dump()
    values['full_name'] = values.pop('student_name')
    item = AdmissionApplication(school_id=user.school_id, **values)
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
async def transition(item_id: uuid.UUID, payload: Transition, db: DbSession, user: SchoolAccess):
    item = await get_application(item_id, db, user)
    allowed = {'ENQUIRY': {'APPLIED', 'REJECTED'}, 'APPLIED': {'APPROVED', 'REJECTED'}, 'APPROVED': {'REJECTED'}}
    if payload.status not in allowed.get(item.status, set()):
        raise HTTPException(409, 'This transition is not allowed; enrolled and rejected admissions are locked')
    item.status = payload.status
    item.documents_checked = payload.documents_checked
    await db.commit()
    return item
@router.post('/{item_id}/enroll', response_model=ApplicationRead)
async def enroll(item_id: uuid.UUID, payload: EnrollmentRequest, db: DbSession, user: SchoolAccess):
    item = await get_application(item_id, db, user)
    if item.status != 'APPROVED' or item.student_id:
        raise HTTPException(409, 'Only an approved, unenrolled application can be enrolled')
    await validate_placement(payload, db, user.school_id)
    session = await db.get(AcademicSession, payload.academic_session_id)
    if not session.is_active or session.end_date < date.today():
        raise HTTPException(400, 'Choose an active, unexpired academic session')
    school = await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    if await db.scalar(select(Student.id).where(Student.school_id == user.school_id, Student.profile_data['aadhaar'].as_string() == payload.profile.aadhaar)):
        raise HTTPException(409, 'A student with this Aadhaar is already enrolled in this school')
    ids = (await db.scalars(select(Student.admission_no).where(Student.school_id == user.school_id))).all()
    sequence = max([int(value.split('-')[-2]) for value in ids if len(value.split('-')) >= 5 and value.split('-')[-2].isdigit()] or [0]) + 1
    values = payload.model_dump()
    next_roll = (await db.scalar(select(func.max(StudentEnrollment.roll_no)).where(StudentEnrollment.school_id == user.school_id, StudentEnrollment.academic_session_id == payload.academic_session_id, StudentEnrollment.class_id == payload.class_id, StudentEnrollment.section_id == payload.section_id)) or 0) + 1
    if await db.scalar(select(StudentEnrollment.id).where(StudentEnrollment.school_id == user.school_id, StudentEnrollment.academic_session_id == payload.academic_session_id, StudentEnrollment.class_id == payload.class_id, StudentEnrollment.section_id == payload.section_id, StudentEnrollment.roll_no == payload.roll_no)):
        raise HTTPException(409, f'Roll number is already used. Next available roll number: {next_roll}')
    values = {key: value for key, value in values.items() if key not in PLACEMENT_FIELDS | {'enrollment_id', 'profile'}}
    values['profile_data'] = payload.profile.model_dump(mode='json')
    values.update(admission_id=item.id, admission_no=make_human_id(school.school_code, 'S', datetime.now(UTC).year, sequence))
    student = Student(school_id=user.school_id, **values)
    db.add(student)
    await db.flush()
    db.add(StudentEnrollment(school_id=user.school_id, student_id=student.id, **{key: getattr(payload, key) for key in PLACEMENT_FIELDS}))
    item.student_id = student.id
    item.status = 'ENROLLED'
    await db.commit()
    return item
