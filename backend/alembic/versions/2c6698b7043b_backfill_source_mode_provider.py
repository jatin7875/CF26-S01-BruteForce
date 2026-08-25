"""backfill_source_mode_provider

Revision ID: 2c6698b7043b
Revises: 97b87f255936
Create Date: 2026-08-25 11:10:40.972852
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '2c6698b7043b'
down_revision: Union[str, None] = '97b87f255936'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # Backfill legacy events with SIMULATED and their source as provider
    op.execute("UPDATE events SET source_mode = 'SIMULATED' WHERE source_mode IS NULL")
    op.execute("UPDATE events SET provider = source WHERE provider IS NULL AND source IS NOT NULL")
    op.execute("UPDATE events SET provider = 'CityPulse Simulator' WHERE provider IS NULL")

def downgrade() -> None:
    pass
