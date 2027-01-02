import base64
from io import BytesIO
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field, EmailStr, field_validator

from app.modules.root.schemas import ThemePreset


class SchoolProfileUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    theme_preset: ThemePreset | None = None
    address: str | None = Field(default=None, max_length=500)
    board_type: str | None = Field(default=None, max_length=80)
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

    login_cover_data: str | None = Field(default=None, max_length=2800000)

    @field_validator("logo_data")
    @classmethod
    def validate_logo(cls, value):
        return validate_image(value, 250000, 2048, "Logo")

    @field_validator("login_cover_data")
    @classmethod
    def validate_cover(cls, value):
        return validate_image(value, 2000000, 4096, "Login cover")


def validate_image(value, max_bytes, max_pixels, label):
    if not value:
        return value
    try:
        header, encoded = value.split(",", 1)
        if header not in {
            "data:image/png;base64",
            "data:image/jpeg;base64",
            "data:image/webp;base64",
        }:
            raise ValueError("Unsupported image format")
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) > max_bytes:
            raise ValueError("Image is too large")
        image = Image.open(BytesIO(raw))
        if image.width > max_pixels or image.height > max_pixels:
            raise ValueError("Image dimensions are too large")
        image.verify()
    except (
        ValueError,
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
    ) as exc:
        raise ValueError(
            f"{label}: use PNG, JPEG or WebP up to {max_bytes//1000} KB and {max_pixels} pixels"
        ) from exc
    return value


class ThemeUpdate(BaseModel):
    theme_preset: ThemePreset
