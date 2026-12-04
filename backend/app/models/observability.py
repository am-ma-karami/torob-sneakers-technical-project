"""Bounded privacy-safe traces and frozen manual telemetry evaluations."""

from datetime import datetime

from sqlalchemy import DateTime, Float, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class AITrace(Base):
    __tablename__ = "ai_traces"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    parent_trace_id: Mapped[str | None] = mapped_column(String(32), index=True)
    operation: Mapped[str] = mapped_column(String(24), nullable=False)
    route: Mapped[str] = mapped_column(String(100), nullable=False)
    http_status: Mapped[int] = mapped_column(Integer, nullable=False)
    outcome: Mapped[str] = mapped_column(String(40), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    elapsed_ms: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="public")
    provenance: Mapped[dict] = mapped_column(JSONB, nullable=False)
    detail: Mapped[dict] = mapped_column(JSONB, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    __table_args__ = (Index("ix_ai_traces_window", "source", "started_at", "operation"),)


class ObservabilityEvaluation(Base):
    __tablename__ = "observability_evaluations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    suite_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    results: Mapped[list] = mapped_column(JSONB, nullable=False)
    summary: Mapped[dict] = mapped_column(JSONB, nullable=False)
