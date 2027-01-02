import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RootLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)


class SchoolLoginRequest(RootLoginRequest):
    school_code: str = Field(min_length=2, max_length=32)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    must_set_password: bool
    mfa_required: bool = False
    mfa_challenge_token: str | None = None
    mfa_setup_required: bool = False


class MfaLoginRequest(BaseModel):
    challenge_token: str
    otp: str | None = Field(default=None, pattern=r"^\d{6}$")
    recovery_code: str | None = Field(default=None, min_length=5, max_length=32)


class CurrentUser(BaseModel):
    must_set_password: bool = False
    mfa_setup_required: bool = False
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    school_id: uuid.UUID | None
    email: EmailStr
    full_name: str
    role: str


class AuthenticatedUser:
    def __init__(self, user_id: uuid.UUID, school_id: uuid.UUID | None, role: str, email: str, full_name: str, mfa_setup_required: bool = False, must_set_password: bool = False):
        self.id = user_id
        self.school_id = school_id
        self.role = role
        self.email = email
        self.full_name = full_name
        self.mfa_setup_required = mfa_setup_required
        self.must_set_password = must_set_password
