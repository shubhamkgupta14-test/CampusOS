import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SessionCreate(BaseModel):
    name: str = Field(min_length=2, max_length=40)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def dates_in_order(self):
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class SessionRead(SessionCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    is_active: bool


class ClassCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class ClassRead(ClassCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID


class SectionCreate(BaseModel):
    class_id: uuid.UUID
    name: str = Field(min_length=1, max_length=40)


class SectionRead(SectionCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID


class SubjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    code: str = Field(min_length=1, max_length=30)


class SubjectRead(SubjectCreate):
    teacher_count: int = 0
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
