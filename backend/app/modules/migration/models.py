import uuid
from sqlalchemy import ForeignKey, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin


class MigrationBatch(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Idempotency metadata only; never stores an uploaded file or spreadsheet rows."""

    __tablename__ = "migration_batches"
    __table_args__ = (
        UniqueConstraint("school_id", "request_id", name="uq_migration_school_request"),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("schools.id", ondelete="CASCADE"), index=True
    )
    academic_session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("academic_sessions.id", ondelete="RESTRICT")
    )
    request_id: Mapped[uuid.UUID] = mapped_column()
    content_fingerprint: Mapped[str] = mapped_column(String(64))
    skip_invalid: Mapped[bool] = mapped_column(default=False)
    result_data: Mapped[dict] = mapped_column(JSON)
