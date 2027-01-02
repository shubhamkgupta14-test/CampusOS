"""Private student and teacher document metadata."""

from alembic import op
import sqlalchemy as sa

revision = "20270102_0023"
down_revision = "20270102_0022"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "uploaded_documents",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "school_id",
            sa.Uuid(),
            sa.ForeignKey("schools.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("recipient_type", sa.String(10), nullable=False),
        sa.Column(
            "student_id",
            sa.Uuid(),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            index=True,
        ),
        sa.Column(
            "teacher_id",
            sa.Uuid(),
            sa.ForeignKey("teachers.id", ondelete="CASCADE"),
            index=True,
        ),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("document_type", sa.String(30), nullable=False),
        sa.Column("original_filename", sa.String(200), nullable=False),
        sa.Column("storage_key", sa.String(80), nullable=False, unique=True),
        sa.Column("content_type", sa.String(40), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column(
            "uploaded_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL")
        ),
        sa.Column("uploader_name", sa.String(160), nullable=False),
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "(recipient_type = 'STUDENT' AND student_id IS NOT NULL AND teacher_id IS NULL) OR (recipient_type = 'TEACHER' AND teacher_id IS NOT NULL AND student_id IS NULL)",
            name="ck_upload_recipient",
        ),
    )


def downgrade():
    op.drop_table("uploaded_documents")
