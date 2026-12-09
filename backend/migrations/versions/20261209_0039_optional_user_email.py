"""Allow student registration without an email address."""
from alembic import op
import sqlalchemy as sa

revision = '20261209_0039'
down_revision = '20261209_0038'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('users') as batch:
        batch.alter_column('email', existing_type=sa.String(100), nullable=True)


def downgrade():
    if op.get_bind().execute(sa.text('SELECT COUNT(*) FROM users WHERE email IS NULL')).scalar():
        raise RuntimeError('Accounts without an email must supply one before reverting this migration.')
    with op.batch_alter_table('users') as batch:
        batch.alter_column('email', existing_type=sa.String(100), nullable=False)
