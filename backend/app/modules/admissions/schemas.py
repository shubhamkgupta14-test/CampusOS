import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.modules.admissions.models import Gender, StudentStatus


class StudentCreate(BaseModel):
    enrollment_id: uuid.UUID | None = None
    admission_no: str | None = Field(default=None, max_length=40)
    full_name: str = Field(min_length=2, max_length=160)
    gender: Gender | None = None
    dob: date | None = None
    guardian_name: str = Field(min_length=2, max_length=160)
    guardian_phone: str = Field(min_length=5, max_length=30)
    academic_session_id: uuid.UUID
    class_id: uuid.UUID
    section_id: uuid.UUID | None = None
    roll_no: int = Field(ge=1)
    status: StudentStatus = StudentStatus.ACTIVE


class StudentRead(StudentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    admission_id: uuid.UUID | None = None
    promotion_action: str | None = None
    display_status: str = 'SKIP'
