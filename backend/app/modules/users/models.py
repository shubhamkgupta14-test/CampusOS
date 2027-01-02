import uuid

from sqlalchemy import Column, ForeignKey, String, Table, UniqueConstraint, JSON, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin


teacher_subjects = Table(
    "teacher_subjects",
    Base.metadata,
    Column("teacher_id", ForeignKey("teachers.id", ondelete="CASCADE"), primary_key=True),
    Column("subject_id", ForeignKey("subjects.id", ondelete="CASCADE"), primary_key=True),
)


class Teacher(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "teachers"
    __table_args__ = (UniqueConstraint("school_id", "employee_code", name="uq_teacher_school_code"),)
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), index=True)
    employee_code: Mapped[str] = mapped_column(String(40))
    full_name: Mapped[str] = mapped_column(String(160))
    email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    assigned_class_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("classes.id", ondelete="SET NULL"), nullable=True)
    assigned_section_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sections.id", ondelete="SET NULL"), nullable=True)
    profile_data: Mapped[dict] = mapped_column(JSON, default=dict, server_default='{}')
    eligible_class_sections: Mapped[list | None] = mapped_column(JSON, nullable=True)
    eligible_class_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)


class TeacherDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = 'teacher_documents'
    __table_args__ = (UniqueConstraint('school_id', 'sequence_no', name='uq_teacher_doc_sequence'), UniqueConstraint('school_id', 'request_id', name='uq_teacher_doc_request'))
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('schools.id', ondelete='CASCADE'), index=True)
    teacher_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('teachers.id', ondelete='CASCADE'), index=True)
    kind: Mapped[str] = mapped_column(String(24))
    document_no: Mapped[str] = mapped_column(String(80))
    sequence_no: Mapped[int] = mapped_column(Integer)
    request_id: Mapped[uuid.UUID] = mapped_column()
    snapshot: Mapped[dict] = mapped_column(JSON)
