import uuid

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import func, select

from app.core.deps import DbSession, SchoolAdmin
from app.modules.admissions.models import Student
from app.modules.admissions.schemas import StudentCreate, StudentRead
from app.modules.core_setup.models import AcademicSession, Section
from app.core.human_id import make_human_id
from app.modules.root.models import School

router = APIRouter(prefix="/school/students", tags=["Admissions and students"])


async def student_or_404(db: DbSession, student_id: uuid.UUID, school_id: uuid.UUID) -> Student:
    student = await db.scalar(select(Student).where(Student.id == student_id, Student.school_id == school_id))
    if not student:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Student not found")
    return student


async def validate_placement(payload: StudentCreate, db: DbSession, school_id: uuid.UUID) -> None:
    session = await db.scalar(select(AcademicSession.id).where(AcademicSession.id == payload.academic_session_id, AcademicSession.school_id == school_id))
    section = await db.scalar(select(Section.id).where(Section.id == payload.section_id, Section.class_id == payload.class_id, Section.school_id == school_id))
    if not session or not section:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Session, class, or section is invalid")


@router.get("", response_model=list[StudentRead])
async def list_students(db: DbSession, user: SchoolAdmin):
    return (await db.scalars(select(Student).where(Student.school_id == user.school_id).order_by(Student.full_name))).all()


@router.post("", response_model=StudentRead, status_code=201)
async def admit_student(payload: StudentCreate, db: DbSession, user: SchoolAdmin):
    await validate_placement(payload, db, user.school_id)
    values = payload.model_dump()
    if not values.get("admission_no"):
        school = await db.get(School, user.school_id)
        count = await db.scalar(select(func.count()).select_from(Student).where(Student.school_id == user.school_id)) or 0
        values["admission_no"] = make_human_id(school.school_code, "S", payload.dob.year, count + 1)
    student = Student(school_id=user.school_id, **values)
    db.add(student)
    await db.commit()
    await db.refresh(student)
    return student


@router.put("/{student_id}", response_model=StudentRead)
async def edit_student(student_id: uuid.UUID, payload: StudentCreate, db: DbSession, user: SchoolAdmin):
    student = await student_or_404(db, student_id, user.school_id)
    await validate_placement(payload, db, user.school_id)
    for key, value in payload.model_dump().items():
        setattr(student, key, value)
    await db.commit()
    await db.refresh(student)
    return student


@router.delete("/{student_id}", status_code=204)
async def remove_student(student_id: uuid.UUID, db: DbSession, user: SchoolAdmin):
    await db.delete(await student_or_404(db, student_id, user.school_id))
    await db.commit()
    return Response(status_code=204)
