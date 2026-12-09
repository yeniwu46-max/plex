"""Account-scoped textbook activity and learning plans."""
from alembic import op
import sqlalchemy as sa

revision = '20261209_0037'
down_revision = '20261105_0036'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('ebook_events', sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('event_key', sa.String(160), nullable=False), sa.Column('kind', sa.String(24), nullable=False),
        sa.Column('section', sa.String(140), nullable=False), sa.Column('target', sa.String(100), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('user_id', 'event_key', name='uq_ebook_user_event'))
    op.create_index('ix_ebook_events_user_id', 'ebook_events', ['user_id'])
    op.create_index('ix_ebook_events_created_at', 'ebook_events', ['created_at'])
    op.create_table('ebook_plans', sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), primary_key=True),
                    sa.Column('content', sa.JSON(), nullable=False))


def downgrade():
    op.drop_table('ebook_plans')
    op.drop_table('ebook_events')
