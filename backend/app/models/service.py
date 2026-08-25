from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Service(TimestampMixin, Base):
    __tablename__ = "services"
    __table_args__ = (Index("ix_services_status", "status"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    service_id: Mapped[str] = mapped_column(String(60), unique=True)
    name: Mapped[str] = mapped_column(String(140))
    category: Mapped[str] = mapped_column(String(60))
    status: Mapped[str] = mapped_column(String(30), default="ONLINE")
    subscribed_categories: Mapped[list[str]] = mapped_column(JSONB, default=list)
    consumer_lag: Mapped[int | None] = mapped_column(Integer, nullable=True)
    delivered_count: Mapped[int] = mapped_column(Integer, default=0)
    pending_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    deliveries: Mapped[list["Delivery"]] = relationship(back_populates="target_service")

if TYPE_CHECKING:
    from app.models.delivery import Delivery
