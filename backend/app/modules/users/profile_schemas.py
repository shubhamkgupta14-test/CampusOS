from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class EmploymentHistory(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    school_name: str = Field(min_length=2, max_length=160)
    designation: str = Field(min_length=2, max_length=100)
    start_year: int = Field(ge=1900, le=2100)
    end_year: int | None = Field(default=None, ge=1900, le=2100)
    subjects: str = Field(default='', max_length=300)
    remarks: str = Field(default='', max_length=1000)

    @model_validator(mode='after')
    def chronological(self):
        if self.end_year is not None and self.end_year < self.start_year:
            raise ValueError('Experience end year cannot be before its start year')
        return self


class TeacherProfileFields(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    aadhaar: str = Field(default='', pattern=r'^(?:[0-9]{12})?$')
    dob: date | None = None
    gender: Literal['MALE', 'FEMALE', 'OTHER'] | None = None
    joining_date: date | None = None
    designation: str = Field(default='', max_length=100)
    employment_type: Literal['FULL_TIME', 'PART_TIME', 'CONTRACT'] | None = None
    qualifications: str = Field(default='', max_length=500)
    specialization: str = Field(default='', max_length=200)
    address: str = Field(default='', max_length=1000)
    blood_group: Literal['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'] | None = None
    emergency_contact_name: str = Field(default='', max_length=160)
    emergency_contact_phone: str = Field(default='', max_length=30)
    experience: list[EmploymentHistory] = Field(default_factory=list, max_length=30)
