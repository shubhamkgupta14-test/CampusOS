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
    current_password: str = Field(min_length=8,max_length=128)
    new_password: str = Field(min_length=8,max_length=128)


class MfaStatus(BaseModel):
    enabled: bool
    skipped: bool


class MfaPasswordRequest(BaseModel):
    password: str | None = Field(default=None, min_length=8, max_length=128)


class MfaSetupResponse(MfaStatus):
    qr_code_data_uri: str
    secret: str
    otpauth_uri: str


class MfaEnableRequest(BaseModel):
    otp: str = Field(pattern=r"^\d{6}$")


class MfaEnableResponse(MfaStatus):
    recovery_codes: list[str] = []


class RecoveryCodesResponse(BaseModel):
    recovery_codes: list[str]



class InitialPassword(BaseModel):
    new_password: str = Field(min_length=8,max_length=128)
