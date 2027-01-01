"""Fee discounts and immutable payment-proof document history."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
import uuid

revision = "20270101_0021"
down_revision = "20261230_0020"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "fee_payments",
        sa.Column(
            "discount_amount", sa.Numeric(12, 2), nullable=False, server_default="0"
        ),
    )
    op.add_column(
        "fee_payments",
        sa.Column("discount_reason", sa.String(300), nullable=False, server_default=""),
    )
    op.add_column(
        "fee_payment_allocations",
        sa.Column(
            "discount_amount", sa.Numeric(12, 2), nullable=False, server_default="0"
        ),
    )
    op.drop_constraint("ck_fee_payment_amount", "fee_payments", type_="check")
    op.create_check_constraint(
        "ck_fee_payment_amount",
        "fee_payments",
        "amount >= 0 AND discount_amount >= 0 AND amount + discount_amount > 0",
    )
    op.drop_constraint(
        "ck_fee_allocation_amount", "fee_payment_allocations", type_="check"
    )
    op.create_check_constraint(
        "ck_fee_allocation_amount",
        "fee_payment_allocations",
        "amount >= 0 AND discount_amount >= 0 AND amount + discount_amount > 0",
    )
    db = op.get_bind()
    certificates = sa.table(
        "certificates",
        sa.column("id", sa.Uuid()),
        sa.column("school_id", sa.Uuid()),
        sa.column("academic_session_id", sa.Uuid()),
        sa.column("recipient_type", sa.String()),
        sa.column("student_id", sa.Uuid()),
        sa.column("certificate_type", sa.String()),
        sa.column("certificate_no", sa.String()),
        sa.column("purpose", sa.String()),
        sa.column("snapshot_data", JSONB()),
        sa.column("issued_by", sa.Uuid()),
        sa.column("issued_at", sa.DateTime(timezone=True)),
        sa.column("sequence_no", sa.Integer()),
        sa.column("request_id", sa.Uuid()),
        sa.column("request_data", sa.JSON()),
    )
    sequences = dict(
        db.execute(
            sa.text(
                "SELECT school_id,MAX(sequence_no) FROM certificates GROUP BY school_id"
            )
        ).all()
    )
    payments = (
        db.execute(
            sa.text(
                "SELECT p.*, e.academic_session_id FROM fee_payments p JOIN student_enrollments e ON e.id=p.enrollment_id WHERE NOT EXISTS (SELECT 1 FROM certificates c WHERE c.school_id=p.school_id AND c.certificate_no=p.receipt_no) ORDER BY p.paid_at,p.id"
            )
        )
        .mappings()
        .all()
    )
    for p in payments:
        r = {
            **p["snapshot"],
            "id": str(p["id"]),
            "receipt_no": p["receipt_no"],
            "paid_at": p["paid_at"].isoformat(),
            "amount": str(p["amount"]),
            "mode": p["mode"],
            "reference_no": p["reference_no"],
            "discount_amount": "0.00",
            "discount_reason": "",
        }
        snapshot = dict(
            template_version=3,
            recipient_type="STUDENT",
            certificate_type="FEE_RECEIPT",
            school_name=r["school_name"],
            school_code=r["school_code"],
            recipient_name=r["student_name"],
            recipient_code=r["admission_no"],
            session_name=r["session_name"],
            class_name=r["class_name"],
            section_name=r["section_name"],
            issued_on=r["paid_at"][:10],
            issued_by=r.get("issued_by", "School office"),
            school_logo=r.get("school_logo", ""),
            theme_color=r.get("theme_color", "#2563EB"),
            fee_receipt=r,
        )
        sequences[p["school_id"]] = sequences.get(p["school_id"], 0) + 1
        db.execute(
            certificates.insert().values(
                id=uuid.uuid4(),
                school_id=p["school_id"],
                academic_session_id=p["academic_session_id"],
                recipient_type="STUDENT",
                student_id=p["student_id"],
                certificate_type="FEE_RECEIPT",
                certificate_no=p["receipt_no"],
                purpose="Fee payment proof",
                snapshot_data=snapshot,
                issued_by=p["collected_by"],
                issued_at=p["paid_at"],
                sequence_no=sequences[p["school_id"]],
                request_id=uuid.uuid5(p["id"], "fee-receipt-document"),
                request_data={"payment_id": str(p["id"])},
            )
        )


def downgrade():
    if op.get_bind().scalar(
        sa.text("SELECT COUNT(*) FROM fee_payments WHERE discount_amount > 0")
    ):
        raise RuntimeError(
            "Discounted payments exist; retain this migration to preserve their financial history"
        )
    op.execute("DELETE FROM certificates WHERE certificate_type='FEE_RECEIPT'")
    op.drop_constraint(
        "ck_fee_allocation_amount", "fee_payment_allocations", type_="check"
    )
    op.create_check_constraint(
        "ck_fee_allocation_amount", "fee_payment_allocations", "amount > 0"
    )
    op.drop_constraint("ck_fee_payment_amount", "fee_payments", type_="check")
    op.create_check_constraint("ck_fee_payment_amount", "fee_payments", "amount > 0")
    op.drop_column("fee_payment_allocations", "discount_amount")
    op.drop_column("fee_payments", "discount_reason")
    op.drop_column("fee_payments", "discount_amount")
