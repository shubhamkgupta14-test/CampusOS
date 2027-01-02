from app.modules.certificates.models import Certificate
import uuid
from datetime import datetime, date

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import delete, insert, select
from sqlalchemy.exc import IntegrityError

from app.core.deps import DbSession, SchoolAccess
from app.modules.core_setup.models import Section, Subject, SchoolClass, AcademicSession
from app.modules.users.models import Teacher, TeacherDocument, teacher_subjects
from app.modules.timetable.models import TimetableSlot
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
    if payload.eligible_class_sections is not None:
        scopes = payload.eligible_class_sections
        if len({(scope.class_id, scope.section_id) for scope in scopes}) != len(scopes):
            raise HTTPException(400, 'Teaching class-sections must be unique')
        for scope in scopes:
            if not await db.scalar(select(SchoolClass.id).where(SchoolClass.id == scope.class_id, SchoolClass.school_id == school_id)):
                raise HTTPException(400, 'Invalid teaching class')
            if scope.section_id:
                if not await db.scalar(select(Section.id).where(Section.id == scope.section_id, Section.class_id == scope.class_id, Section.school_id == school_id)):
                    raise HTTPException(400, 'Invalid teaching section')
            elif await db.scalar(select(Section.id).where(Section.class_id == scope.class_id, Section.school_id == school_id).limit(1)):
                raise HTTPException(400, 'Select an individual section for this teaching class')
        payload.eligible_class_ids = list({scope.class_id for scope in scopes})
        if payload.assigned_class_id and (payload.assigned_class_id, payload.assigned_section_id) not in {(scope.class_id, scope.section_id) for scope in scopes}:
            raise HTTPException(400, 'Class teacher must be eligible for this exact class-section')
    if payload.eligible_class_ids is not None:
        actual = set((await db.scalars(select(SchoolClass.id).where(SchoolClass.school_id == school_id, SchoolClass.id.in_(payload.eligible_class_ids)))).all())
        if actual != set(payload.eligible_class_ids):
            raise HTTPException(400, 'One or more teaching classes are invalid')
        if payload.assigned_class_id and payload.assigned_class_id not in payload.eligible_class_ids:
            raise HTTPException(400, 'The class-teacher assignment must be within this teacher’s eligible classes')


async def expanded_scopes(db, school_id, class_ids):
    """Freeze legacy class-only assignments to today's exact sections."""
    sections = (await db.scalars(select(Section).where(Section.school_id == school_id, Section.class_id.in_([uuid.UUID(str(value)) for value in class_ids])))).all()
    return [dict(class_id=str(class_id), section_id=str(section.id)) for class_id in class_ids for section in sections if str(section.class_id) == str(class_id)] + [dict(class_id=str(class_id), section_id=None) for class_id in class_ids if not any(str(section.class_id) == str(class_id) for section in sections)]


async def teacher_read(db: DbSession, teacher: Teacher) -> TeacherRead:
    ids = list((await db.scalars(select(teacher_subjects.c.subject_id).where(teacher_subjects.c.teacher_id == teacher.id))).all())
    data = TeacherRead.model_validate(teacher).model_dump(exclude={"subject_ids"})
    return TeacherRead(**data, subject_ids=ids)


@router.get("", response_model=list[TeacherRead])
async def list_teachers(db: DbSession, user: SchoolAccess):
    teachers = (await db.scalars(select(Teacher).where(Teacher.school_id == user.school_id).order_by(Teacher.full_name))).all()
    return [await teacher_read(db, item) for item in teachers]


@router.get('/{teacher_id}')
async def teacher_details(teacher_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    teacher = await teacher_or_404(db, teacher_id, user.school_id)
    data = (await teacher_read(db, teacher)).model_dump(mode='json')
    schedule = (await db.execute(select(TimetableSlot, AcademicSession.name, SchoolClass.name, Section.name, Subject.name)
        .join(AcademicSession, AcademicSession.id == TimetableSlot.academic_session_id).join(SchoolClass, SchoolClass.id == TimetableSlot.class_id)
        .outerjoin(Section, Section.id == TimetableSlot.section_id).join(Subject, Subject.id == TimetableSlot.subject_id)
        .where(TimetableSlot.school_id == user.school_id, TimetableSlot.teacher_id == teacher.id, AcademicSession.is_active.is_(True), AcademicSession.end_date >= date.today())
        .order_by(TimetableSlot.weekday, TimetableSlot.start_minute))).all()
    data.update(profile={key: ('********' + value[-4:] if key == 'aadhaar' and value and getattr(user, 'role', 'GLOBAL_ADMIN') not in {'GLOBAL_ADMIN', 'OFFICE_CLERK'} else value) for key, value in teacher.profile_data.items()}, schedule=[dict(id=str(slot.id), session_name=session, class_name=school_class, section_name=section,
        subject_name=subject, weekday=slot.weekday, period_number=slot.period_number, start_minute=slot.start_minute, end_minute=slot.end_minute) for slot, session, school_class, section, subject in schedule] if getattr(user, 'role', 'GLOBAL_ADMIN') != 'OFFICE_CLERK' else [])
    return data


@router.post("", response_model=TeacherRead, status_code=201)
async def add_teacher(payload: TeacherCreate, db: DbSession, user: SchoolAccess):
    school = await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    if getattr(user, 'role', 'GLOBAL_ADMIN') == 'OFFICE_CLERK' and (payload.assigned_class_id or payload.eligible_class_ids or payload.eligible_class_sections):
        raise HTTPException(403, 'Office clerks can create teacher information, not teaching assignments')
    await validate_links(payload, db, user.school_id)
    if payload.assigned_section_id and await db.scalar(select(Teacher.id).where(Teacher.school_id == user.school_id, Teacher.assigned_section_id == payload.assigned_section_id).limit(1)):
        raise HTTPException(409, 'A class teacher is already assigned to this section')
    data = payload.model_dump(exclude={"subject_ids", 'profile', 'eligible_class_ids', 'eligible_class_sections'})
    data['eligible_class_ids'] = [str(value) for value in (payload.eligible_class_ids if payload.eligible_class_ids is not None else (await db.scalars(select(SchoolClass.id).where(SchoolClass.school_id == user.school_id))).all())]
    if getattr(user, 'role', 'GLOBAL_ADMIN') == 'OFFICE_CLERK':
        data['eligible_class_ids'] = []
    data['profile_data'] = payload.profile.model_dump(mode='json') if payload.profile else {}
    if not data.get("employee_code"):
        existing = (await db.scalars(select(Teacher.employee_code).where(Teacher.school_id == user.school_id))).all()
        sequence = max([int(value.split('-')[-2]) for value in existing if len(value.split('-')) >= 5 and value.split('-')[-2].isdigit()] or [0]) + 1
        data["employee_code"] = make_human_id(school.school_code, "T", payload.profile.joining_date.year if payload.profile and payload.profile.joining_date else datetime.now().year, sequence)
    data['eligible_class_sections'] = [scope.model_dump(mode='json') for scope in payload.eligible_class_sections] if payload.eligible_class_sections is not None else await expanded_scopes(db, user.school_id, data['eligible_class_ids'])
    teacher = Teacher(school_id=user.school_id, **data)
    db.add(teacher)
    try:
        await db.flush()
        if payload.subject_ids:
            await db.execute(insert(teacher_subjects), [{"teacher_id": teacher.id, "subject_id": value} for value in set(payload.subject_ids)])
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'This teacher ID is already assigned') from exc
    await db.refresh(teacher)
    return await teacher_read(db, teacher)


@router.put("/{teacher_id}", response_model=TeacherRead)
async def edit_teacher(teacher_id: uuid.UUID, payload: TeacherCreate, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    teacher = await teacher_or_404(db, teacher_id, user.school_id)
    if getattr(user, 'role', 'GLOBAL_ADMIN') == 'OFFICE_CLERK':
        existing_subjects = set((await db.scalars(select(teacher_subjects.c.subject_id).where(teacher_subjects.c.teacher_id == teacher.id))).all())
        if set(payload.subject_ids) != existing_subjects or payload.assigned_class_id != teacher.assigned_class_id or payload.assigned_section_id != teacher.assigned_section_id or (payload.eligible_class_ids is not None and set(map(str, payload.eligible_class_ids)) != set(teacher.eligible_class_ids or [])) or (payload.employee_code is not None and payload.employee_code != teacher.employee_code):
            raise HTTPException(403, 'Office clerks cannot change teaching assignments or employee IDs')
    await validate_links(payload, db, user.school_id)
    if payload.assigned_section_id and await db.scalar(select(Teacher.id).where(Teacher.school_id == user.school_id, Teacher.id != teacher.id, Teacher.assigned_section_id == payload.assigned_section_id).limit(1)):
        raise HTTPException(409, 'A class teacher is already assigned to this section')
    assignment_changed = payload.assigned_class_id != teacher.assigned_class_id or payload.assigned_section_id != teacher.assigned_section_id
    if assignment_changed:
        active_first = select(TimetableSlot.id).join(AcademicSession, AcademicSession.id == TimetableSlot.academic_session_id).where(TimetableSlot.school_id == user.school_id, AcademicSession.is_active.is_(True), AcademicSession.end_date >= date.today(), TimetableSlot.period_number == 1)
        if teacher.assigned_class_id and await db.scalar(active_first.where(TimetableSlot.class_id == teacher.assigned_class_id, TimetableSlot.section_id == teacher.assigned_section_id).limit(1)):
            raise HTTPException(409, 'Use the class details shortcut to replace a class teacher after timetable generation')
        if payload.assigned_class_id and await db.scalar(active_first.where(TimetableSlot.class_id == payload.assigned_class_id, TimetableSlot.section_id == payload.assigned_section_id, TimetableSlot.teacher_id != teacher.id).limit(1)):
            raise HTTPException(409, 'Use the class details shortcut to update the first-period teaching assignment')
    scopes = [scope.model_dump(mode='json') for scope in payload.eligible_class_sections] if payload.eligible_class_sections is not None else teacher.eligible_class_sections
    if getattr(user, 'role', 'GLOBAL_ADMIN') == 'OFFICE_CLERK' and scopes != teacher.eligible_class_sections:
        raise HTTPException(403, 'Office clerks cannot change teaching eligibility')
    eligible = [str(value) for value in payload.eligible_class_ids] if payload.eligible_class_ids is not None else teacher.eligible_class_ids
    if payload.eligible_class_sections is None and payload.eligible_class_ids is not None:
        if scopes is None:
            scopes = await expanded_scopes(db, user.school_id, eligible)
        else:
            old_classes = {scope['class_id'] for scope in scopes}
            scopes = [scope for scope in scopes if scope['class_id'] in eligible] + await expanded_scopes(db, user.school_id, [value for value in eligible if value not in old_classes])
    scheduled = (await db.scalars(select(TimetableSlot).join(AcademicSession, AcademicSession.id == TimetableSlot.academic_session_id).where(TimetableSlot.school_id == user.school_id, TimetableSlot.teacher_id == teacher.id, AcademicSession.is_active.is_(True), AcademicSession.end_date >= date.today()))).all()
    if any(slot.subject_id not in payload.subject_ids or (eligible is not None and str(slot.class_id) not in eligible) for slot in scheduled):
        raise HTTPException(409, 'Reassign this teacher’s scheduled lessons before removing a teaching class or subject')
    if payload.assigned_class_id and eligible is not None and str(payload.assigned_class_id) not in eligible:
        raise HTTPException(400, 'The class-teacher assignment must be within eligible teaching classes')
    for key, value in payload.model_dump(exclude={"subject_ids", 'profile', 'eligible_class_ids', 'eligible_class_sections'}).items():
        if key == 'employee_code' and value is None:
            continue
        setattr(teacher, key, value)
    if scopes is not None and any(not any(str(scope['class_id']) == str(slot.class_id) and str(scope.get('section_id') or '') == str(slot.section_id or '') for scope in scopes) for slot in scheduled):
        raise HTTPException(409, 'Reassign scheduled lessons before removing a teaching section')
    teacher.eligible_class_sections = scopes
    teacher.eligible_class_ids = eligible
    if payload.profile is not None:
        teacher.profile_data = payload.profile.model_dump(mode='json')
    await db.execute(delete(teacher_subjects).where(teacher_subjects.c.teacher_id == teacher.id))
    if payload.subject_ids:
        await db.execute(insert(teacher_subjects), [{"teacher_id": teacher.id, "subject_id": value} for value in set(payload.subject_ids)])
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'This teacher ID is already assigned') from exc
    await db.refresh(teacher)
    return await teacher_read(db, teacher)


@router.delete("/{teacher_id}", status_code=204)
async def remove_teacher(teacher_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    from app.modules.uploads.models import UploadedDocument
    if await db.scalar(select(UploadedDocument.id).where(UploadedDocument.school_id == user.school_id, UploadedDocument.teacher_id == teacher_id).limit(1)):
        raise HTTPException(409, 'Remove uploaded documents before deleting this record')
    if await db.scalar(select(Certificate.id).where(Certificate.school_id==user.school_id,Certificate.teacher_id==teacher_id).limit(1)):
        raise HTTPException(409,'This teacher has issued certificates and cannot be permanently deleted')
    if await db.scalar(select(TeacherDocument.id).where(TeacherDocument.school_id == user.school_id, TeacherDocument.teacher_id == teacher_id).limit(1)):
        raise HTTPException(409, 'This teacher has issued documents and cannot be permanently deleted')
    await db.delete(await teacher_or_404(db, teacher_id, user.school_id))
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'This teacher has scheduled periods. Remove those timetable periods before deleting the teacher.') from exc
    return Response(status_code=204)


@router.put('/{teacher_id}/assignments', response_model=TeacherRead)
async def update_teaching_assignments(teacher_id: uuid.UUID, payload: dict, db: DbSession, user: SchoolAccess):
    allowed = {'subject_ids', 'eligible_class_sections', 'assigned_class_id', 'assigned_section_id'}
    if set(payload) - allowed:
        raise HTTPException(422, 'Only teaching assignment fields may be changed')
    teacher = await teacher_or_404(db, teacher_id, user.school_id)
    current = (await teacher_read(db, teacher)).model_dump()
    current.pop('id')
    current.update(payload)
    try:
        validated = TeacherCreate.model_validate(current)
    except ValueError as exc:
        raise HTTPException(422, 'Invalid teaching assignments') from exc
    return await edit_teacher(teacher_id, validated, db, user)
