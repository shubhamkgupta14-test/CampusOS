import uuid
import calendar
from datetime import date
from typing import Literal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from app.core.deps import DbSession, SchoolAccess
from app.modules.attendance.models import TeacherAttendance
from app.modules.users.models import Teacher
from app.modules.core_setup.models import SchoolClass, Section
from app.modules.events.models import SchoolEvent
from app.modules.root.models import School


router = APIRouter(prefix='/school/attendance/teachers', tags=['Teacher attendance'])


class Entry(BaseModel):
    teacher_id: uuid.UUID
    status: Literal['PRESENT','ABSENT','LATE','HALFDAY']


class TeacherSave(BaseModel):
    attendance_date: date
    reason: str | None = Field(default=None, max_length=500)
    entries: list[Entry] = Field(min_length=1)


async def roster(db, user):
    query = select(Teacher).where(Teacher.school_id == user.school_id)
    rows = (await db.scalars(query.order_by(Teacher.full_name))).all()
    return rows


@router.get('')
async def teacher_register(db: DbSession, user: SchoolAccess, month: date):
    teachers = await roster(db,user)
    rows = (await db.scalars(select(TeacherAttendance).where(TeacherAttendance.school_id == user.school_id, TeacherAttendance.teacher_id.in_([t.id for t in teachers]), TeacherAttendance.attendance_date.between(month.replace(day=1),month.replace(day=calendar.monthrange(month.year,month.month)[1]))))).all()
    classes=dict((await db.execute(select(SchoolClass.id,SchoolClass.name).where(SchoolClass.school_id==user.school_id))).all())
    sections=dict((await db.execute(select(Section.id,Section.name).where(Section.school_id==user.school_id))).all())
    return dict(teachers=[dict(id=str(t.id),full_name=t.full_name,employee_code=t.employee_code,class_id=str(t.assigned_class_id) if t.assigned_class_id else '',section_id=str(t.assigned_section_id) if t.assigned_section_id else '',class_name=classes.get(t.assigned_class_id,'-'),section_name=sections.get(t.assigned_section_id,'-')) for t in teachers], records=[dict(teacher_id=str(r.teacher_id),attendance_date=r.attendance_date,status=r.status) for r in rows])


@router.post('')
async def save_teacher_attendance(payload: TeacherSave, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    teachers = await roster(db,user)
    allowed_ids = {t.id for t in teachers}
    if len({e.teacher_id for e in payload.entries}) != len(payload.entries) or any(e.teacher_id not in allowed_ids for e in payload.entries):
        raise HTTPException(403,'You can only mark authorized teacher records')
    holiday = await db.scalar(select(SchoolEvent.id).where(SchoolEvent.school_id==user.school_id,SchoolEvent.is_holiday.is_(True),SchoolEvent.start_date<=payload.attendance_date,SchoolEvent.end_date>=payload.attendance_date).limit(1))
    if payload.attendance_date.weekday()==6 or holiday:
        raise HTTPException(409,'Attendance is closed on Sundays and holidays')
    from app.modules.audit.service import audit
    from collections import Counter
    previous = (await db.scalars(select(TeacherAttendance.status).where(TeacherAttendance.school_id==user.school_id,TeacherAttendance.attendance_date==payload.attendance_date,TeacherAttendance.teacher_id.in_([entry.teacher_id for entry in payload.entries])))).all()
    existing = {row.teacher_id: row for row in (await db.scalars(select(TeacherAttendance).where(TeacherAttendance.school_id == user.school_id, TeacherAttendance.attendance_date == payload.attendance_date, TeacherAttendance.teacher_id.in_(allowed_ids)))).all()}
    reason = (payload.reason or '').strip()
    if any(entry.teacher_id in existing and existing[entry.teacher_id].status != entry.status for entry in payload.entries) and len(reason) < 3:
        raise HTTPException(422, 'Provide a reason for updating recorded attendance')
    for entry in payload.entries:
        statement = insert(TeacherAttendance).values(id=uuid.uuid4(),school_id=user.school_id,attendance_date=payload.attendance_date,**entry.model_dump())
        await db.execute(statement.on_conflict_do_update(constraint='uq_teacher_attendance_date',set_={'status':entry.status, 'update_reason': reason if entry.teacher_id in existing and existing[entry.teacher_id].status != entry.status else existing[entry.teacher_id].update_reason if entry.teacher_id in existing else None}))
    counts=', '.join(f'{count} {status.title()}' for status,count in Counter(e.status for e in payload.entries).items())
    school=await db.get(School,user.school_id)
    audit(db,user,'Attendance','UPDATE',f'Marked teacher attendance on {payload.attendance_date} ({counts})' + (f'; reason: {reason}' if reason else ''),school.school_code, changes={'old':dict(Counter(previous)), 'new':dict(Counter(e.status for e in payload.entries))})
    await db.commit()
    return {'saved':len(payload.entries)}
