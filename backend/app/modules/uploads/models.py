import uuid
from datetime import datetime
from sqlalchemy import ForeignKey, String, Integer, DateTime, CheckConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.base_model import Base, UUIDPrimaryKeyMixin


class UploadedDocument(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "uploaded_documents"
    __table_args__ = (
        CheckConstraint(
            "(recipient_type = 'STUDENT' AND student_id IS NOT NULL AND teacher_id IS NULL) OR (recipient_type = 'TEACHER' AND teacher_id IS NOT NULL AND student_id IS NULL)",
            name="ck_upload_recipient",
        ),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("schools.id", ondelete="CASCADE"), index=True
    )
    recipient_type: Mapped[str] = mapped_column(String(10))
    student_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=True, index=True
    )
    teacher_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("teachers.id", ondelete="CASCADE"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(160))
    document_type: Mapped[str] = mapped_column(String(30))
    original_filename: Mapped[str] = mapped_column(String(200))
    storage_key: Mapped[str] = mapped_column(String(80), unique=True)
    content_type: Mapped[str] = mapped_column(String(40))
    size_bytes: Mapped[int] = mapped_column(Integer)
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    uploader_name: Mapped[str] = mapped_column(String(160))
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
