import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator
from app.modules.users.profile_schemas import TeacherProfileFields


class TeachingScope(BaseModel):
    class_id: uuid.UUID
    section_id: uuid.UUID | None = None


class TeacherCreate(BaseModel):
    employee_code: str | None = Field(default=None, max_length=40)
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    subject_ids: list[uuid.UUID] = []
    assigned_class_id: uuid.UUID | None = None
    assigned_section_id: uuid.UUID | None = None
    eligible_class_ids: list[uuid.UUID] | None = None
    eligible_class_sections: list[TeachingScope] | None = None
    profile: TeacherProfileFields | None = None

    @model_validator(mode="after")
    def assignment_is_complete(self):
        if bool(self.assigned_class_id) != bool(self.assigned_section_id):
            raise ValueError("Class and section must be assigned together")
        return self


class TeacherRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    employee_code: str
    full_name: str
    email: EmailStr | None
    phone: str | None
    assigned_class_id: uuid.UUID | None
    assigned_section_id: uuid.UUID | None
    subject_ids: list[uuid.UUID] = []
    eligible_class_ids: list[uuid.UUID] | None = None
    eligible_class_sections: list[TeachingScope] | None = None
