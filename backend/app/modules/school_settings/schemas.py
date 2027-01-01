import base64
from io import BytesIO
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field, EmailStr, field_validator

from app.modules.root.schemas import ThemePreset


class SchoolProfileUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    theme_preset: ThemePreset | None = None
    address: str | None = Field(default=None, max_length=500)
    affiliation_no: str | None = Field(default=None, max_length=100)

    school_code: str | None = Field(default=None, pattern=r"^[A-Za-z0-9-]{2,32}$")
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=24, pattern=r"^[+0-9() .-]*$")
    website: str | None = Field(default=None, max_length=200)
    logo_data: str | None = Field(default=None, max_length=350000)

    @field_validator("school_code")
    @classmethod
    def normalize_code(cls, value):
        return value.upper() if value else value

    @field_validator("logo_data")
    @classmethod
    def validate_logo(cls, value):
        if not value:
            return value
        try:
            header, encoded = value.split(",", 1)
            if header not in {
                "data:image/png;base64",
                "data:image/jpeg;base64",
                "data:image/webp;base64",
            }:
                raise ValueError("Use a PNG, JPEG or WebP logo")
            raw = base64.b64decode(encoded, validate=True)
            if len(raw) > 250000:
                raise ValueError("Logo must be at most 250 KB")
            image = Image.open(BytesIO(raw))
            if image.width > 2048 or image.height > 2048:
                raise ValueError("Logo dimensions must be at most 2048 pixels")
            image.verify()
        except (
            ValueError,
            UnidentifiedImageError,
            OSError,
            Image.DecompressionBombError,
        ) as exc:
            raise ValueError(
                "Use a valid PNG, JPEG or WebP logo up to 250 KB and 2048 pixels"
            ) from exc
        return value


class ThemeUpdate(BaseModel):
    theme_preset: ThemePreset
