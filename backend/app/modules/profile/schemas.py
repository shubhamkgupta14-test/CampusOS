import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    profile_image_url: str | None = None
    mfa_enabled: bool
    mfa_skipped: bool


class ProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr


class PasswordUpdate(BaseModel):
    current_password: str = Field(min_length=8)
    new_password: str = Field(min_length=8)


class MfaStatus(BaseModel):
    enabled: bool
    skipped: bool
    qr_code_data_uri: str | None = None
    otpauth_uri: str | None = None


class MfaEnableRequest(BaseModel):
    otp: str = Field(pattern=r"^\d{6}$")


class MfaEnableResponse(MfaStatus):
    recovery_codes: list[str] = []

