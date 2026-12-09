"""Persist teacher generation requests across web requests."""
from alembic import op
import sqlalchemy as sa
revision='20261209_0038'
down_revision='20261209_0037'
branch_labels=None
depends_on=None
def upgrade():
    op.create_table('trial_draft_jobs',sa.Column('user_id',sa.Integer,sa.ForeignKey('users.id'),primary_key=True),
        sa.Column('request_id',sa.String(36),primary_key=True),sa.Column('options',sa.JSON,nullable=False),
        sa.Column('questions',sa.JSON),sa.Column('status',sa.String(16),nullable=False),
        sa.Column('attempt',sa.Integer,nullable=False),sa.Column('started_at',sa.DateTime,nullable=False))
def downgrade():
    op.drop_table('trial_draft_jobs')
