"""Invalidate old sessions on password resets and activity changes."""
from alembic import op
import sqlalchemy as sa
revision='20270102_0024'
down_revision='20270102_0023'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('users',sa.Column('session_version',sa.Integer(),nullable=False,server_default='0'))

def downgrade():
    op.drop_column('users','session_version')
