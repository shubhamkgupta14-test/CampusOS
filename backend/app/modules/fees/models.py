import uuid
from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    ForeignKey,
    String,
    Integer,
    Numeric,
    DateTime,
    JSON,
    UniqueConstraint,
    CheckConstraint,
    Index,
    text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.base_model import Base, UUIDPrimaryKeyMixin, TimestampMixin


class FeeComponent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "fee_components"
    __table_args__ = (
        UniqueConstraint(
            "school_id",
            "academic_session_id",
            "class_id",
            "name",
            name="uq_fee_component_name",
        ),
        CheckConstraint("kind IN ('MONTHLY', 'OTHER')", name="ck_fee_component_kind"),
        CheckConstraint("amount > 0", name="ck_fee_component_amount"),
        Index(
            "uq_fee_monthly_component",
            "school_id",
            "academic_session_id",
            "class_id",
            unique=True,
            postgresql_where=text("kind = 'MONTHLY'"),
        ),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("schools.id", ondelete="CASCADE"), index=True
    )
    academic_session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("academic_sessions.id", ondelete="RESTRICT"), index=True
    )
    class_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("classes.id", ondelete="RESTRICT"), index=True
    )
    name: Mapped[str] = mapped_column(String(100))
    kind: Mapped[str] = mapped_column(String(10))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))


class FeePayment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "fee_payments"
    __table_args__ = (
        UniqueConstraint("school_id", "request_id", name="uq_fee_payment_request"),
        UniqueConstraint(
            "school_id", "receipt_sequence", name="uq_fee_receipt_sequence"
        ),
        UniqueConstraint("school_id", "receipt_no", name="uq_fee_receipt_no"),
        CheckConstraint(
            "amount >= 0 AND discount_amount >= 0 AND amount + discount_amount > 0",
            name="ck_fee_payment_amount",
        ),
        CheckConstraint(
            "mode IN ('CASH', 'UPI_MANUAL', 'BANK_TRANSFER', 'CHEQUE')",
            name="ck_fee_payment_mode",
        ),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("schools.id", ondelete="CASCADE"), index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("students.id", ondelete="RESTRICT"), index=True
    )
    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("student_enrollments.id", ondelete="RESTRICT"), index=True
    )
    request_id: Mapped[uuid.UUID] = mapped_column()
    request_data: Mapped[dict] = mapped_column(JSON)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=0, server_default="0"
    )
    discount_reason: Mapped[str] = mapped_column(
        String(300), default="", server_default=""
    )
    mode: Mapped[str] = mapped_column(String(20))
    reference_no: Mapped[str | None] = mapped_column(String(120), nullable=True)
    receipt_sequence: Mapped[int] = mapped_column(Integer)
    receipt_no: Mapped[str] = mapped_column(String(80))
    snapshot: Mapped[dict] = mapped_column(JSON)
    paid_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    collected_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class FeePaymentAllocation(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "fee_payment_allocations"
    __table_args__ = (
        CheckConstraint(
            "amount >= 0 AND discount_amount >= 0 AND amount + discount_amount > 0",
            name="ck_fee_allocation_amount",
        ),
        CheckConstraint("component_id IS NOT NULL OR month_key IS NULL", name="ck_fee_opening_allocation"),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("schools.id", ondelete="CASCADE"), index=True
    )
    payment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("fee_payments.id", ondelete="CASCADE"), index=True
    )
    component_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("fee_components.id", ondelete="RESTRICT"), index=True
    )
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=0, server_default="0"
    )
    month_key: Mapped[str | None] = mapped_column(String(7), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
