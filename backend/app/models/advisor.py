"""Private, expiring anonymous conversation state; never product facts."""
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class AdvisorSession(Base):
    __tablename__ = "advisor_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    state: Mapped[dict] = mapped_column(JSONB, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    last_request_id: Mapped[str | None] = mapped_column(String(36))
    last_request_digest: Mapped[str | None] = mapped_column(String(64))
    __table_args__ = (CheckConstraint("version >= 0", name="ck_advisor_version"),)
