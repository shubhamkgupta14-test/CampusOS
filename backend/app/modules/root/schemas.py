import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

ThemePreset = Literal["ocean_blue", "emerald", "royal_indigo", "sunset_amber", "crimson_classic", "slate_dark"]
BundleCode = Literal["BASIC", "GROWTH", "FULL"]


class SchoolCreate(BaseModel):
    school_code: str = Field(pattern=r"^[A-Za-z0-9-]{2,32}$")
    name: str = Field(min_length=2, max_length=160)
    bundle_code: BundleCode
    theme_preset: ThemePreset
    board_type: str = Field(default="", max_length=80)
    add_on_modules: list[Literal["LIBRARY", "TRANSPORT", "HOSTEL", "CLINIC", "INVENTORY"]] = []
    admin_name: str = Field(min_length=2, max_length=160)
    admin_email: EmailStr

    @field_validator("school_code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.upper()


class SchoolRead(BaseModel):
    active_session_name: str | None = None
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    school_code: str
    name: str
    status: str
    bundle_code: str
    theme_config: dict
    created_at: datetime
    admin_email: EmailStr | None = None
    invitation_status: str | None = None
    invitation_expires_at: datetime | None = None
    teacher_count: int = 0
    student_count: int = 0
    class_count: int = 0
    current_academic_session: str | None = None


class SchoolCreated(SchoolRead):
    temporary_password: str | None = None
    invitation_link: str | None = None
    admin_email: EmailStr | None = None
    invitation_expires_at: datetime | None = None
    invitation_status: str | None = None


class SchoolStatusUpdate(BaseModel):
    status: Literal["ACTIVE", "DISABLED"]


class SchoolDeleteRequest(BaseModel):
    confirmation_code: str


class SchoolDeleteAllRequest(BaseModel):
    confirmation_code: Literal["DELETE ALL SCHOOLS"]


class InvitationResponse(BaseModel):
    invitation_link: str
    admin_email: EmailStr
    expires_at: datetime


class InvitationAcceptRequest(BaseModel):
    password: str = Field(min_length=8)
