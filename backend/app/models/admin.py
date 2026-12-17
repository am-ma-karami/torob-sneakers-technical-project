from datetime import date, datetime

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class AdminUser(Base):
    __tablename__ = "admin_users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True)
    password_hash: Mapped[str] = mapped_column(String(240))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class AdminSession(Base):
    __tablename__ = "admin_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("admin_users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class LoginThrottle(Base):
    __tablename__ = "admin_login_throttles"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    failures: Mapped[int] = mapped_column(Integer)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class StoreTrafficDay(Base):
    """One browser/store/shoe/kind per Tehran day; no customer IP or user-agent."""

    __tablename__ = "store_traffic_daily"
    shoe_id: Mapped[int] = mapped_column(ForeignKey("shoes.id"), primary_key=True)
    source: Mapped[str] = mapped_column(String(80), primary_key=True)
    retailer_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    visitor_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    event_kind: Mapped[str] = mapped_column(String(12), primary_key=True)
    event_day: Mapped[date] = mapped_column(Date, primary_key=True)
    retailer_name: Mapped[str] = mapped_column(String(200))
    market: Mapped[str | None] = mapped_column(String(10))
    __table_args__ = (
        CheckConstraint("event_kind IN ('impression', 'click')", name="ck_traffic_kind"),
        Index("ix_traffic_day_source_pair", "event_day", "source", "shoe_id", "retailer_id"),
    )


class ProductOutcome(Base):
    """Server-observed funnel events,30-day retention; no prompt/IP/agent strings."""

    __tablename__ = 'product_outcomes'
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    visitor_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    kind: Mapped[str] = mapped_column(String(12), nullable=False)
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)
    candidate_count: Mapped[int] = mapped_column(Integer, nullable=False)
    buyable_count: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    clarification_count: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    __table_args__ = (
        CheckConstraint("kind IN ('search','advisor','click')",name='ck_product_outcome_kind'),
        CheckConstraint("outcome IN ('result','clarification','click')",name='ck_product_outcome_state'),
        CheckConstraint('candidate_count >= 0 AND buyable_count >= 0 AND buyable_count <= candidate_count',name='ck_product_outcome_counts'),
        CheckConstraint('duration_ms >= 0',name='ck_product_outcome_duration'),
    )


class ProductFeedback(Base):
    __tablename__='product_feedback'
    id: Mapped[str]=mapped_column(String(64),primary_key=True)
    visitor_hash: Mapped[str]=mapped_column(String(64),nullable=False)
    category: Mapped[str]=mapped_column(String(24),nullable=False)
    shoe_id: Mapped[int|None]=mapped_column(ForeignKey('shoes.id'))
    offer_key: Mapped[str|None]=mapped_column(String(100))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),nullable=False,index=True)
    __table_args__=(CheckConstraint("category IN ('helpful','not_helpful','price_wrong','out_of_stock','wrong_product')",name='ck_product_feedback_category'),)
