import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy import select, update, func
from sqlalchemy.exc import IntegrityError
from app.modules.admissions.models import AdmissionApplication
from app.modules.enrollments.models import StudentEnrollment, ClassMonitor
from app.modules.admissions.models import Student as StudentIdentity
from app.modules.fees.models import FeePayment
from app.modules.root.models import School
from app.modules.users.models import Teacher, teacher_subjects
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import DbSession, SchoolAccess
from app.core.permissions import allowed
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject, ClassSubject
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
async def sessions(db: DbSession, user: SchoolAccess):
    return (await db.scalars(select(AcademicSession).where(AcademicSession.school_id == user.school_id).order_by(AcademicSession.start_date.desc()))).all()


@router.post("/sessions", response_model=SessionRead, status_code=201)
async def add_session(payload: SessionCreate, db: DbSession, user: SchoolAccess):
    return await create_item(db, AcademicSession, payload, user.school_id)


@router.put("/sessions/{item_id}", response_model=SessionRead)
async def edit_session(item_id: uuid.UUID, payload: SessionCreate, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    item = await tenant_item(db, AcademicSession, item_id, user.school_id)
    if (item.start_date != payload.start_date or item.end_date != payload.end_date) and await db.scalar(select(FeePayment.id).join(StudentEnrollment, StudentEnrollment.id == FeePayment.enrollment_id).where(FeePayment.school_id == user.school_id, StudentEnrollment.academic_session_id == item_id).limit(1)):
        raise HTTPException(409, 'Session dates cannot change after fees have been collected')
    return await update_item(db, item, payload)


@router.post("/sessions/{item_id}/activate", response_model=SessionRead)
async def activate_session(item_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    item = await tenant_item(db, AcademicSession, item_id, user.school_id)
    if item.end_date < date.today():
        raise HTTPException(400, 'An expired academic session cannot be activated')
    await db.execute(update(AcademicSession).where(AcademicSession.school_id == user.school_id).values(is_active=False))
    item.is_active = True
    await db.commit()
    await db.refresh(item)
    return item


@router.get("/classes", response_model=list[ClassRead])
async def classes(db: DbSession, user: SchoolAccess):
    return (await db.scalars(select(SchoolClass).where(SchoolClass.school_id == user.school_id).order_by(SchoolClass.name))).all()


@router.post("/classes", response_model=ClassRead, status_code=201)
async def add_class(payload: ClassCreate, db: DbSession, user: SchoolAccess):
    return await create_item(db, SchoolClass, payload, user.school_id)


@router.put("/classes/{item_id}", response_model=ClassRead)
async def edit_class(item_id: uuid.UUID, payload: ClassCreate, db: DbSession, user: SchoolAccess):
    return await update_item(db, await tenant_item(db, SchoolClass, item_id, user.school_id), payload)


@router.get("/sections", response_model=list[SectionRead])
async def sections(db: DbSession, user: SchoolAccess):
    return (await db.scalars(select(Section).where(Section.school_id == user.school_id).order_by(Section.name))).all()


@router.post("/sections", response_model=SectionRead, status_code=201)
async def add_section(payload: SectionCreate, db: DbSession, user: SchoolAccess):
    await ensure_class(db, payload.class_id, user.school_id)
    return await create_item(db, Section, payload, user.school_id)


@router.put("/sections/{item_id}", response_model=SectionRead)
async def edit_section(item_id: uuid.UUID, payload: SectionCreate, db: DbSession, user: SchoolAccess):
    await ensure_class(db, payload.class_id, user.school_id)
    return await update_item(db, await tenant_item(db, Section, item_id, user.school_id), payload)


@router.get("/subjects", response_model=list[SubjectRead])
async def subjects(db: DbSession, user: SchoolAccess):
    rows=(await db.scalars(select(Subject).where(Subject.school_id==user.school_id).order_by(Subject.name))).all()
    counts=dict((await db.execute(select(teacher_subjects.c.subject_id,func.count()).join(Teacher,Teacher.id==teacher_subjects.c.teacher_id).where(Teacher.school_id==user.school_id).group_by(teacher_subjects.c.subject_id))).all())
    for row in rows:
        row.teacher_count=counts.get(row.id,0)
    return rows


@router.post("/subjects", response_model=SubjectRead, status_code=201)
async def add_subject(payload: SubjectCreate, db: DbSession, user: SchoolAccess):
    payload.code = payload.code.upper()
    return await create_item(db, Subject, payload, user.school_id)


@router.put("/subjects/{item_id}", response_model=SubjectRead)
async def edit_subject(item_id: uuid.UUID, payload: SubjectCreate, db: DbSession, user: SchoolAccess):
    payload.code = payload.code.upper()
    return await update_item(db, await tenant_item(db, Subject, item_id, user.school_id), payload)


@router.delete("/{resource}/{item_id}", status_code=204)
async def remove(resource: str, item_id: uuid.UUID, db: DbSession, user: SchoolAccess, keep_class: bool = False):
    models = {"sessions": AcademicSession, "classes": SchoolClass, "sections": Section, "subjects": Subject}
    model = models.get(resource)
    if not model:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resource not found")
    item = await tenant_item(db, model, item_id, user.school_id)
    try:
        if resource == 'sections':
            parent = await db.scalar(select(SchoolClass).where(SchoolClass.id == item.class_id, SchoolClass.school_id == user.school_id).with_for_update())
            await db.execute(update(Teacher).where(Teacher.school_id == user.school_id, Teacher.assigned_section_id == item.id).values(assigned_class_id=None, assigned_section_id=None))
            await db.delete(item)
            await db.flush()
            remaining = await db.scalar(select(func.count()).select_from(Section).where(Section.school_id == user.school_id, Section.class_id == parent.id))
            if not remaining and not keep_class:
                await db.delete(parent)
        else:
            await db.delete(item)
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'This record is in use by student records, attendance, fees or timetables. Remove those references before deleting it.') from exc
    return Response(status_code=204)


@router.get('/sessions/{item_id}/details')
async def session_details(item_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    await tenant_item(db, AcademicSession, item_id, user.school_id)
    students = list((await db.scalars(select(StudentEnrollment).where(StudentEnrollment.school_id == user.school_id, StudentEnrollment.academic_session_id == item_id))).all())
    class_ids = {s.class_id for s in students}
    section_ids = {s.section_id for s in students}
    admissions = await db.scalar(select(func.count()).select_from(AdmissionApplication).where(AdmissionApplication.school_id == user.school_id, AdmissionApplication.student_id.in_([s.student_id for s in students]))) or 0
    teachers = await db.scalar(select(func.count()).select_from(Teacher).where(Teacher.school_id == user.school_id, Teacher.assigned_section_id.in_(section_ids))) or 0
    return dict(admissions=admissions, students=len(students), teachers=teachers, classes=len(class_ids))


@router.get('/classes/{item_id}/details')
async def class_details(item_id: uuid.UUID, db: DbSession, user: SchoolAccess, section_id: uuid.UUID | None = None):
    from app.modules.timetable.models import TimetableSlot
    school_class = await tenant_item(db, SchoolClass, item_id, user.school_id)
    if section_id:
        section = await tenant_item(db, Section, section_id, user.school_id)
        if section.class_id != item_id:
            raise HTTPException(400, 'Section does not belong to this class')
    query = select(StudentEnrollment).join(AcademicSession, AcademicSession.id == StudentEnrollment.academic_session_id).where(StudentEnrollment.school_id == user.school_id, StudentEnrollment.class_id == item_id, AcademicSession.is_active.is_(True))
    teacher_query = select(Teacher).where(Teacher.school_id == user.school_id, Teacher.assigned_class_id == item_id)
    if section_id:
        query = query.where(StudentEnrollment.section_id == section_id)
        teacher_query = teacher_query.where(Teacher.assigned_section_id == section_id)
    students = (await db.scalars(query)).all()
    teachers = (await db.scalars(teacher_query)).all()
    assignments = []
    for teacher in teachers:
        subjects = (await db.scalars(select(Subject.name).join(teacher_subjects, teacher_subjects.c.subject_id == Subject.id).where(teacher_subjects.c.teacher_id == teacher.id, Subject.school_id == user.school_id))).all()
        assignments.append(dict(name=teacher.full_name, subjects=list(subjects)))
    monitor = await db.scalar(select(StudentIdentity.full_name).join(StudentEnrollment, StudentEnrollment.student_id == StudentIdentity.id).join(ClassMonitor, ClassMonitor.enrollment_id == StudentEnrollment.id).join(AcademicSession, AcademicSession.id == ClassMonitor.academic_session_id).where(ClassMonitor.school_id == user.school_id, ClassMonitor.class_id == item_id, ClassMonitor.section_id == section_id, AcademicSession.is_active.is_(True)))
    scheduled = select(TimetableSlot, Subject.name, Teacher.full_name).join(Subject, Subject.id == TimetableSlot.subject_id).join(Teacher, Teacher.id == TimetableSlot.teacher_id).join(AcademicSession, AcademicSession.id == TimetableSlot.academic_session_id).where(TimetableSlot.school_id == user.school_id, TimetableSlot.class_id == item_id, AcademicSession.is_active.is_(True), AcademicSession.end_date >= date.today())
    if section_id:
        scheduled = scheduled.where((TimetableSlot.section_id == section_id) | TimetableSlot.section_id.is_(None))
    teaching = {}
    for slot, subject_name, teacher_name in (await db.execute(scheduled.order_by(Subject.name, Teacher.full_name, TimetableSlot.weekday, TimetableSlot.period_number))).all():
        key = (slot.subject_id, slot.teacher_id)
        entry = teaching.setdefault(key, dict(id=f'{slot.subject_id}:{slot.teacher_id}', subject=subject_name, teacher=teacher_name, period=[], days={}))
        entry['days'].setdefault(str((slot.weekday+1)%7),[]).append(slot.period_number)
        entry['period'].append(f'{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][slot.weekday]} P{slot.period_number}')
    for entry in teaching.values():
        entry['period'] = ', '.join(dict.fromkeys(entry['period']))
    role = getattr(user, 'role', 'GLOBAL_ADMIN')
    class_subjects=(await db.execute(select(Subject.code,Subject.name).join(ClassSubject,ClassSubject.subject_id==Subject.id).join(AcademicSession,AcademicSession.id==ClassSubject.academic_session_id).where(ClassSubject.school_id==user.school_id,ClassSubject.class_id==item_id,AcademicSession.is_active.is_(True),AcademicSession.end_date>=date.today()).order_by(Subject.code))).all()
    metadata = section if section_id else school_class
    return dict(room_label=getattr(metadata,"room_label",""), seat_limit=getattr(metadata,"seat_limit",None), class_teacher_id=str(teachers[0].id) if teachers else None, subjects=[dict(code=code,name=name) for code,name in class_subjects] if allowed(role,'subjects') else [],students=len(students), class_teacher=', '.join(t.full_name for t in teachers) or None, monitor=monitor,
        teachers=assignments if allowed(role, 'subjects') else [], timetable_assignments=list(teaching.values()) if allowed(role, 'timetable') else [])


class QuickClassAssignment(BaseModel):
    section_id: uuid.UUID | None = None
    kind: str
    recipient_id: uuid.UUID | None = None

@router.get('/classes/{item_id}/assignment-options')
async def class_assignment_options(item_id: uuid.UUID, db: DbSession, user: SchoolAccess, section_id: uuid.UUID | None = None):
    await tenant_item(db, SchoolClass, item_id, user.school_id)
    if section_id:
        section = await tenant_item(db, Section, section_id, user.school_id)
        if section.class_id != item_id:
            raise HTTPException(400, 'Invalid section')
    from app.modules.users.eligibility import can_teach_class
    teachers = (await db.scalars(select(Teacher).where(Teacher.school_id == user.school_id).order_by(Teacher.full_name))).all()
    students = (await db.execute(select(StudentEnrollment.id, StudentIdentity.full_name, StudentIdentity.admission_no).join(StudentIdentity, StudentIdentity.id == StudentEnrollment.student_id).join(AcademicSession, AcademicSession.id == StudentEnrollment.academic_session_id).where(StudentEnrollment.school_id == user.school_id, StudentEnrollment.class_id == item_id, StudentEnrollment.section_id == section_id, StudentEnrollment.status == 'ACTIVE', AcademicSession.is_active.is_(True), AcademicSession.end_date >= date.today()).order_by(StudentIdentity.full_name))).all()
    return dict(teachers=[dict(id=str(t.id), name=f'{t.full_name} / {t.employee_code}') for t in teachers if can_teach_class(t, item_id, section_id) and (not t.assigned_class_id or (t.assigned_class_id == item_id and t.assigned_section_id == section_id))], students=[dict(id=str(id), name=f'{name} / {code}') for id, name, code in students])

@router.put('/classes/{item_id}/quick-assignment')
async def quick_class_assignment(item_id: uuid.UUID, payload: QuickClassAssignment, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    await tenant_item(db, SchoolClass, item_id, user.school_id)
    if payload.section_id:
        section = await tenant_item(db, Section, payload.section_id, user.school_id)
        if section.class_id != item_id:
            raise HTTPException(400, 'Invalid section')
    session = await db.scalar(select(AcademicSession).where(AcademicSession.school_id == user.school_id, AcademicSession.is_active.is_(True), AcademicSession.end_date >= date.today()))
    if not session:
        raise HTTPException(409, 'Activate an academic session first')
    if payload.kind == 'monitor':
        monitor = await db.scalar(select(ClassMonitor).where(ClassMonitor.school_id == user.school_id, ClassMonitor.academic_session_id == session.id, ClassMonitor.class_id == item_id, ClassMonitor.section_id == payload.section_id))
        if payload.recipient_id:
            enrollment = await tenant_item(db, StudentEnrollment, payload.recipient_id, user.school_id)
            if enrollment.academic_session_id != session.id or enrollment.class_id != item_id or enrollment.section_id != payload.section_id or enrollment.status != 'ACTIVE':
                raise HTTPException(400, 'Choose an active student in this class-section')
            if monitor:
                monitor.enrollment_id = enrollment.id
            else:
                db.add(ClassMonitor(school_id=user.school_id, academic_session_id=session.id, class_id=item_id, section_id=payload.section_id, enrollment_id=enrollment.id))
        elif monitor:
            await db.delete(monitor)
    elif payload.kind == 'teacher':
        if not payload.section_id:
            raise HTTPException(400, 'Add a section before assigning its class teacher')
        from app.modules.users.eligibility import can_teach_class
        from app.modules.timetable.models import TimetableSlot
        slots = (await db.scalars(select(TimetableSlot).where(TimetableSlot.school_id == user.school_id, TimetableSlot.academic_session_id == session.id, TimetableSlot.class_id == item_id, TimetableSlot.section_id == payload.section_id, TimetableSlot.period_number == 1))).all()
        if payload.recipient_id:
            teacher = await tenant_item(db, Teacher, payload.recipient_id, user.school_id)
            if not can_teach_class(teacher, item_id, payload.section_id):
                raise HTTPException(400, 'Teacher is not eligible for this class-section')
            if teacher.assigned_class_id and (teacher.assigned_class_id != item_id or teacher.assigned_section_id != payload.section_id):
                raise HTTPException(409, 'Teacher already manages a different class-section')
            subjects = set((await db.scalars(select(teacher_subjects.c.subject_id).where(teacher_subjects.c.teacher_id == teacher.id))).all())
            for slot in slots:
                if slot.subject_id not in subjects:
                    raise HTTPException(409, 'This teacher cannot teach a first-period subject. Update the timetable first')
                if await db.scalar(select(TimetableSlot.id).where(TimetableSlot.school_id == user.school_id, TimetableSlot.academic_session_id == session.id, TimetableSlot.teacher_id == teacher.id, TimetableSlot.id != slot.id, TimetableSlot.weekday == slot.weekday, TimetableSlot.start_minute < slot.end_minute, TimetableSlot.end_minute > slot.start_minute).limit(1)):
                    raise HTTPException(409, 'Teacher has another class during the first period')
            for slot in slots:
                slot.teacher_id = teacher.id
        elif slots:
            raise HTTPException(409, 'A generated timetable requires a class teacher for the first period')
        current = (await db.scalars(select(Teacher).where(Teacher.school_id == user.school_id, Teacher.assigned_class_id == item_id, Teacher.assigned_section_id == payload.section_id))).all()
        for old in current:
            old.assigned_class_id, old.assigned_section_id = None, None
        if payload.recipient_id:
            teacher.assigned_class_id, teacher.assigned_section_id = item_id, payload.section_id
    else:
        raise HTTPException(422, 'Choose teacher or monitor')
    await db.commit()
    return {'saved': True}
