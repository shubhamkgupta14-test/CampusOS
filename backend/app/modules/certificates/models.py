import uuid
from datetime import datetime
from sqlalchemy import (
    ForeignKey,
    String,
    Integer,
    JSON,
    DateTime,
    UniqueConstraint,
    CheckConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.base_model import Base, UUIDPrimaryKeyMixin


class Certificate(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "certificates"
    __table_args__ = (
        UniqueConstraint("school_id", "certificate_no", name="uq_certificate_number"),
        UniqueConstraint("school_id", "request_id", name="uq_certificate_request"),
        CheckConstraint(
            "(recipient_type = 'STUDENT' AND student_id IS NOT NULL AND teacher_id IS NULL) OR (recipient_type = 'TEACHER' AND teacher_id IS NOT NULL AND student_id IS NULL)",
            name="ck_certificate_recipient",
        ),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("schools.id", ondelete="CASCADE"), index=True
    )
    academic_session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("academic_sessions.id", ondelete="RESTRICT"), nullable=True
    )
    recipient_type: Mapped[str] = mapped_column(String(10))
    student_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("students.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    teacher_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("teachers.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    certificate_type: Mapped[str] = mapped_column(String(30))
    certificate_no: Mapped[str] = mapped_column(String(100))
    purpose: Mapped[str] = mapped_column(String(500), default="")
    snapshot_data: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB, "postgresql")
    )
    issued_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    sequence_no: Mapped[int] = mapped_column(Integer)
    request_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    request_data: Mapped[dict] = mapped_column(JSON, default=dict)
