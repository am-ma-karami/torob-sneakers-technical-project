from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.admin_auth import validate_origin
from app.db.session import get_session
from app.services.advisor import COOKIE, token_hash
from app.services.ai_identity import SEARCH_COOKIE
from app.services.ai_jobs import JobUnavailable, explain

router = APIRouter(tags=["explanations"])


@router.post("/api/search/explanation/{identifier}")
@router.post("/api/advisor/explanation/{identifier}")
def explanation(identifier: UUID, request: Request, response: Response, session: Session = Depends(get_session)):
    validate_origin(request)
    response.headers["Cache-Control"] = "no-store"
    owner = token_hash(request.cookies.get(COOKIE if request.url.path.startswith('/api/advisor/') else SEARCH_COOKIE))
    if not owner:
        raise HTTPException(404, "توضیح پیدا نشد یا منقضی شده است.")
    try:
        from app.services.ai_runtime import request_scope
        with request_scope(session, request):
            return explain(session, owner, str(identifier))
    except OperationalError as error:
        session.rollback()
        if getattr(error.orig, 'sqlstate', None) == '55P03':
            return dict(status='running')
        raise
    except JobUnavailable:
        session.rollback()
        raise HTTPException(404, "توضیح پیدا نشد یا منقضی شده است.") from None
