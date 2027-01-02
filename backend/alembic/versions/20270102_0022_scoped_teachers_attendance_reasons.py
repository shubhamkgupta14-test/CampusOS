"""Section-specific teaching eligibility and attendance correction reasons."""

from alembic import op
import sqlalchemy as sa

revision = "20270102_0022"
down_revision = "20270101_0021"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "teachers", sa.Column("eligible_class_sections", sa.JSON(), nullable=True)
    )
    op.execute(
        """
        UPDATE teachers t
        SET eligible_class_sections = COALESCE((
            SELECT json_agg(json_build_object(
                'class_id', c.id::text, 'section_id', s.id::text
            ))
            FROM classes c
            LEFT JOIN sections s ON s.class_id = c.id AND s.school_id = c.school_id
            WHERE c.school_id = t.school_id AND (
                t.eligible_class_ids IS NULL
                OR json_typeof(t.eligible_class_ids) = 'null'
                OR EXISTS (
                    SELECT 1 FROM json_array_elements_text(
                        CASE WHEN json_typeof(t.eligible_class_ids) = 'array'
                            THEN t.eligible_class_ids ELSE '[]'::json END
                    ) AS ids(value)
                    WHERE value = c.id::text
                )
            )
        ), '[]'::json)
        """
    )
    for table in ["student_attendance", "teacher_attendance"]:
        op.add_column(table, sa.Column("update_reason", sa.String(500), nullable=True))


def downgrade():
    for table in ["student_attendance", "teacher_attendance"]:
        op.drop_column(table, "update_reason")
    op.drop_column("teachers", "eligible_class_sections")
