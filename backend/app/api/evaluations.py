from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.admin_auth import require_admin, require_csrf
from app.db.session import get_session
from app.evaluations.dataset import source_provenance, suite_info
from app.evaluations.schema import AnnotationInput, RunInput
from app.models.evaluations import EvaluationRun
from app.repositories.evaluations import run_payload
from app.services import evaluations

router = APIRouter(prefix="/api/admin/evaluations", tags=["admin-evaluations"])
DB = Annotated[Session, Depends(get_session)]


@router.get("/suite")
def suite(request: Request, session: DB):
    require_admin(session, request)
    return dict(suite_info(), current=source_provenance())


@router.get("/runs")
def runs(
    request: Request,
    session: DB,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1000000)] = 0,
):
    require_admin(session, request)
    return dict(
        items=[
            run_payload(r)
            for r in session.scalars(
                select(EvaluationRun)
                .order_by(EvaluationRun.created_at.desc(), EvaluationRun.id)
                .limit(limit)
                .offset(offset)
            )
        ],
        total=session.scalar(select(func.count()).select_from(EvaluationRun)),
        active_id=session.scalar(
            select(EvaluationRun.id).where(EvaluationRun.status.in_(["queued", "running"]))
        ),
    )


@router.post("/runs", status_code=202)
def create(body: RunInput, request: Request, session: DB):
    require_admin(session, request)
    require_csrf(request)
    if body.mode == "live":
        from app.core.config import get_settings

        if not get_settings().metis_api_key.get_secret_value():
            raise HTTPException(409, "مدل متیس هنوز در بک‌اند پیکربندی نشده است.")
    try:
        return evaluations.create(session, body)
    except evaluations.EvalConflict as error:
        raise HTTPException(409, str(error)) from None


@router.get("/runs/{identifier}")
def detail(identifier: UUID, request: Request, session: DB, baseline: UUID | None = None):
    require_admin(session, request)
    result = evaluations.detail(session, str(identifier), str(baseline) if baseline else None)
    if result is None:
        raise HTTPException(404, "اجرا پیدا نشد.")
    return result


@router.post("/runs/{identifier}/cancel", status_code=204)
def cancel(identifier: UUID, request: Request, session: DB):
    require_admin(session, request)
    require_csrf(request)
    if not evaluations.cancel(session, str(identifier)):
        raise HTTPException(404, "اجرا پیدا نشد.")
    return Response(status_code=204)


@router.post("/runs/{identifier}/reviews/{case_id}/{trial}", status_code=204)
def review(
    identifier: UUID,
    case_id: Annotated[str, Path(pattern=r"^[a-z][a-z0-9_-]{2,80}$")],
    trial: Annotated[int, Path(ge=1, le=3)],
    body: AnnotationInput,
    request: Request,
    session: DB,
):
    user, _ = require_admin(session, request)
    require_csrf(request)
    if not evaluations.save_review(session, str(identifier), case_id, trial, user.id, body):
        raise HTTPException(404, "نمونهٔ اجرا پیدا نشد.")
    return Response(status_code=204)
