from sqlalchemy import Boolean, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class ProducerCredential(TimestampMixin, Base):
    __tablename__ = "producer_credentials"
    __table_args__ = (Index("ix_producer_credentials_source", "source"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    producer_id: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(String(140))
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    source: Mapped[str] = mapped_column(String(120))
    service_id: Mapped[str | None] = mapped_column(String(60), nullable=True)
    allowed_categories: Mapped[list[str]] = mapped_column(JSONB, default=list)
    rate_limit_per_minute: Mapped[int] = mapped_column(Integer, default=1200)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
