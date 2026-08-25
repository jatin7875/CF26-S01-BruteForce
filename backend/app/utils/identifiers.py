from datetime import datetime
from uuid import uuid4


def incident_identifier(created_at: datetime, database_id: int) -> str:
    return f"INC-{created_at:%Y%m%d}-{database_id:06d}"


def delivery_identifier() -> str:
    return f"DLV-{uuid4().hex[:16].upper()}"
