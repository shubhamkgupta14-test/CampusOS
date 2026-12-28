import uuid
from datetime import date
from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import select, delete
from app.core.deps import DbSession, SchoolAdmin
from app.modules.root.models import School
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject
from app.modules.users.models import Teacher, teacher_subjects
from app.modules.timetable.models import TimetableSlot, TimetablePlan
from app.modules.timetable.schemas import TimetableGenerate
from app.modules.timetable.service import generate_schedule

router = APIRouter(prefix='/school/timetable', tags=['Office timetable'])
SLOT_FIELDS = ('class_id', 'section_id', 'subject_id', 'teacher_id', 'weekday', 'period_number', 'start_minute', 'end_minute')


async def active_session(db, school_id, session_id):
    session = await db.scalar(select(AcademicSession).where(AcademicSession.id == session_id, AcademicSession.school_id == school_id))
    if not session:
        raise HTTPException(404, 'Academic session not found')
    if not session.is_active or session.end_date < date.today():
        raise HTTPException(409, 'Choose the current active, unexpired academic session')
    return session


@router.get('')
async def list_timetable(db: DbSession, user: SchoolAdmin, academic_session_id: uuid.UUID):
    await active_session(db, user.school_id, academic_session_id)
    rows = (await db.execute(select(TimetableSlot, SchoolClass.name, Section.name, Subject.name, Teacher.full_name)
        .join(SchoolClass, SchoolClass.id == TimetableSlot.class_id).outerjoin(Section, Section.id == TimetableSlot.section_id)
        .join(Subject, Subject.id == TimetableSlot.subject_id).join(Teacher, Teacher.id == TimetableSlot.teacher_id)
        .where(TimetableSlot.school_id == user.school_id, TimetableSlot.academic_session_id == academic_session_id)
        .order_by(TimetableSlot.weekday, TimetableSlot.start_minute, SchoolClass.name))).all()
    return [dict(id=str(slot.id), **{key: str(getattr(slot, key)) if isinstance(getattr(slot, key), uuid.UUID) else getattr(slot, key) for key in SLOT_FIELDS},
        class_name=class_name, section_name=section_name, subject_name=subject_name, teacher_name=teacher_name) for slot, class_name, section_name, subject_name, teacher_name in rows]


@router.get('/plans')
async def list_plans(db: DbSession, user: SchoolAdmin, academic_session_id: uuid.UUID):
    await active_session(db, user.school_id, academic_session_id)
    plans = (await db.scalars(select(TimetablePlan).where(TimetablePlan.school_id == user.school_id, TimetablePlan.academic_session_id == academic_session_id))).all()
    return [dict(class_id=str(plan.class_id), section_id=str(plan.section_id) if plan.section_id else None, **plan.configuration) for plan in plans]


@router.post('/generate', status_code=201)
async def generate(payload: TimetableGenerate, db: DbSession, user: SchoolAdmin):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    await active_session(db, user.school_id, payload.academic_session_id)
    for model, attr in [(SchoolClass, 'class_id'), (Subject, 'subject_id'), (Teacher, 'teacher_id')]:
        ids = {getattr(item, attr) for item in payload.requirements}
        found = set((await db.scalars(select(model.id).where(model.school_id == user.school_id, model.id.in_(ids)))).all())
        if found != ids:
            raise HTTPException(400, f'One or more {attr.replace("_id", "")} records are invalid')
    for item in payload.requirements:
        if item.section_id and not await db.scalar(select(Section.id).where(Section.school_id == user.school_id, Section.id == item.section_id, Section.class_id == item.class_id)):
            raise HTTPException(400, 'Section does not belong to the selected class')
        if not await db.scalar(select(teacher_subjects.c.teacher_id).where(teacher_subjects.c.teacher_id == item.teacher_id, teacher_subjects.c.subject_id == item.subject_id)):
            raise HTTPException(400, 'Assign the selected subject to this teacher before generating the timetable')
    scopes = {(item.class_id, item.section_id) for item in payload.requirements}
    existing = list((await db.scalars(select(TimetableSlot).where(TimetableSlot.school_id == user.school_id, TimetableSlot.academic_session_id == payload.academic_session_id))).all())
    replaced = [slot for slot in existing if (slot.class_id, slot.section_id) in scopes]
    plans = (await db.scalars(select(TimetablePlan).where(TimetablePlan.school_id == user.school_id, TimetablePlan.academic_session_id == payload.academic_session_id))).all()
    plans_by_scope = {(plan.class_id, plan.section_id): plan for plan in plans}
    if (replaced or any(scope in plans_by_scope for scope in scopes)) and not payload.replace_existing:
        raise HTTPException(409, 'A timetable exists for these classes. Confirm replacement to generate again.')
    remaining = [slot for slot in existing if (slot.class_id, slot.section_id) not in scopes]
    try:
        slots = generate_schedule(payload, [{key: getattr(slot, key) for key in SLOT_FIELDS} for slot in remaining])
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    if replaced:
        await db.execute(delete(TimetableSlot).where(TimetableSlot.school_id == user.school_id, TimetableSlot.id.in_([item.id for item in replaced])))
    db.add_all([TimetableSlot(school_id=user.school_id, academic_session_id=payload.academic_session_id, **slot) for slot in slots])
    config = dict(weekdays=sorted(payload.weekdays), periods_per_day=payload.periods_per_day, start_minute=payload.start_time.hour * 60 + payload.start_time.minute, period_duration=payload.period_duration)
    for class_id, section_id in scopes:
        plan = plans_by_scope.get((class_id, section_id))
        if plan:
            plan.configuration = config
        else:
            db.add(TimetablePlan(school_id=user.school_id, academic_session_id=payload.academic_session_id, class_id=class_id, section_id=section_id, configuration=config))
    await db.commit()
    return {'periods_created': len(slots), 'classes_updated': len(scopes)}


@router.delete('/{slot_id}', status_code=204)
async def delete_period(slot_id: uuid.UUID, db: DbSession, user: SchoolAdmin):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    slot = await db.scalar(select(TimetableSlot).where(TimetableSlot.id == slot_id, TimetableSlot.school_id == user.school_id))
    if not slot:
        raise HTTPException(404, 'Timetable period not found')
    await active_session(db, user.school_id, slot.academic_session_id)
    await db.delete(slot)
    await db.commit()
    return Response(status_code=204)
