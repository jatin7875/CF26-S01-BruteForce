"""Add real data fields

Revision ID: 97b87f255936
Revises: 20260824_0005
Create Date: 2026-08-25 10:23:56.204157
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '97b87f255936'
down_revision: Union[str, None] = '20260824_0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column('events', sa.Column('source_mode', sa.String(length=30), nullable=False, server_default='SIMULATED'))
    op.add_column('events', sa.Column('provider', sa.String(length=120), nullable=True))
    op.add_column('events', sa.Column('data_freshness_seconds', sa.Float(), nullable=True))
    op.create_index(op.f('ix_events_source_mode'), 'events', ['source_mode'], unique=False)

    op.add_column('incidents', sa.Column('confidence_status', sa.String(length=20), nullable=False, server_default='POTENTIAL'))


def downgrade() -> None:
    op.drop_column('incidents', 'confidence_status')

    op.drop_index(op.f('ix_events_source_mode'), table_name='events')
    op.drop_column('events', 'data_freshness_seconds')
    op.drop_column('events', 'provider')
    op.drop_column('events', 'source_mode')
