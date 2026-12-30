"""Store focused, allowlisted audit changes."""
from alembic import op
import sqlalchemy as sa
revision = '20261230_0019'
down_revision = '20261229_0018'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('audit_logs', sa.Column('changes', sa.JSON(), nullable=False, server_default='{}'))


def downgrade():
    op.drop_column('audit_logs', 'changes')
