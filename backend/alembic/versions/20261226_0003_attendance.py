"""Add office attendance records.

Revision ID: 20261226_0003
Revises: 20261226_0002
"""
from alembic import op
import sqlalchemy as sa

revision = "20261226_0003"
down_revision = "20261226_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "student_attendance",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("school_id", sa.Uuid(), nullable=False),
        sa.Column("academic_session_id", sa.Uuid(), nullable=False),
        sa.Column("class_id", sa.Uuid(), nullable=False),
        sa.Column("section_id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("attendance_date", sa.Date(), nullable=False),
        sa.Column("status", sa.Enum("PRESENT", "ABSENT", "LATE", "LEAVE", name="attendancestatus"), nullable=False),
        sa.Column("remarks", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["school_id"], ["schools.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["academic_session_id"], ["academic_sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["section_id"], ["sections.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("school_id", "student_id", "attendance_date", name="uq_attendance_student_date"),
    )


def downgrade() -> None:
    op.drop_table("student_attendance")
    sa.Enum(name="attendancestatus").drop(op.get_bind(), checkfirst=True)
