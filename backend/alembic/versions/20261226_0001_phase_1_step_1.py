"""Phase 1 Build Step 1 schema.

Revision ID: 20261226_0001
Revises:
"""
from alembic import op

from app import models  # noqa: F401
from app.shared.base_model import Base

revision = "20261226_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind(), checkfirst=True)
