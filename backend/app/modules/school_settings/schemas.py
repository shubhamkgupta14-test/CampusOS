from pydantic import BaseModel, Field

from app.modules.root.schemas import ThemePreset


class SchoolProfileUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    theme_preset: ThemePreset | None = None


class ThemeUpdate(BaseModel):
    theme_preset: ThemePreset
