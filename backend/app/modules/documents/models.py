import uuid
from sqlalchemy import ForeignKey, Integer, String, JSON, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin


class StudentDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = 'student_documents'
    __table_args__ = (
        UniqueConstraint('school_id', 'sequence_no', name='uq_document_school_sequence'),
        UniqueConstraint('school_id', 'request_id', name='uq_document_school_request'),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('schools.id', ondelete='CASCADE'), index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('students.id', ondelete='CASCADE'), index=True)
    enrollment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('student_enrollments.id', ondelete='RESTRICT'))
    kind: Mapped[str] = mapped_column(String(20))
    document_no: Mapped[str] = mapped_column(String(80))
    sequence_no: Mapped[int] = mapped_column(Integer)
    request_id: Mapped[uuid.UUID] = mapped_column()
    request_data: Mapped[dict] = mapped_column(JSON)
    snapshot: Mapped[dict] = mapped_column(JSON)
