import uuid
import calendar
from datetime import date
from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from app.core.deps import DbSession, SchoolAccess
from app.modules.attendance.models import StudentAttendance
from app.modules.admissions.models import Student

router=APIRouter(prefix='/school/students',tags=['Student attendance history'])


@router.get('/{student_id}/attendance')
async def attendance_history(student_id: uuid.UUID, month: date, db: DbSession, user: SchoolAccess):
    if not await db.scalar(select(Student.id).where(Student.id==student_id,Student.school_id==user.school_id)):
        raise HTTPException(404,'Student not found')
    rows=(await db.scalars(select(StudentAttendance).where(StudentAttendance.school_id==user.school_id,StudentAttendance.student_id==student_id,StudentAttendance.attendance_date.between(month.replace(day=1),month.replace(day=calendar.monthrange(month.year,month.month)[1]))).order_by(StudentAttendance.attendance_date))).all()
    return [dict(date=r.attendance_date,status=r.status.value) for r in rows]
