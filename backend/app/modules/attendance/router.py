import uuid
from datetime import date

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, select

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
    await db.execute(delete(StudentAttendance).where(
        StudentAttendance.school_id == user.school_id,
        StudentAttendance.academic_session_id == payload.academic_session_id,
        StudentAttendance.class_id == payload.class_id,
        StudentAttendance.section_id == payload.section_id,
        StudentAttendance.attendance_date == payload.attendance_date,
    ))
    db.add_all(StudentAttendance(school_id=user.school_id, academic_session_id=payload.academic_session_id, class_id=payload.class_id, section_id=payload.section_id, attendance_date=payload.attendance_date, **entry.model_dump()) for entry in payload.entries)
    await db.commit()
    return (await db.scalars(select(StudentAttendance).where(
        StudentAttendance.school_id == user.school_id, StudentAttendance.attendance_date == payload.attendance_date,
        StudentAttendance.academic_session_id == payload.academic_session_id, StudentAttendance.class_id == payload.class_id, StudentAttendance.section_id == payload.section_id,
    ))).all()
