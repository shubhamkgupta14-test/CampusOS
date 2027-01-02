import uuid
from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, String, UniqueConstraint, Integer, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin


class AcademicSession(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "academic_sessions"
    __table_args__ = (UniqueConstraint("school_id", "name", name="uq_session_school_name"),)
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(40))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)


class SchoolClass(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "classes"
    __table_args__ = (UniqueConstraint("school_id", "name", name="uq_class_school_name"),
        CheckConstraint("seat_limit IS NULL OR seat_limit BETWEEN 1 AND 1000", name="ck_class_seat_limit"),)
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    room_label: Mapped[str] = mapped_column(String(80), default="", server_default="")
    seat_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    display_order: Mapped[int] = mapped_column(default=0)


class Section(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "sections"
    __table_args__ = (UniqueConstraint("school_id", "class_id", "name", name="uq_section_class_name"),
        CheckConstraint("seat_limit IS NULL OR seat_limit BETWEEN 1 AND 1000", name="ck_section_seat_limit"),)
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(40))
    room_label: Mapped[str] = mapped_column(String(80), default="", server_default="")
    seat_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)


class Subject(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "subjects"
    __table_args__ = (UniqueConstraint("school_id", "code", name="uq_subject_school_code"),
        CheckConstraint("category IN ('CORE', 'ELECTIVE', 'ACTIVITY')", name="ck_subject_category"),)
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    code: Mapped[str] = mapped_column(String(30))
    category: Mapped[str] = mapped_column(String(16), default="CORE", server_default="CORE")


class ClassSubject(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = 'class_subjects'
    __table_args__ = (UniqueConstraint('school_id','academic_session_id','class_id','subject_id',name='uq_class_subject_session'),)
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('schools.id',ondelete='CASCADE'),index=True)
    academic_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('academic_sessions.id',ondelete='CASCADE'))
    class_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('classes.id',ondelete='CASCADE'))
    subject_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('subjects.id',ondelete='RESTRICT'))
