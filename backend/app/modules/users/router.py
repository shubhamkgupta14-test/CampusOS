import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import delete, func, insert, select
from sqlalchemy.exc import IntegrityError

from app.core.deps import DbSession, SchoolAdmin
from app.modules.core_setup.models import Section, Subject
from app.modules.users.models import Teacher, teacher_subjects
from app.modules.users.schemas import TeacherCreate, TeacherRead
from app.core.human_id import make_human_id
from app.modules.root.models import School

router = APIRouter(prefix="/school/teachers", tags=["Teachers"])


async def teacher_or_404(db: DbSession, teacher_id: uuid.UUID, school_id: uuid.UUID) -> Teacher:
    teacher = await db.scalar(select(Teacher).where(Teacher.id == teacher_id, Teacher.school_id == school_id))
    if not teacher:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Teacher not found")
    return teacher


async def validate_links(payload: TeacherCreate, db: DbSession, school_id: uuid.UUID) -> None:
    if payload.subject_ids:
        count = len((await db.scalars(select(Subject.id).where(Subject.school_id == school_id, Subject.id.in_(payload.subject_ids)))).all())
        if count != len(set(payload.subject_ids)):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "One or more subjects are invalid")
    if payload.assigned_class_id:
        section = await db.scalar(select(Section).where(Section.id == payload.assigned_section_id, Section.school_id == school_id, Section.class_id == payload.assigned_class_id))
        if not section:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Class-section assignment is invalid")


async def teacher_read(db: DbSession, teacher: Teacher) -> TeacherRead:
    ids = list((await db.scalars(select(teacher_subjects.c.subject_id).where(teacher_subjects.c.teacher_id == teacher.id))).all())
    data = TeacherRead.model_validate(teacher).model_dump(exclude={"subject_ids"})
    return TeacherRead(**data, subject_ids=ids)


@router.get("", response_model=list[TeacherRead])
async def list_teachers(db: DbSession, user: SchoolAdmin):
    teachers = (await db.scalars(select(Teacher).where(Teacher.school_id == user.school_id).order_by(Teacher.full_name))).all()
    return [await teacher_read(db, item) for item in teachers]


@router.post("", response_model=TeacherRead, status_code=201)
async def add_teacher(payload: TeacherCreate, db: DbSession, user: SchoolAdmin):
    await validate_links(payload, db, user.school_id)
    data = payload.model_dump(exclude={"subject_ids"})
    if not data.get("employee_code"):
        school = await db.get(School, user.school_id)
        count = await db.scalar(select(func.count()).select_from(Teacher).where(Teacher.school_id == user.school_id)) or 0
        data["employee_code"] = make_human_id(school.school_code, "T", datetime.now().year, count + 1)
    teacher = Teacher(school_id=user.school_id, **data)
    db.add(teacher)
    await db.flush()
    if payload.subject_ids:
        await db.execute(insert(teacher_subjects), [{"teacher_id": teacher.id, "subject_id": value} for value in set(payload.subject_ids)])
    await db.commit()
    await db.refresh(teacher)
    return await teacher_read(db, teacher)


@router.put("/{teacher_id}", response_model=TeacherRead)
async def edit_teacher(teacher_id: uuid.UUID, payload: TeacherCreate, db: DbSession, user: SchoolAdmin):
    teacher = await teacher_or_404(db, teacher_id, user.school_id)
    await validate_links(payload, db, user.school_id)
    for key, value in payload.model_dump(exclude={"subject_ids"}).items():
        setattr(teacher, key, value)
    await db.execute(delete(teacher_subjects).where(teacher_subjects.c.teacher_id == teacher.id))
    if payload.subject_ids:
        await db.execute(insert(teacher_subjects), [{"teacher_id": teacher.id, "subject_id": value} for value in set(payload.subject_ids)])
    await db.commit()
    await db.refresh(teacher)
    return await teacher_read(db, teacher)


@router.delete("/{teacher_id}", status_code=204)
async def remove_teacher(teacher_id: uuid.UUID, db: DbSession, user: SchoolAdmin):
    await db.delete(await teacher_or_404(db, teacher_id, user.school_id))
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'This teacher has scheduled periods. Remove those timetable periods before deleting the teacher.') from exc
    return Response(status_code=204)
