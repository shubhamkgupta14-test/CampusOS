"""Add half day attendance status.

Revision ID: 20261227_0005
Revises: 20261226_0004
"""
from alembic import op

revision = "20261227_0005"
down_revision = "20261226_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE attendancestatus ADD VALUE IF NOT EXISTS 'HALFDAY'")


def downgrade() -> None:
    pass
