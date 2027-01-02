from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Text = Annotated[str, Field(max_length=160)]
Phone = Annotated[str, Field(pattern=r"^(?:\+?[0-9 ()-]{7,30})?$")]
Reference = Annotated[str, Field(min_length=1, max_length=40)]


class ImportRow(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("*", mode="before")
    @classmethod
    def reject_formula_text(cls, value):
        if isinstance(value, str) and "\x00" in value:
            raise ValueError("Remove null characters from the value")
        if isinstance(value, str) and value.lstrip().startswith("="):
            raise ValueError("Use a value, not a spreadsheet formula")
        return value

    @field_validator("mobile", "guardian_mobile", "emergency_phone", check_fields=False)
    @classmethod
    def phone_digits(cls, value):
        if value and sum(character.isdigit() for character in value) < 7:
            raise ValueError("Phone must contain at least seven digits")
        return value

    @field_validator("birth_date", check_fields=False, mode="before")
    @classmethod
    def exact_date(cls, value):
        if not value:
            return None
        if not isinstance(value, str) or len(value) != 10:
            raise ValueError("Use YYYY-MM-DD")
        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Use a valid YYYY-MM-DD date") from exc
        if parsed > date.today():
            raise ValueError("Birth date cannot be in the future")
        return parsed


class ClassRow(ImportRow):
    title: str = Field(min_length=1, max_length=80)
    division: str = Field(default="", max_length=40)
    room_label: str = Field(default="", max_length=80)
    seat_limit: int | None = Field(default=None, ge=1, le=1000)

    @field_validator("seat_limit", mode="before")
    @classmethod
    def optional_limit(cls, value):
        return None if value is None or value == "" else value


class SubjectRow(ImportRow):
    code: str = Field(min_length=1, max_length=30)
    title: str = Field(min_length=2, max_length=100)
    category: Literal["CORE", "ELECTIVE", "ACTIVITY"] = "CORE"
    class_titles: str = Field(default="", max_length=2000)

    @field_validator("category", mode="before")
    @classmethod
    def default_category(cls, value):
        return value.upper() if value else "CORE"


class TeacherRow(ImportRow):
    staff_reference: Reference
    display_name: str = Field(min_length=2, max_length=160)
    mobile: Phone = ""
    email_address: EmailStr | None = None
    birth_date: date | None = None
    qualifications: str = Field(default="", max_length=500)
    job_title: str = Field(default="", max_length=100)
    subject_reference: str = Field(default="", max_length=30)
    residential_address: str = Field(default="", max_length=1000)
    emergency_name: Text = ""
    emergency_phone: Phone = ""

    @field_validator("email_address", mode="before")
    @classmethod
    def optional_email(cls, value):
        return value.lower() if value else None


class StudentRow(ImportRow):
    student_reference: Reference
    display_name: str = Field(min_length=2, max_length=160)
    sex: Literal["MALE", "FEMALE", "OTHER"] | None = None
    birth_date: date | None = None
    class_title: str = Field(min_length=1, max_length=80)
    division: str = Field(default="", max_length=40)
    register_number: int = Field(ge=1, le=99999)
    guardian: str = Field(min_length=2, max_length=160)
    guardian_mobile: Annotated[str, Field(pattern=r"^\+?[0-9 ()-]{7,30}$")]
    opening_balance: Decimal = Field(
        default=Decimal("0"), ge=0, max_digits=12, decimal_places=2, allow_inf_nan=False
    )
    residential_address: str = Field(default="", max_length=1000)
    emergency_name: Text = ""
    emergency_phone: Phone = ""

    @field_validator("sex", mode="before")
    @classmethod
    def optional_sex(cls, value):
        return value.upper() if value else None

    @field_validator("opening_balance", mode="before")
    @classmethod
    def default_balance(cls, value):
        return value or "0"


ROW_MODELS = {
    "classes": ClassRow,
    "subjects": SubjectRow,
    "teachers": TeacherRow,
    "students": StudentRow,
}
