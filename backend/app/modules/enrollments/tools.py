import uuid
import random
from typing import Literal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.core.deps import DbSession, SchoolAccess
from app.modules.admissions.models import Student, StudentStatus
from app.modules.enrollments.models import StudentEnrollment, PromotionAction, ClassMonitor
from app.modules.enrollments.router import validate_group, require_current_session
from app.modules.root.models import School

router = APIRouter(prefix='/school/enrollments', tags=['Current session student tools'])
class GroupRequest(BaseModel):
    academic_session_id: uuid.UUID
    class_id: uuid.UUID
    section_id: uuid.UUID | None = None
class RearrangeRequest(GroupRequest):
    order: Literal['ALPHABETICAL', 'RANDOM'] = 'ALPHABETICAL'
class MonitorRequest(GroupRequest):
    enrollment_id: uuid.UUID | None = None

async def check_group(payload, db, user, lock=False):
    if lock:
        await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    session = await validate_group(db, user.school_id, payload.academic_session_id, payload.class_id, payload.section_id)
    require_current_session(session)

def group_conditions(model, payload, school_id):
    return [model.school_id == school_id, model.academic_session_id == payload.academic_session_id, model.class_id == payload.class_id, model.section_id == payload.section_id]

@router.post('/rearrange-rolls')
async def rearrange_rolls(payload: RearrangeRequest, db: DbSession, user: SchoolAccess):
    try:
        await check_group(payload, db, user, lock=True)
        records = (await db.execute(select(StudentEnrollment, Student).join(Student, Student.id == StudentEnrollment.student_id).where(*group_conditions(StudentEnrollment, payload, user.school_id), Student.school_id == user.school_id).with_for_update())).all()
        if not records:
            raise HTTPException(400, 'No students in the selected group')
        if await db.scalar(select(PromotionAction.id).where(PromotionAction.school_id == user.school_id, PromotionAction.source_enrollment_id.in_([e.id for e, _ in records])).limit(1)):
            raise HTTPException(409, 'This group has processed rollover records; historical rolls cannot be changed')
        ordered = sorted(records, key=lambda item: (item[1].full_name.casefold(), str(item[1].id)))
        if payload.order == 'RANDOM':
            random.SystemRandom().shuffle(ordered)
        # Use temporary values above the current maximum to avoid unique-index collisions during swaps.
        maximum = max(e.roll_no for e, _ in ordered)
        for index, (enrollment, _) in enumerate(ordered, 1):
            enrollment.roll_no = maximum + index
        await db.flush()
        for index, (enrollment, _) in enumerate(ordered, 1):
            enrollment.roll_no = index
        await db.commit()
        return {'updated': len(ordered)}
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'Roll numbers were not changed. Reload the roster and retry.') from exc
    except Exception:
        await db.rollback()
        raise

@router.get('/monitor')
async def get_monitor(db: DbSession, user: SchoolAccess, academic_session_id: uuid.UUID, class_id: uuid.UUID, section_id: uuid.UUID | None = None):
    payload = GroupRequest(academic_session_id=academic_session_id, class_id=class_id, section_id=section_id)
    await check_group(payload, db, user)
    monitor = await db.scalar(select(ClassMonitor).where(*group_conditions(ClassMonitor, payload, user.school_id)))
    return {'enrollment_id': monitor.enrollment_id if monitor else None}

@router.post('/monitor')
async def assign_monitor(payload: MonitorRequest, db: DbSession, user: SchoolAccess):
    try:
        await check_group(payload, db, user, lock=True)
        monitor = await db.scalar(select(ClassMonitor).where(*group_conditions(ClassMonitor, payload, user.school_id)).with_for_update())
        if payload.enrollment_id:
            candidate = await db.scalar(select(StudentEnrollment).where(*group_conditions(StudentEnrollment, payload, user.school_id), StudentEnrollment.id == payload.enrollment_id, StudentEnrollment.status == StudentStatus.ACTIVE).with_for_update())
            processed = await db.scalar(select(PromotionAction.id).where(PromotionAction.school_id == user.school_id, PromotionAction.source_enrollment_id == payload.enrollment_id))
            if not candidate or processed:
                raise HTTPException(400, 'Choose an active, unprocessed student from this session, class and section')
            if monitor:
                monitor.enrollment_id = candidate.id
            else:
                db.add(ClassMonitor(school_id=user.school_id, **payload.model_dump()))
        elif monitor:
            await db.delete(monitor)
        await db.commit()
        return {'enrollment_id': payload.enrollment_id}
    except Exception:
        await db.rollback()
        raise
