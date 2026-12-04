from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.admin_auth import require_admin, require_csrf
from app.db.session import get_session
from app.models.observability import ObservabilityEvaluation
from app.repositories import observability as repository
from app.services import observability, observability_checks

router = APIRouter(prefix="/api/admin/observability", tags=["admin-observability"])
DB = Annotated[Session, Depends(get_session)]


@router.get("")
def listing(request: Request, session: DB,
            hours: Annotated[int, Query(ge=1, le=168)] = 24,
            operation: Literal["search", "advisor", "explanation"] | None = None,
            outcome: Annotated[str | None, Query(max_length=40, pattern=r"^[a-z_]+$")] = None,
            offset: Annotated[int, Query(ge=0, le=10000)] = 0,
            version_scope: Literal["current", "all"] = "current"):
    require_admin(session, request)
    return observability.listing(session, hours, operation, outcome, offset, version_scope=version_scope)


@router.get("/contracts")
def contracts(request: Request, session: DB):
    require_admin(session, request)
    latest = repository.latest_check(session)
    return dict(suite=observability_checks.suite(), latest=observability_checks.public(latest) if latest else None)


@router.get("/demo")
def demo(request: Request, session: DB):
    require_admin(session, request)
    return observability.demo()


@router.post("/evaluations")
def evaluate(request: Request, session: DB):
    require_admin(session, request)
    require_csrf(request)
    return observability_checks.run(session)


@router.get("/evaluations")
def history(request: Request, session: DB):
    require_admin(session, request)
    return dict(items=[observability_checks.public(r) for r in session.scalars(
        select(ObservabilityEvaluation).order_by(ObservabilityEvaluation.created_at.desc()).limit(10))])


@router.get("/traces/{identifier}")
def detail(identifier: str, request: Request, session: DB):
    require_admin(session, request)
    if len(identifier) != 32 or any(c not in "0123456789abcdef" for c in identifier):
        raise HTTPException(404, "مسیر پیدا نشد.")
    found = repository.detail(session, identifier)
    if not found:
        raise HTTPException(404, "مسیر پیدا نشد یا دورهٔ نگهداری آن تمام شده است.")
    row, children = found
    return dict(trace=observability.public(row, True), children=[observability.public(r) for r in children])
