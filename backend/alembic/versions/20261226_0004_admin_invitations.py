"""Add expiring Global Admin invitations.

Revision ID: 20261226_0004
Revises: 20261226_0003
"""
from alembic import op
import sqlalchemy as sa

revision = "20261226_0004"
down_revision = "20261226_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("invitation_token_hash", sa.String(length=64), nullable=True))
    op.add_column("users", sa.Column("invitation_expires_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("invitation_accepted_at", sa.DateTime(timezone=True), nullable=True))
    op.create_unique_constraint("uq_users_invitation_token_hash", "users", ["invitation_token_hash"])


def downgrade() -> None:
    op.drop_constraint("uq_users_invitation_token_hash", "users", type_="unique")
    op.drop_column("users", "invitation_accepted_at")
    op.drop_column("users", "invitation_expires_at")
    op.drop_column("users", "invitation_token_hash")
