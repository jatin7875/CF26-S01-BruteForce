from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.utils.datetime import utc_now


async def record_audit(
    db: AsyncSession,
    *,
    actor_username: str,
    actor_role: str,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    ip_address: str | None = None,
    request_id: str | None = None,
    details: dict[str, Any] | None = None,
    commit: bool = True,
) -> AuditLog:
    item = AuditLog(
        actor_username=actor_username,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        timestamp=utc_now(),
        ip_address=ip_address,
        request_id=request_id,
        details=details or {},
    )
    db.add(item)
    if commit:
        await db.commit()
        await db.refresh(item)
    return item


async def list_audit_logs(db: AsyncSession, limit: int = 100) -> list[AuditLog]:
    return list(await db.scalars(select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit)))
