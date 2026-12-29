import uuid
from datetime import date
from typing import Literal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from app.core.deps import DbSession, SchoolAccess
from app.modules.admissions.models import Student, StudentStatus
from app.modules.admissions.router import student_read
from app.modules.admissions.schemas import StudentRead
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section
from app.modules.enrollments.models import StudentEnrollment, PromotionAction
from app.modules.root.models import School

router = APIRouter(prefix='/school/enrollments', tags=['Student enrollments and promotion'])

class PromotionEntry(BaseModel):
    enrollment_id: uuid.UUID
    action: Literal['PROMOTE', 'DETAIN', 'PASS_OUT', 'SKIP']

class PromotionRequest(BaseModel):
    from_session_id: uuid.UUID
    from_class_id: uuid.UUID
    from_section_id: uuid.UUID | None = None
    to_session_id: uuid.UUID
    to_class_id: uuid.UUID | None = None
    to_section_id: uuid.UUID | None = None
    roll_mode: Literal['ALPHABETICAL', 'KEEP_EXISTING'] = 'ALPHABETICAL'
    entries: list[PromotionEntry] = Field(min_length=1, max_length=2000)

    @model_validator(mode='after')
    def distinct_entries(self):
        if len({e.enrollment_id for e in self.entries}) != len(self.entries):
            raise ValueError('Each enrollment must appear only once')
        return self

class RosterStudent(StudentRead):
    processed_action: str | None = None

async def tenant_record(db, model, item_id, school_id):
    item = await db.scalar(select(model).where(model.id == item_id, model.school_id == school_id))
    if not item:
        raise HTTPException(404, 'Session, class or section not found in this school')
    return item

async def validate_group(db, school_id, session_id, class_id, section_id):
    session = await tenant_record(db, AcademicSession, session_id, school_id)
    await tenant_record(db, SchoolClass, class_id, school_id)
    if section_id:
        section = await tenant_record(db, Section, section_id, school_id)
        if section.class_id != class_id:
            raise HTTPException(400, 'Section does not belong to the selected class')
    return session

def require_current_session(session):
    if not session.is_active or session.end_date < date.today():
        raise HTTPException(400, 'Choose the current active, unexpired session')

@router.get('/roster', response_model=list[RosterStudent])
async def roster(db: DbSession, user: SchoolAccess, session_id: uuid.UUID, class_id: uuid.UUID, section_id: uuid.UUID | None = None):
    session = await validate_group(db, user.school_id, session_id, class_id, section_id)
    require_current_session(session)
    query = select(Student, StudentEnrollment).join(StudentEnrollment, StudentEnrollment.student_id == Student.id).where(Student.school_id == user.school_id, StudentEnrollment.school_id == user.school_id, StudentEnrollment.academic_session_id == session_id, StudentEnrollment.class_id == class_id, StudentEnrollment.section_id == section_id, StudentEnrollment.status == StudentStatus.ACTIVE).order_by(func.lower(Student.full_name), Student.id)
    processed = dict((await db.execute(select(PromotionAction.source_enrollment_id, PromotionAction.action).where(PromotionAction.school_id == user.school_id))).all())
    return [RosterStudent(**student_read(student, enrollment).model_dump(), processed_action=processed.get(enrollment.id)) for student, enrollment in (await db.execute(query)).all()]

async def apply_promotion(payload: PromotionRequest, db: DbSession, user: SchoolAccess):
    # The same school lock is used by admission enrollment and student edits.
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    source_session = await validate_group(db, user.school_id, payload.from_session_id, payload.from_class_id, payload.from_section_id)
    require_current_session(source_session)
    target_session = await tenant_record(db, AcademicSession, payload.to_session_id, user.school_id)
    if target_session.id == source_session.id or target_session.start_date <= source_session.start_date:
        raise HTTPException(400, 'Choose a newer destination session')
    if target_session.end_date < date.today():
        raise HTTPException(400, 'Destination session has expired')
    if any(e.action == 'PROMOTE' for e in payload.entries):
        if not payload.to_class_id:
            raise HTTPException(400, 'Choose a destination class for promoted students')
        await validate_group(db, user.school_id, payload.to_session_id, payload.to_class_id, payload.to_section_id)
        if payload.to_class_id == payload.from_class_id:
            raise HTTPException(400, 'Choose a different class for promotion, or use Detain')
    ids = [e.enrollment_id for e in payload.entries]
    records = (await db.execute(select(StudentEnrollment, Student).join(Student, Student.id == StudentEnrollment.student_id).where(StudentEnrollment.id.in_(ids), StudentEnrollment.school_id == user.school_id, Student.school_id == user.school_id, StudentEnrollment.academic_session_id == payload.from_session_id, StudentEnrollment.class_id == payload.from_class_id, StudentEnrollment.section_id == payload.from_section_id, StudentEnrollment.status == StudentStatus.ACTIVE).with_for_update())).all()
    if len(records) != len(ids):
        raise HTTPException(400, 'Roster changed or contains an enrollment outside the selected source group; reload it')
    actions = {e.enrollment_id: e.action for e in payload.entries}
    selected = [(enrollment, student) for enrollment, student in records if actions[enrollment.id] != 'SKIP']
    if not selected:
        raise HTTPException(400, 'Choose at least one student action other than Skip')
    selected_ids = [e.id for e, _ in selected]
    if await db.scalar(select(PromotionAction.id).where(PromotionAction.school_id == user.school_id, PromotionAction.source_enrollment_id.in_(selected_ids)).limit(1)):
        raise HTTPException(409, 'One or more source enrollments were already processed; reload the roster')
    moving_ids = [e.student_id for e, _ in selected if actions[e.id] in {'PROMOTE', 'DETAIN'}]
    if moving_ids and await db.scalar(select(StudentEnrollment.id).where(StudentEnrollment.school_id == user.school_id, StudentEnrollment.academic_session_id == payload.to_session_id, StudentEnrollment.student_id.in_(moving_ids)).limit(1)):
        raise HTTPException(409, 'A selected student already has an enrollment in the destination session')
    batch_id = uuid.uuid4()
    maxima = {}
    results = []
    for enrollment, student in sorted(selected, key=lambda pair: (pair[1].full_name.casefold(), str(pair[1].id))):
        action = actions[enrollment.id]
        target = None
        if action in {'PROMOTE', 'DETAIN'}:
            class_id = payload.to_class_id if action == 'PROMOTE' else enrollment.class_id
            section_id = payload.to_section_id if action == 'PROMOTE' else enrollment.section_id
            key = (class_id, section_id)
            if payload.roll_mode == 'ALPHABETICAL':
                if key not in maxima:
                    maxima[key] = await db.scalar(select(func.max(StudentEnrollment.roll_no)).where(StudentEnrollment.school_id == user.school_id, StudentEnrollment.academic_session_id == payload.to_session_id, StudentEnrollment.class_id == class_id, StudentEnrollment.section_id == section_id)) or 0
                maxima[key] += 1
                roll = maxima[key]
            else:
                roll = enrollment.roll_no
            target = StudentEnrollment(school_id=user.school_id, student_id=student.id, academic_session_id=payload.to_session_id, class_id=class_id, section_id=section_id, roll_no=roll, status=StudentStatus.ACTIVE)
            db.add(target)
            await db.flush()
        db.add(PromotionAction(school_id=user.school_id, batch_id=batch_id, source_enrollment_id=enrollment.id, to_session_id=payload.to_session_id, target_enrollment_id=target.id if target else None, action=action))
        results.append(dict(student_id=student.id, action=action, enrollment_id=target.id if target else None, roll_no=target.roll_no if target else None))
    await db.commit()
    return dict(batch_id=batch_id, processed=len(results), skipped=len(payload.entries) - len(results), results=results)

@router.post('/promote')
async def promote(payload: PromotionRequest, db: DbSession, user: SchoolAccess):
    try:
        return await apply_promotion(payload, db, user)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'Rollover was not saved: duplicate destination enrollment or roll number. Choose alphabetical rolls or review the destination roster.') from exc
    except Exception:
        await db.rollback()
        raise
