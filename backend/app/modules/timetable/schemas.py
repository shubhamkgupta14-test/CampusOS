import uuid
from datetime import time
from typing import Literal
from pydantic import BaseModel, Field, model_validator


class TeachingLoad(BaseModel):
    class_id: uuid.UUID
    section_id: uuid.UUID | None = None
    subject_id: uuid.UUID
    teacher_id: uuid.UUID | None = None
    periods_per_week: int = Field(ge=1, le=84)


class TimetableGenerate(BaseModel):
    academic_session_id: uuid.UUID
    weekdays: list[int] = Field(default=[0, 1, 2, 3, 4], min_length=1, max_length=7)
    periods_per_day: int = Field(ge=1, le=12)
    start_time: time
    period_duration: int = Field(ge=5, le=120)
    requirements: list[TeachingLoad] = Field(min_length=1, max_length=240)
    replace_existing: bool = False
    schedule_mode: Literal['WEEKLY', 'DAILY'] = 'WEEKLY'
    lunch_after_period: int | None = Field(default=None, ge=1)
    lunch_duration: int = Field(default=0, ge=0, le=120)

    @model_validator(mode='after')
    def validate_schedule(self):
        if len(set(self.weekdays)) != len(self.weekdays) or any(day not in range(7) for day in self.weekdays):
            raise ValueError('Select distinct weekdays from Monday to Sunday')
        if self.start_time.second or self.start_time.microsecond or self.start_time.tzinfo:
            raise ValueError('Use a local school start time in hours and minutes')
        if (self.lunch_after_period is None) != (self.lunch_duration == 0):
            raise ValueError('Choose both a lunch position and a positive lunch duration')
        if self.lunch_after_period is not None and self.lunch_after_period >= self.periods_per_day:
            raise ValueError('Lunch must fall between teaching periods')
        if self.start_time.hour * 60 + self.start_time.minute + self.periods_per_day * self.period_duration + self.lunch_duration > 1439:
            raise ValueError('The school day must finish before midnight')
        keys = [(item.class_id, item.section_id, item.subject_id) for item in self.requirements]
        if len(keys) != len(set(keys)):
            raise ValueError('Add each subject only once per class and section')
        scopes = {(item.class_id, item.section_id) for item in self.requirements}
        if any(section is not None and (class_id, None) in scopes for class_id, section in scopes):
            raise ValueError('Choose either a whole-class timetable or individual sections for the same class')
        if self.schedule_mode == 'DAILY' and any(item.periods_per_week % len(self.weekdays) for item in self.requirements):
            raise ValueError('Daily repeating loads must contain a whole number of periods per school day')
        units = sum(item.periods_per_week for item in self.requirements) / (len(self.weekdays) if self.schedule_mode == 'DAILY' else 1)
        if units > 600:
            raise ValueError('This teaching load exceeds the supported school-wide scheduling limit')
        return self


class CellCoordinate(BaseModel):
    academic_session_id: uuid.UUID
    class_id: uuid.UUID
    section_id: uuid.UUID | None = None
    weekday: int = Field(ge=0, le=6)
    period_number: int = Field(ge=1, le=12)


class CellUpdate(CellCoordinate):
    subject_id: uuid.UUID | None = None
    teacher_id: uuid.UUID | None = None

    @model_validator(mode='after')
    def complete_assignment(self):
        if bool(self.subject_id) != bool(self.teacher_id):
            raise ValueError('Choose both subject and teacher, or clear both to make this period free')
        return self


class CellSwap(CellCoordinate):
    subject_id: uuid.UUID
    teacher_id: uuid.UUID
    expected_teacher_id: uuid.UUID
    source_slot_id: uuid.UUID
    target_slot_id: uuid.UUID
