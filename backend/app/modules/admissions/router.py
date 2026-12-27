import uuid

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.modules.root.models import School
from app.modules.admissions.roll_numbers import ensure_unique_roll

from app.core.deps import DbSession, SchoolAdmin
from app.modules.admissions.models import Student, AdmissionApplication
from app.modules.admissions.schemas import StudentCreate, StudentRead
from app.modules.core_setup.models import AcademicSession, Section, SchoolClass

router = APIRouter(prefix="/school/students", tags=["Admissions and students"])


async def student_or_404(db: DbSession, student_id: uuid.UUID, school_id: uuid.UUID) -> Student:
    student = await db.scalar(select(Student).where(Student.id == student_id, Student.school_id == school_id))
    if not student:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Student not found")
    return student


async def validate_placement(payload: StudentCreate, db: DbSession, school_id: uuid.UUID) -> None:
    session = await db.scalar(select(AcademicSession.id).where(AcademicSession.id == payload.academic_session_id, AcademicSession.school_id == school_id))
    school_class = await db.scalar(select(SchoolClass.id).where(SchoolClass.id == payload.class_id, SchoolClass.school_id == school_id))
    section = True if payload.section_id is None else await db.scalar(select(Section.id).where(Section.id == payload.section_id, Section.class_id == payload.class_id, Section.school_id == school_id))
    if not session or not school_class or not section:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Session, class, or section is invalid")


@router.get("", response_model=list[StudentRead])
async def list_students(db: DbSession, user: SchoolAdmin):
    return (await db.scalars(select(Student).where(Student.school_id == user.school_id).order_by(Student.full_name))).all()


@router.post("", response_model=StudentRead, status_code=201)
async def admit_student(payload: StudentCreate, db: DbSession, user: SchoolAdmin):
    raise HTTPException(status.HTTP_409_CONFLICT, "Enroll an approved application through Admissions to create a student")


@router.put("/{student_id}", response_model=StudentRead)
async def edit_student(student_id: uuid.UUID, payload: StudentCreate, db: DbSession, user: SchoolAdmin):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    student = await student_or_404(db, student_id, user.school_id)
    await validate_placement(payload, db, user.school_id)
    await ensure_unique_roll(db, user.school_id, payload, exclude_id=student.id)
    for key, value in payload.model_dump().items():
        setattr(student, key, value)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'Student ID or roll number is already assigned. Refresh and choose an available number.') from exc
    await db.refresh(student)
    return student


@router.delete("/{student_id}", status_code=204)
async def remove_student(student_id: uuid.UUID, db: DbSession, user: SchoolAdmin):
    student = await student_or_404(db, student_id, user.school_id)
    admission = await db.scalar(select(AdmissionApplication).where(
        AdmissionApplication.school_id == user.school_id,
        AdmissionApplication.student_id == student.id,
    ).with_for_update())
    if admission:
        admission.details = {**(admission.details or {}), 'student_deleted': True, 'deleted_admission_no': student.admission_no}
        admission.student_id = None
        await db.flush()
    await db.delete(student)
    await db.commit()
    return Response(status_code=204)
