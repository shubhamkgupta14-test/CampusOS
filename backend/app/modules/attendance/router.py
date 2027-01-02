import uuid
from datetime import date

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from app.modules.root.models import School

from app.core.deps import DbSession, SchoolAccess
from app.modules.events.models import SchoolEvent
from app.modules.enrollments.models import StudentEnrollment
from app.modules.attendance.models import StudentAttendance
from app.modules.attendance.schemas import AttendanceRead, AttendanceSave

router = APIRouter(prefix="/school/attendance", tags=["Attendance"])


@router.get('/month', response_model=list[AttendanceRead])
async def month_register(db: DbSession, user: SchoolAccess, academic_session_id: uuid.UUID, class_id: uuid.UUID, month: date, section_id: uuid.UUID | None = None):
    import calendar
    first = month.replace(day=1)
    last = month.replace(day=calendar.monthrange(month.year, month.month)[1])
    return (await db.scalars(select(StudentAttendance).where(StudentAttendance.school_id == user.school_id,
        StudentAttendance.academic_session_id == academic_session_id, StudentAttendance.class_id == class_id,
        StudentAttendance.section_id == section_id, StudentAttendance.attendance_date >= first, StudentAttendance.attendance_date <= last))).all()


@router.get("", response_model=list[AttendanceRead])
async def list_attendance(
    db: DbSession,
    user: SchoolAccess,
    academic_session_id: uuid.UUID,
    class_id: uuid.UUID,
    attendance_date: date,
    section_id: uuid.UUID | None = None,
):
    return (await db.scalars(select(StudentAttendance).where(
        StudentAttendance.school_id == user.school_id,
        StudentAttendance.academic_session_id == academic_session_id,
        StudentAttendance.class_id == class_id,
        StudentAttendance.section_id == section_id,
        StudentAttendance.attendance_date == attendance_date,
    ))).all()


@router.post("", response_model=list[AttendanceRead])
async def save_attendance(payload: AttendanceSave, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    if len({entry.student_id for entry in payload.entries}) != len(payload.entries):
        raise HTTPException(400, 'Duplicate student attendance entries')
    holiday = await db.scalar(select(SchoolEvent.id).where(SchoolEvent.school_id == user.school_id, SchoolEvent.is_holiday.is_(True), SchoolEvent.start_date <= payload.attendance_date, SchoolEvent.end_date >= payload.attendance_date).limit(1))
    if payload.attendance_date.weekday() == 6 or holiday:
        raise HTTPException(409, 'Attendance cannot be marked on a Sunday or school holiday')
    student_ids = [entry.student_id for entry in payload.entries]
    valid_ids = set((await db.scalars(select(StudentEnrollment.student_id).where(
        StudentEnrollment.school_id == user.school_id, StudentEnrollment.student_id.in_(student_ids), StudentEnrollment.academic_session_id == payload.academic_session_id,
        StudentEnrollment.class_id == payload.class_id, StudentEnrollment.section_id == payload.section_id,
    ))).all())
    if valid_ids != set(student_ids):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "One or more students are not in the selected class and section")
    from collections import Counter
    previous = (await db.scalars(select(StudentAttendance.status).where(StudentAttendance.school_id==user.school_id,StudentAttendance.academic_session_id==payload.academic_session_id,StudentAttendance.class_id==payload.class_id,StudentAttendance.section_id==payload.section_id,StudentAttendance.attendance_date==payload.attendance_date))).all()
    db.info['audit_attendance_previous']={(user.school_id,payload.class_id,payload.section_id,payload.attendance_date):dict(Counter(previous))}
    existing = {row.student_id: row for row in (await db.scalars(select(StudentAttendance).where(StudentAttendance.school_id == user.school_id, StudentAttendance.attendance_date == payload.attendance_date, StudentAttendance.student_id.in_(student_ids)))).all()}
    changed = [entry for entry in payload.entries if entry.student_id in existing and (existing[entry.student_id].status != entry.status or ('remarks' in entry.model_fields_set and existing[entry.student_id].remarks != entry.remarks))]
    reason = (payload.reason or '').strip()
    if changed and len(reason) < 3:
        raise HTTPException(422, 'Provide a reason for updating recorded attendance')
    db.info['audit_attendance_reason'] = reason if changed else ''
    for entry in payload.entries:
        row = existing.get(entry.student_id)
        if row:
            if row.academic_session_id != payload.academic_session_id or row.class_id != payload.class_id or row.section_id != payload.section_id:
                raise HTTPException(409, 'Attendance already exists for a different placement on this date')
            if entry in changed:
                row.status, row.update_reason = entry.status, reason
                if 'remarks' in entry.model_fields_set:
                    row.remarks = entry.remarks
        else:
            db.add(StudentAttendance(school_id=user.school_id, academic_session_id=payload.academic_session_id, class_id=payload.class_id, section_id=payload.section_id, attendance_date=payload.attendance_date, **entry.model_dump()))
    await db.commit()
    return (await db.scalars(select(StudentAttendance).where(
        StudentAttendance.school_id == user.school_id, StudentAttendance.attendance_date == payload.attendance_date,
        StudentAttendance.academic_session_id == payload.academic_session_id, StudentAttendance.class_id == payload.class_id, StudentAttendance.section_id == payload.section_id,
    ))).all()
