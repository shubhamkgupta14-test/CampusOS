import uuid
from sqlalchemy import ForeignKey, String, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.base_model import Base, UUIDPrimaryKeyMixin, TimestampMixin


class AuditLog(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = 'audit_logs'
    __table_args__ = (Index('ix_audit_school_time', 'school_id', 'created_at'),)
    # Platform audit records survive school deletion and retain the public school code.
    school_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('schools.id', ondelete='SET NULL'), nullable=True)
    school_code: Mapped[str] = mapped_column(String(40), default='Platform')
    actor: Mapped[str] = mapped_column(String(254))
    role: Mapped[str] = mapped_column(String(40))
    module: Mapped[str] = mapped_column(String(60))
    action: Mapped[str] = mapped_column(String(24))
    summary: Mapped[str] = mapped_column(String(500))

    changes: Mapped[dict] = mapped_column(JSON, default=dict, server_default='{}')
