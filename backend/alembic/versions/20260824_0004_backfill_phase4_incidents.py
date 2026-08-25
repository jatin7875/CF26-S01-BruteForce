"""backfill deterministic incident classifications and severity explanation

Revision ID: 20260824_0004
Revises: 20260824_0003
Create Date: 2026-08-24
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20260824_0004"
down_revision: str | None = "20260824_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql("""
        UPDATE incidents
        SET incident_type = CASE incident_id
            WHEN 'INC-401' THEN 'ROAD_ACCIDENT'
            WHEN 'INC-402' THEN 'FLOOD'
            WHEN 'INC-403' THEN 'POWER_OUTAGE'
            WHEN 'INC-404' THEN 'BUS_DELAY'
            WHEN 'INC-405' THEN 'WATER_PIPE_FAILURE'
            WHEN 'INC-406' THEN 'TRAFFIC'
            ELSE incident_type
        END
        WHERE incident_id IN ('INC-401','INC-402','INC-403','INC-404','INC-405','INC-406')
    """)
    op.get_bind().exec_driver_sql("""
        UPDATE incidents
        SET severity_score = 100,
            severity_level = 'CRITICAL',
            severity_contributors = '[
              {"signal":"ROAD_ACCIDENT","points":30},
              {"signal":"CONGESTION_HIGH","points":20},
              {"signal":"HAZARDOUS_WEATHER","points":15},
              {"signal":"AMBULANCE_REQUEST","points":25},
              {"signal":"MULTIPLE_CITIZEN_REPORTS","points":10}
            ]'::jsonb
        WHERE incident_id = 'INC-401'
    """)


def downgrade() -> None:
    op.execute("UPDATE incidents SET severity_score = 94, severity_contributors = '[]'::jsonb WHERE incident_id = 'INC-401'")
    op.execute("UPDATE incidents SET incident_type = NULL WHERE incident_id IN ('INC-401','INC-402','INC-403','INC-404','INC-405','INC-406')")
