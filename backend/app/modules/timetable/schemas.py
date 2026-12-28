import uuid
from datetime import time
from pydantic import BaseModel, Field, model_validator


class TeachingLoad(BaseModel):
    class_id: uuid.UUID
    section_id: uuid.UUID | None = None
    subject_id: uuid.UUID
    teacher_id: uuid.UUID
    periods_per_week: int = Field(ge=1, le=84)


class TimetableGenerate(BaseModel):
    academic_session_id: uuid.UUID
    weekdays: list[int] = Field(default=[0, 1, 2, 3, 4], min_length=1, max_length=7)
    periods_per_day: int = Field(ge=1, le=12)
    start_time: time
    period_duration: int = Field(ge=5, le=120)
    requirements: list[TeachingLoad] = Field(min_length=1, max_length=60)
    replace_existing: bool = False

    @model_validator(mode='after')
    def validate_schedule(self):
        if len(set(self.weekdays)) != len(self.weekdays) or any(day not in range(7) for day in self.weekdays):
            raise ValueError('Select distinct weekdays from Monday to Sunday')
        if self.start_time.second or self.start_time.microsecond or self.start_time.tzinfo:
            raise ValueError('Use a local school start time in hours and minutes')
        if self.start_time.hour * 60 + self.start_time.minute + self.periods_per_day * self.period_duration > 1439:
            raise ValueError('The school day must finish before midnight')
        keys = [(item.class_id, item.section_id, item.subject_id) for item in self.requirements]
        if len(keys) != len(set(keys)):
            raise ValueError('Add each subject only once per class and section')
        scopes = {(item.class_id, item.section_id) for item in self.requirements}
        if any(section is not None and (class_id, None) in scopes for class_id, section in scopes):
            raise ValueError('Choose either a whole-class timetable or individual sections for the same class')
        if sum(item.periods_per_week for item in self.requirements) > 200:
            raise ValueError('Generate up to 200 weekly periods at a time')
        return self
