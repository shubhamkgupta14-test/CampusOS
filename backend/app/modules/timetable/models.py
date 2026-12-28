import uuid
from sqlalchemy import ForeignKey, Integer, CheckConstraint, Index, text, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin


class TimetableSlot(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = 'timetable_slots'
    __table_args__ = (
        CheckConstraint('weekday BETWEEN 0 AND 6 AND period_number > 0 AND start_minute >= 0 AND end_minute <= 1439 AND end_minute > start_minute', name='ck_timetable_slot_time'),
        Index('uq_timetable_section_period', 'school_id', 'academic_session_id', 'class_id', 'section_id', 'weekday', 'period_number', unique=True, postgresql_where=text('section_id IS NOT NULL')),
        Index('uq_timetable_class_period', 'school_id', 'academic_session_id', 'class_id', 'weekday', 'period_number', unique=True, postgresql_where=text('section_id IS NULL')),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('schools.id', ondelete='CASCADE'), index=True)
    academic_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('academic_sessions.id', ondelete='RESTRICT'), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('classes.id', ondelete='RESTRICT'))
    section_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('sections.id', ondelete='RESTRICT'), nullable=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('subjects.id', ondelete='RESTRICT'))
    teacher_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('teachers.id', ondelete='RESTRICT'), index=True)
    weekday: Mapped[int] = mapped_column(Integer)
    period_number: Mapped[int] = mapped_column(Integer)
    start_minute: Mapped[int] = mapped_column(Integer)
    end_minute: Mapped[int] = mapped_column(Integer)


class TimetablePlan(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = 'timetable_plans'
    __table_args__ = (
        Index('uq_timetable_plan_section', 'school_id', 'academic_session_id', 'class_id', 'section_id', unique=True, postgresql_where=text('section_id IS NOT NULL')),
        Index('uq_timetable_plan_class', 'school_id', 'academic_session_id', 'class_id', unique=True, postgresql_where=text('section_id IS NULL')),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('schools.id', ondelete='CASCADE'), index=True)
    academic_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('academic_sessions.id', ondelete='RESTRICT'))
    class_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('classes.id', ondelete='RESTRICT'))
    section_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('sections.id', ondelete='RESTRICT'), nullable=True)
    configuration: Mapped[dict] = mapped_column(JSON)
