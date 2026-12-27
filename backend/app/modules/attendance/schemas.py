import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict

from app.modules.attendance.models import AttendanceStatus


class AttendanceEntry(BaseModel):
    student_id: uuid.UUID
    status: AttendanceStatus
    remarks: str | None = None


class AttendanceSave(BaseModel):
    academic_session_id: uuid.UUID
    class_id: uuid.UUID
    section_id: uuid.UUID | None = None
    attendance_date: date
    entries: list[AttendanceEntry]


class AttendanceRead(AttendanceEntry):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    academic_session_id: uuid.UUID
    class_id: uuid.UUID
    section_id: uuid.UUID | None
    attendance_date: date
