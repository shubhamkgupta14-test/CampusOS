import uuid
from datetime import date
from sqlalchemy import Date, ForeignKey, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.base_model import Base, UUIDPrimaryKeyMixin, TimestampMixin


class SchoolEvent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = 'school_events'
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('schools.id', ondelete='CASCADE'), index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(String(2000), default='')
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    is_holiday: Mapped[bool] = mapped_column(Boolean, default=False)
    location: Mapped[str] = mapped_column(String(200), default='')
