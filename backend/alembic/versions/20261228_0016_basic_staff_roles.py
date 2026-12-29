"""Fixed Basic staff role catalog."""
from alembic import op

revision = '20261228_0016'
down_revision = '20261228_0015'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("INSERT INTO roles (code, name) VALUES ('CLASS_TEACHER', 'Class Teacher'), ('OFFICE_CLERK', 'Office Clerk'), ('FEE_COLLECTOR', 'Fee Collector'), ('ACADEMIC_CONTROLLER', 'Academic Controller'), ('VIEWER', 'Viewer') ON CONFLICT (code) DO NOTHING")


def downgrade():
    # Keep assigned role records so a downgrade cannot orphan existing accounts.
    op.execute("DELETE FROM roles WHERE code IN ('CLASS_TEACHER','OFFICE_CLERK','FEE_COLLECTOR','ACADEMIC_CONTROLLER','VIEWER') AND NOT EXISTS (SELECT 1 FROM user_roles WHERE user_roles.role_code = roles.code)")
