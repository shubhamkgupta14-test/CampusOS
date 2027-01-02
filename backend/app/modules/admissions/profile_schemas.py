import uuid
from decimal import Decimal
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field, ConfigDict, model_validator
from app.modules.admissions.models import Gender
from app.modules.admissions.schemas import StudentCreate

Aadhaar = Annotated[str, Field(pattern=r'^[0-9]{12}$')]
Name = Annotated[str, Field(min_length=2, max_length=160)]
Phone = Annotated[str, Field(pattern=r'^\+?[0-9 ()-]{7,20}$')]


class PreviousSchool(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    school_name: str = Field(min_length=2, max_length=160)
    address: str | None = Field(default=None, max_length=1000)
    class_name: str | None = Field(default=None, max_length=80)
    start_year: int | None = Field(default=None, ge=1900, le=2100)
    end_year: int | None = Field(default=None, ge=1900, le=2100)
    marks: str | None = Field(default=None, max_length=160)

    @model_validator(mode='after')
    def chronological(self):
        if self.start_year is not None and self.end_year is not None and self.end_year < self.start_year:
            raise ValueError('Previous school end year cannot be before its start year')
        return self


class StudentProfileFields(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    aadhaar: Aadhaar | None = None
    father_name: Name | None = None
    father_aadhaar: Aadhaar | None = None
    mother_name: Name | None = None
    mother_aadhaar: Aadhaar | None = None
    address: str | None = Field(default=None, max_length=1000)
    blood_group: Literal['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'] | None = None
    emergency_contact_name: Name | None = None
    emergency_contact_phone: Phone | None = None
    previous_school_name: str | None = Field(default=None, max_length=160)
    previous_school_address: str | None = Field(default=None, max_length=1000)
    previous_class: str | None = Field(default=None, max_length=80)
    previous_marks: str | None = Field(default=None, max_length=160)
    previous_schools: list[PreviousSchool] | None = Field(default=None, max_length=30)

    @model_validator(mode='after')
    def distinct_supplied_aadhaar(self):
        values = [value for value in [self.aadhaar, self.father_aadhaar, self.mother_aadhaar] if value]
        if len(values) != len(set(values)):
            raise ValueError('Student, father and mother must have different Aadhaar numbers')
        return self


class EnrollmentProfile(StudentProfileFields):
    aadhaar: Aadhaar
    father_name: Name
    father_aadhaar: Aadhaar
    mother_name: Name
    mother_aadhaar: Aadhaar | None = None
    emergency_contact_name: Name
    emergency_contact_phone: Phone

class EnrollmentRequest(StudentCreate):
    profile: EnrollmentProfile


class StudentProfileUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    full_name: Name
    gender: Gender | None = None
    dob: date | None = None
    guardian_name: Name
    guardian_phone: str = Field(min_length=5, max_length=30)
    profile: StudentProfileFields


class ResultInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    enrollment_id: uuid.UUID
    subject_id: uuid.UUID
    assessment_name: str = Field(min_length=2, max_length=80)
    marks_obtained: Decimal = Field(ge=0, max_digits=7, decimal_places=2, allow_inf_nan=False)
    maximum_marks: Decimal = Field(gt=0, max_digits=7, decimal_places=2, allow_inf_nan=False)
    remarks: str = Field(default='', max_length=1000)

    @model_validator(mode='after')
    def valid_marks(self):
        if self.marks_obtained > self.maximum_marks:
            raise ValueError('Marks obtained cannot exceed maximum marks')
        return self


class AcademicRemarks(BaseModel):
    remarks: str = Field(max_length=1000)


class AssessmentRow(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    subject_id: uuid.UUID
    maximum_marks: Decimal = Field(gt=0, max_digits=7, decimal_places=2, allow_inf_nan=False)
    marks_obtained: Decimal = Field(ge=0, max_digits=7, decimal_places=2, allow_inf_nan=False)
    remarks: str = Field(default='', max_length=1000)

    @model_validator(mode='after')
    def valid_marks(self):
        if self.marks_obtained > self.maximum_marks:
            raise ValueError('Marks obtained cannot exceed maximum marks')
        return self


class AssessmentInput(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    enrollment_id: uuid.UUID
    assessment_name: str = Field(min_length=2, max_length=80)
    results: list[AssessmentRow] = Field(min_length=1, max_length=100)

    @model_validator(mode='after')
    def distinct_subjects(self):
        if len({row.subject_id for row in self.results}) != len(self.results):
            raise ValueError('Enter each subject once')
        return self
