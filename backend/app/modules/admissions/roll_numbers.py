import uuid
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.modules.enrollments.models import StudentEnrollment
from app.modules.admissions.schemas import StudentCreate

async def ensure_unique_roll(db: AsyncSession, school_id: uuid.UUID, payload: StudentCreate, exclude_id: uuid.UUID | None = None):
    conditions = [StudentEnrollment.school_id == school_id, StudentEnrollment.academic_session_id == payload.academic_session_id, StudentEnrollment.class_id == payload.class_id, StudentEnrollment.section_id == payload.section_id]
    if exclude_id:
        conditions.append(StudentEnrollment.student_id != exclude_id)
    conflict = await db.scalar(select(StudentEnrollment.id).where(*conditions, StudentEnrollment.roll_no == payload.roll_no))
    if conflict:
        suggestion = (await db.scalar(select(func.max(StudentEnrollment.roll_no)).where(*conditions)) or 0) + 1
        raise HTTPException(409, f'Roll number is already assigned in this session, class and section. Next available: {suggestion}')
