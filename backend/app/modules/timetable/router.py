import uuid
from datetime import date
from typing import Annotated
from types import SimpleNamespace
from fastapi import APIRouter, HTTPException, Response, Query
from sqlalchemy import select, delete
from app.core.deps import DbSession, SchoolAccess
from app.modules.root.models import School, SchoolStatus
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject, ClassSubject
from app.modules.users.models import Teacher, teacher_subjects
from app.modules.users.eligibility import can_teach_class
from app.modules.timetable.models import TimetableSlot, TimetablePlan
from app.modules.timetable.schemas import TimetableGenerate, CellCoordinate, CellUpdate, CellSwap
from app.modules.timetable.swaps import slot_values, swap_proposal
from app.modules.timetable.service import generate_schedule, schedule_configuration, period_windows, conflicts, overlaps

router = APIRouter(prefix='/school/timetable', tags=['Office timetable'])
SLOT_FIELDS = ('class_id', 'section_id', 'subject_id', 'teacher_id', 'weekday', 'period_number', 'start_minute', 'end_minute')


async def active_session(db, school_id, session_id):
    school = await db.get(School, school_id)
    if not school or school.status != SchoolStatus.ACTIVE:
        raise HTTPException(403, 'School access is disabled')
    session = await db.scalar(select(AcademicSession).where(AcademicSession.id == session_id, AcademicSession.school_id == school_id))
    if not session:
        raise HTTPException(404, 'Academic session not found')
    if not session.is_active or session.end_date < date.today():
        raise HTTPException(409, 'Choose the current active, unexpired academic session')
    return session


@router.get('')
async def list_timetable(db: DbSession, user: SchoolAccess, academic_session_id: uuid.UUID):
    await active_session(db, user.school_id, academic_session_id)
    rows = (await db.execute(select(TimetableSlot, SchoolClass.name, Section.name, Subject.name, Teacher.full_name)
        .join(SchoolClass, SchoolClass.id == TimetableSlot.class_id).outerjoin(Section, Section.id == TimetableSlot.section_id)
        .join(Subject, Subject.id == TimetableSlot.subject_id).join(Teacher, Teacher.id == TimetableSlot.teacher_id)
        .where(TimetableSlot.school_id == user.school_id, TimetableSlot.academic_session_id == academic_session_id)
        .order_by(TimetableSlot.weekday, TimetableSlot.start_minute, SchoolClass.name))).all()
    return [dict(id=str(slot.id), **{key: str(getattr(slot, key)) if isinstance(getattr(slot, key), uuid.UUID) else getattr(slot, key) for key in SLOT_FIELDS},
        class_name=class_name, section_name=section_name, subject_name=subject_name, teacher_name=teacher_name) for slot, class_name, section_name, subject_name, teacher_name in rows]


@router.get('/plans')
async def list_plans(db: DbSession, user: SchoolAccess, academic_session_id: uuid.UUID):
    await active_session(db, user.school_id, academic_session_id)
    plans = (await db.scalars(select(TimetablePlan).where(TimetablePlan.school_id == user.school_id, TimetablePlan.academic_session_id == academic_session_id))).all()
    return [dict(class_id=str(plan.class_id), section_id=str(plan.section_id) if plan.section_id else None, **plan.configuration) for plan in plans]


@router.post('/generate', status_code=201)
async def generate(payload: TimetableGenerate, db: DbSession, user: SchoolAccess, whole_school: bool = False):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    await active_session(db, user.school_id, payload.academic_session_id)
    for model, attr in [(SchoolClass, 'class_id'), (Subject, 'subject_id'), (Teacher, 'teacher_id')]:
        ids = {getattr(item, attr) for item in payload.requirements if getattr(item, attr) is not None}
        found = set((await db.scalars(select(model.id).where(model.school_id == user.school_id, model.id.in_(ids)))).all())
        if found != ids:
            raise HTTPException(400, f'One or more {attr.replace("_id", "")} records are invalid')
    for item in payload.requirements:
        if item.section_id and not await db.scalar(select(Section.id).where(Section.school_id == user.school_id, Section.id == item.section_id, Section.class_id == item.class_id)):
            raise HTTPException(400, 'Section does not belong to the selected class')
        if item.teacher_id and not await db.scalar(select(teacher_subjects.c.teacher_id).where(teacher_subjects.c.teacher_id == item.teacher_id, teacher_subjects.c.subject_id == item.subject_id)):
            raise HTTPException(400, 'Assign the selected subject to this teacher before generating the timetable')
        if item.teacher_id and not can_teach_class(await db.get(Teacher, item.teacher_id), item.class_id, item.section_id):
            raise HTTPException(400, 'This teacher is not eligible to teach the selected class')
    scopes = {(item.class_id, item.section_id) for item in payload.requirements}
    assigned=set((await db.execute(select(ClassSubject.class_id,ClassSubject.subject_id).where(ClassSubject.school_id==user.school_id,ClassSubject.academic_session_id==payload.academic_session_id))).all())
    if any((item.class_id,item.subject_id) not in assigned for item in payload.requirements):
        raise HTTPException(409,'Assign subjects to each class for this session before generating its timetable')
    for class_id,section_id in scopes:
        configured={subject for cid,subject in assigned if cid==class_id}
        requested={item.subject_id for item in payload.requirements if item.class_id==class_id and item.section_id==section_id}
        if configured!=requested:
            raise HTTPException(409,'Include every assigned class subject in the teaching load')
    staff=(await db.scalars(select(Teacher).where(Teacher.school_id==user.school_id))).all()
    class_teachers={}
    for scope in scopes:
        matches=[t for t in staff if (t.assigned_class_id,t.assigned_section_id)==scope]
        if len(matches)!=1:
            raise HTTPException(409,'Assign exactly one class teacher to every class/section before generating')
        class_teachers[scope]=matches[0].id
    if whole_school:
        classes = (await db.scalars(select(SchoolClass.id).where(SchoolClass.school_id == user.school_id))).all()
        sections = (await db.scalars(select(Section).where(Section.school_id == user.school_id))).all()
        expected = {(class_id, section.id) for class_id in classes for section in sections if section.class_id == class_id}
        expected |= {(class_id, None) for class_id in classes if not any(section.class_id == class_id for section in sections)}
        if scopes != expected:
            raise HTTPException(400, 'Include a teaching load for every school class/section. Classes with sections must use their individual sections.')
    qualifications = (await db.execute(select(teacher_subjects.c.subject_id, Teacher).join(Teacher, Teacher.id == teacher_subjects.c.teacher_id).where(Teacher.school_id == user.school_id).order_by(Teacher.full_name, Teacher.id))).all()
    teacher_options = {}
    for item in payload.requirements:
        teacher_options[(item.subject_id, item.class_id, item.section_id)] = [teacher.id for subject_id, teacher in qualifications if subject_id == item.subject_id and can_teach_class(teacher, item.class_id, item.section_id)]
    for scope,teacher_id in class_teachers.items():
        available_first_periods=sum(item.periods_per_week for item in payload.requirements if (item.class_id,item.section_id)==scope and (not item.teacher_id or item.teacher_id==teacher_id) and teacher_id in teacher_options[(item.subject_id,item.class_id,item.section_id)])
        if available_first_periods<len(payload.weekdays):
            raise HTTPException(409,'Increase the class teacher subject load to cover the first period on every school day')
    existing = list((await db.scalars(select(TimetableSlot).where(TimetableSlot.school_id == user.school_id, TimetableSlot.academic_session_id == payload.academic_session_id))).all())
    replaced = [slot for slot in existing if whole_school or (slot.class_id, slot.section_id) in scopes]
    plans = (await db.scalars(select(TimetablePlan).where(TimetablePlan.school_id == user.school_id, TimetablePlan.academic_session_id == payload.academic_session_id))).all()
    plans_by_scope = {(plan.class_id, plan.section_id): plan for plan in plans}
    if (replaced or (whole_school and plans) or any(scope in plans_by_scope for scope in scopes)) and not payload.replace_existing:
        raise HTTPException(409, 'A timetable exists for these classes. Confirm replacement to generate again.')
    remaining = [] if whole_school else [slot for slot in existing if (slot.class_id, slot.section_id) not in scopes]
    try:
        slots = generate_schedule(payload, [{key: getattr(slot, key) for key in SLOT_FIELDS} for slot in remaining], teacher_options, class_teachers)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    if replaced:
        await db.execute(delete(TimetableSlot).where(TimetableSlot.school_id == user.school_id, TimetableSlot.id.in_([item.id for item in replaced])))
    db.add_all([TimetableSlot(school_id=user.school_id, academic_session_id=payload.academic_session_id, **slot) for slot in slots])
    config = schedule_configuration(payload)
    if whole_school:
        for plan in plans:
            if (plan.class_id, plan.section_id) not in scopes:
                await db.delete(plan)
    for class_id, section_id in scopes:
        plan = plans_by_scope.get((class_id, section_id))
        if plan:
            plan.configuration = config
        else:
            db.add(TimetablePlan(school_id=user.school_id, academic_session_id=payload.academic_session_id, class_id=class_id, section_id=section_id, configuration=config))
    await db.commit()
    return {'periods_created': len(slots), 'classes_updated': len(scopes)}


@router.post('/generate-school', status_code=201)
async def generate_school(payload: TimetableGenerate, db: DbSession, user: SchoolAccess):
    return await generate(payload, db, user, whole_school=True)


async def check_class_lesson(db,user,session_id,class_id,section_id,period,subject_id,teacher_id):
    if subject_id and not await db.scalar(select(ClassSubject.id).where(ClassSubject.school_id==user.school_id,ClassSubject.academic_session_id==session_id,ClassSubject.class_id==class_id,ClassSubject.subject_id==subject_id)):
        raise HTTPException(409,'Choose a subject assigned to this class and session')
    if period==1:
        teachers=(await db.scalars(select(Teacher.id).where(Teacher.school_id==user.school_id,Teacher.assigned_class_id==class_id,Teacher.assigned_section_id==section_id))).all()
        if len(teachers)!=1 or not subject_id or teacher_id!=teachers[0]:
            raise HTTPException(409,'The first period must be taught by this class teacher')

async def cell_context(payload, db, user):
    await active_session(db, user.school_id, payload.academic_session_id)
    plan = await db.scalar(select(TimetablePlan).where(TimetablePlan.school_id == user.school_id,
        TimetablePlan.academic_session_id == payload.academic_session_id, TimetablePlan.class_id == payload.class_id, TimetablePlan.section_id == payload.section_id))
    if not plan:
        raise HTTPException(404, 'Timetable plan not found')
    config = plan.configuration
    if payload.weekday not in config['weekdays'] or payload.period_number > config['periods_per_day']:
        raise HTTPException(400, 'This cell is outside the saved timetable')
    days = config['weekdays'] if config.get('schedule_mode') == 'DAILY' else [payload.weekday]
    window = period_windows(config)[payload.period_number - 1]
    rows = list((await db.scalars(select(TimetableSlot).where(TimetableSlot.school_id == user.school_id, TimetableSlot.academic_session_id == payload.academic_session_id))).all())
    edited = [row for row in rows if row.class_id == payload.class_id and row.section_id == payload.section_id and row.period_number == payload.period_number and row.weekday in days]
    remaining = [row for row in rows if row not in edited]
    return days, window, edited, remaining


@router.get('/available-teachers')
async def available_teachers(db: DbSession, user: SchoolAccess, academic_session_id: uuid.UUID, class_id: uuid.UUID,
    weekday: Annotated[int, Query(ge=0, le=6)], period_number: Annotated[int, Query(ge=1, le=12)], subject_id: uuid.UUID, section_id: uuid.UUID | None = None):
    payload = CellCoordinate(academic_session_id=academic_session_id, class_id=class_id, section_id=section_id, weekday=weekday, period_number=period_number)
    days, window, edited, remaining = await cell_context(payload, db, user)
    if not await db.scalar(select(Subject.id).where(Subject.id == subject_id, Subject.school_id == user.school_id)):
        raise HTTPException(404, 'Subject not found')
    await check_class_lesson(db,user,academic_session_id,class_id,section_id,2,subject_id,None)
    teachers = (await db.scalars(select(Teacher).where(Teacher.school_id == user.school_id).order_by(Teacher.full_name))).all()
    by_id = {teacher.id: teacher for teacher in teachers}
    qualifications = set((await db.execute(select(teacher_subjects.c.teacher_id, teacher_subjects.c.subject_id).join(Teacher, Teacher.id == teacher_subjects.c.teacher_id).where(Teacher.school_id == user.school_id))).all())
    plans = {(plan.class_id, plan.section_id): plan for plan in (await db.scalars(select(TimetablePlan).where(TimetablePlan.school_id == user.school_id, TimetablePlan.academic_session_id == academic_session_id))).all()}
    classes = dict((await db.execute(select(SchoolClass.id, SchoolClass.name).where(SchoolClass.school_id == user.school_id))).all())
    sections = dict((await db.execute(select(Section.id, Section.name).where(Section.school_id == user.school_id))).all())
    subjects = dict((await db.execute(select(Subject.id, Subject.name).where(Subject.school_id == user.school_id))).all())
    source = next((row for row in edited if row.weekday == weekday), None)
    current_teacher = source.teacher_id if source else None
    available, unavailable, table = [], [], []
    for teacher in teachers:
        probes = [dict(class_id=class_id, section_id=section_id, teacher_id=teacher.id, weekday=day, **window) for day in days]
        busy = any(conflicts(probe, {key: getattr(row, key) for key in SLOT_FIELDS}) for probe in probes for row in remaining)
        qualified = (teacher.id, subject_id) in qualifications and can_teach_class(teacher, class_id, section_id)
        is_class_teacher = period_number == 1 and (teacher.assigned_class_id, teacher.assigned_section_id) == (class_id, section_id)
        first_period_allowed = period_number != 1 or is_class_teacher
        # Always show the saved teacher, even when their eligibility has changed.
        # First-period edits also explain why the class teacher cannot teach a subject.
        if teacher.id != current_teacher and not (qualified and first_period_allowed) and not (period_number == 1 and is_class_teacher):
            continue
        assignable = qualified and first_period_allowed
        if assignable:
            (unavailable if busy else available).append(dict(id=str(teacher.id), name=teacher.full_name))
        assignments = [row for row in remaining if row.teacher_id == teacher.id and any(overlaps(slot_values(row), probe) for probe in probes)]
        can_swap, reason = False, ''
        if not first_period_allowed:
            reason = 'The first period must be taught by the assigned class teacher'
        elif not qualified:
            reason = 'This teacher is not qualified for the selected subject and class/section'
        if assignments and current_teacher != teacher.id and assignable:
            try:
                proposal=swap_proposal(SimpleNamespace(class_id=class_id, section_id=section_id, subject_id=subject_id, weekday=weekday), teacher.id, edited, remaining, by_id, qualifications, plans)
                for target,new_teacher,new_subject in proposal:
                    await check_class_lesson(db,user,academic_session_id,target.class_id,target.section_id,target.period_number,new_subject,new_teacher)
                can_swap = True
            except HTTPException as exc:
                reason = exc.detail
        table.append(dict(id=str(teacher.id), name=teacher.full_name, status='CURRENT' if current_teacher == teacher.id else 'INELIGIBLE' if not assignable else 'BUSY' if assignments else 'AVAILABLE',
            can_assign=assignable and not busy, can_swap=can_swap, reason=reason,
            assignments=[dict(id=str(row.id), class_name=classes.get(row.class_id, '-'), section_name=sections.get(row.section_id), subject_name=subjects.get(row.subject_id, '-'), weekday=row.weekday, start_minute=row.start_minute, end_minute=row.end_minute) for row in (edited if current_teacher == teacher.id else assignments) if row.teacher_id == teacher.id]))
    order = {'CURRENT': 0, 'AVAILABLE': 1, 'BUSY': 2, 'INELIGIBLE': 3}
    table.sort(key=lambda row: (order[row['status']], row['name']))
    return dict(available=available, unavailable=unavailable, teachers=table, current_teacher_id=str(current_teacher) if current_teacher else None, current_slot_id=str(source.id) if source else None, applies_to_days=days, **window)


@router.put('/cell/swap')
async def swap_cell(payload: CellSwap, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    days, _, edited, remaining = await cell_context(payload, db, user)
    source = next((row for row in edited if row.weekday == payload.weekday), None)
    if not source or source.id != payload.source_slot_id or source.teacher_id != payload.expected_teacher_id:
        raise HTTPException(409, 'The source lesson changed. Reopen the cell before swapping.')
    teachers = {teacher.id: teacher for teacher in (await db.scalars(select(Teacher).where(Teacher.school_id == user.school_id))).all()}
    qualifications = set((await db.execute(select(teacher_subjects.c.teacher_id, teacher_subjects.c.subject_id).join(Teacher, Teacher.id == teacher_subjects.c.teacher_id).where(Teacher.school_id == user.school_id))).all())
    plans = {(plan.class_id, plan.section_id): plan for plan in (await db.scalars(select(TimetablePlan).where(TimetablePlan.school_id == user.school_id, TimetablePlan.academic_session_id == payload.academic_session_id))).all()}
    changes = swap_proposal(payload, payload.teacher_id, edited, remaining, teachers, qualifications, plans)
    if not any(row.id == payload.target_slot_id and row.teacher_id == payload.teacher_id for row, _, _ in changes):
        raise HTTPException(409, 'The other lesson changed. Reopen the cell before swapping.')
    for row, teacher_id, subject_id in changes:
        await check_class_lesson(db,user,payload.academic_session_id,row.class_id,row.section_id,row.period_number,subject_id,teacher_id)
    for row, teacher_id, subject_id in changes:
        row.teacher_id, row.subject_id = teacher_id, subject_id
    await db.commit()
    return {'updated_days': days, 'lessons_updated': len(changes)}


@router.put('/cell')
async def update_cell(payload: CellUpdate, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    days, window, edited, remaining = await cell_context(payload, db, user)
    await check_class_lesson(db,user,payload.academic_session_id,payload.class_id,payload.section_id,payload.period_number,payload.subject_id,payload.teacher_id)
    if payload.subject_id:
        qualified = await db.scalar(select(Teacher).join(teacher_subjects, teacher_subjects.c.teacher_id == Teacher.id)
            .join(Subject, Subject.id == teacher_subjects.c.subject_id).where(Teacher.school_id == user.school_id, Subject.school_id == user.school_id,
                Teacher.id == payload.teacher_id, Subject.id == payload.subject_id))
        if not qualified or not can_teach_class(qualified, payload.class_id, payload.section_id):
            raise HTTPException(400, 'Select a teacher assigned to this subject in your school')
        probes = [dict(class_id=payload.class_id, section_id=payload.section_id, teacher_id=payload.teacher_id, subject_id=payload.subject_id, weekday=day, **window) for day in days]
        if any(conflicts(probe, {key: getattr(row, key) for key in SLOT_FIELDS}) for probe in probes for row in remaining):
            raise HTTPException(409, 'This teacher or class is already assigned during this period. Select an available teacher and try again.')
    else:
        probes = []
    if edited:
        await db.execute(delete(TimetableSlot).where(TimetableSlot.school_id == user.school_id, TimetableSlot.id.in_([row.id for row in edited])))
    db.add_all([TimetableSlot(school_id=user.school_id, academic_session_id=payload.academic_session_id, **probe) for probe in probes])
    await db.commit()
    return {'updated_days': days}


@router.delete('/{slot_id}', status_code=204)
async def delete_period(slot_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    slot = await db.scalar(select(TimetableSlot).where(TimetableSlot.id == slot_id, TimetableSlot.school_id == user.school_id))
    if not slot:
        raise HTTPException(404, 'Timetable period not found')
    payload = CellUpdate(academic_session_id=slot.academic_session_id, class_id=slot.class_id, section_id=slot.section_id, weekday=slot.weekday, period_number=slot.period_number)
    await update_cell(payload, db, user)
    return Response(status_code=204)
