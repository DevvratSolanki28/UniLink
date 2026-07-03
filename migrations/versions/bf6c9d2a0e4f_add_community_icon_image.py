"""add community icon image

Revision ID: bf6c9d2a0e4f
Revises: 5a2d8f91c4b3
Create Date: 2026-06-21 00:00:01.000000

"""
from alembic import op
import sqlalchemy as sa


revision = 'bf6c9d2a0e4f'
down_revision = '5a2d8f91c4b3'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('communities', schema=None) as batch_op:
        batch_op.add_column(sa.Column('icon_image', sa.String(length=255), nullable=True, server_default=''))


def downgrade():
    with op.batch_alter_table('communities', schema=None) as batch_op:
        batch_op.drop_column('icon_image')
