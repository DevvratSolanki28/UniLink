"""add missing postgres schema drift

Revision ID: 9d1f2c3a4b5e
Revises: bf6c9d2a0e4f
Create Date: 2026-07-03 18:45:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = '9d1f2c3a4b5e'
down_revision = 'bf6c9d2a0e4f'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('posts', schema=None) as batch_op:
        batch_op.add_column(sa.Column('poll_allows_multiple', sa.Boolean(), nullable=False, server_default=sa.false()))

    op.create_table(
        'poll_options',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('post_id', sa.Integer(), nullable=False),
        sa.Column('text', sa.String(length=200), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['post_id'], ['posts.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    with op.batch_alter_table('poll_options', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_poll_options_post_id'), ['post_id'], unique=False)

    op.create_table(
        'poll_votes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('option_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['option_id'], ['poll_options.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'option_id', name='uq_poll_vote_option'),
    )
    with op.batch_alter_table('poll_votes', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_poll_votes_option_id'), ['option_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_poll_votes_user_id'), ['user_id'], unique=False)

    with op.batch_alter_table('communities', schema=None) as batch_op:
        batch_op.add_column(sa.Column('is_banned', sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column('banned_reason', sa.Text(), nullable=True, server_default=''))
        batch_op.add_column(sa.Column('banned_at', sa.DateTime(), nullable=True))
        batch_op.create_index(batch_op.f('ix_communities_is_banned'), ['is_banned'], unique=False)

    with op.batch_alter_table('user_follows', schema=None) as batch_op:
        batch_op.add_column(sa.Column('status', sa.String(length=20), nullable=False, server_default='accepted'))
        batch_op.add_column(sa.Column('accepted_at', sa.DateTime(), nullable=True))
        batch_op.create_index(batch_op.f('ix_user_follows_status'), ['status'], unique=False)


def downgrade():
    with op.batch_alter_table('user_follows', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_user_follows_status'))
        batch_op.drop_column('accepted_at')
        batch_op.drop_column('status')

    with op.batch_alter_table('communities', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_communities_is_banned'))
        batch_op.drop_column('banned_at')
        batch_op.drop_column('banned_reason')
        batch_op.drop_column('is_banned')

    with op.batch_alter_table('poll_votes', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_poll_votes_user_id'))
        batch_op.drop_index(batch_op.f('ix_poll_votes_option_id'))
    op.drop_table('poll_votes')

    with op.batch_alter_table('poll_options', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_poll_options_post_id'))
    op.drop_table('poll_options')

    with op.batch_alter_table('posts', schema=None) as batch_op:
        batch_op.drop_column('poll_allows_multiple')
