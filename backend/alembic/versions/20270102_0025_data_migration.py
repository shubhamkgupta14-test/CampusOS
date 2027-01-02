"""Migration batches, academic metadata and collectable enrollment opening balances."""

from alembic import op
import sqlalchemy as sa

revision = "20270102_0025"
down_revision = "20270102_0024"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("classes", "sections"):
        op.add_column(
            table,
            sa.Column("room_label", sa.String(80), nullable=False, server_default=""),
        )
        op.add_column(table, sa.Column("seat_limit", sa.Integer(), nullable=True))
        op.create_check_constraint(
            f"ck_{'class' if table == 'classes' else 'section'}_seat_limit",
            table,
            "seat_limit IS NULL OR seat_limit BETWEEN 1 AND 1000",
        )
    op.add_column(
        "subjects",
        sa.Column("category", sa.String(16), nullable=False, server_default="CORE"),
    )
    op.create_check_constraint(
        "ck_subject_category",
        "subjects",
        "category IN ('CORE', 'ELECTIVE', 'ACTIVITY')",
    )
    op.add_column(
        "student_enrollments",
        sa.Column(
            "opening_balance", sa.Numeric(12, 2), nullable=False, server_default="0"
        ),
    )
    op.create_check_constraint(
        "ck_enrollment_opening_balance", "student_enrollments", "opening_balance >= 0"
    )
    op.alter_column("fee_payment_allocations", "component_id", nullable=True)
    op.create_check_constraint(
        "ck_fee_opening_allocation",
        "fee_payment_allocations",
        "component_id IS NOT NULL OR month_key IS NULL",
    )
    op.create_table(
        "migration_batches",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "school_id",
            sa.Uuid(),
            sa.ForeignKey("schools.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "academic_session_id",
            sa.Uuid(),
            sa.ForeignKey("academic_sessions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("content_fingerprint", sa.String(64), nullable=False),
        sa.Column("skip_invalid", sa.Boolean(), nullable=False),
        sa.Column("result_data", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "school_id", "request_id", name="uq_migration_school_request"
        ),
    )
    op.create_index(
        "ix_migration_batches_school_id", "migration_batches", ["school_id"]
    )


def downgrade():
    connection = op.get_bind()
    if connection.scalar(
        sa.text("SELECT count(*) FROM student_enrollments WHERE opening_balance > 0")
    ) or connection.scalar(
        sa.text(
            "SELECT count(*) FROM fee_payment_allocations WHERE component_id IS NULL"
        )
    ):
        raise RuntimeError(
            "Opening balances/payments exist; preserve migration 0025 to retain their ledger history"
        )
    op.drop_table("migration_batches")
    op.drop_constraint(
        "ck_fee_opening_allocation", "fee_payment_allocations", type_="check"
    )
    op.alter_column("fee_payment_allocations", "component_id", nullable=False)
    op.drop_constraint(
        "ck_enrollment_opening_balance", "student_enrollments", type_="check"
    )
    op.drop_column("student_enrollments", "opening_balance")
    op.drop_constraint("ck_subject_category", "subjects", type_="check")
    op.drop_column("subjects", "category")
    for table in ("sections", "classes"):
        op.drop_constraint(
            f"ck_{'class' if table == 'classes' else 'section'}_seat_limit",
            table,
            type_="check",
        )
        op.drop_column(table, "seat_limit")
        op.drop_column(table, "room_label")
