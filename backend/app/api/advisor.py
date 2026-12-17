from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.admin_auth import validate_origin
from app.core.config import get_settings
from app.db.session import get_session
from app.models.advisor import AdvisorSession
from app.schemas.advisor import AdvisorTurn
from app.services import advisor
from app.services.advisor_graph import InvalidTurn
from app.services.search_intent import IntentNeedsClarification, IntentUnavailable

router = APIRouter(prefix="/api/advisor", tags=["advisor"])
Database = Annotated[Session, Depends(get_session)]


@router.get("/session")
def current(request: Request, response: Response, session: Database):
    validate_origin(request)
    row, token = advisor.get_or_create(session, request.cookies.get(advisor.COOKIE))
    response.headers["Cache-Control"] = "no-store"
    if token:
        response.set_cookie(advisor.COOKIE, token, max_age=advisor.TTL_SECONDS,
                            httponly=True, secure=get_settings().environment == "production",
                            samesite="strict", path="/api/advisor")
    return advisor.public(row, session)


@router.post("/turn")
def advance(body: AdvisorTurn, request: Request, response: Response, session: Database):
    validate_origin(request)
    response.headers["Cache-Control"] = "no-store"
    try:
        from app.services.ai_runtime import request_scope
        with request_scope(session, request):
            from time import monotonic

            from app.services.product_metrics import record
            started=monotonic()
            result=advisor.turn(session, request.cookies.get(advisor.COOKIE), body)
            state=session.get(AdvisorSession,advisor.token_hash(request.cookies.get(advisor.COOKIE)))
            record(session,request,response,(result.get('result') or {}).get('items',[]),kind='advisor',
                   duration_ms=(monotonic()-started)*1000,operation=str(body.request_id)+str(advisor.token_hash(request.cookies.get(advisor.COOKIE))),
                   outcome='result' if result.get('phase')=='results' else 'clarification',
                   clarification_count=state.state.get('clarification_count') if state else None)
            return result
    except advisor.AdvisorRecovery as error:
        session.rollback()
        return JSONResponse({"error": {"code": "advisor_operation_" + error.status,
            "message": str(error), "recovery": {"status": error.status,
            "action": error.recovery, "operation_id": error.operation, "session": error.state}}},
            status_code=error.http_status,
            headers={"Cache-Control": "no-store"})
    except advisor.AdvisorExpired as error:
        session.rollback()
        raise HTTPException(410, str(error)) from None
    except (advisor.AdvisorStateConflict, InvalidTurn) as error:
        session.rollback()
        raise HTTPException(409, str(error)) from None
    except IntentNeedsClarification:
        session.rollback()
        raise HTTPException(422, "برداشت مدل از بخشی از درخواستت قابل تأیید نبود؛ نیازهای قبلی حفظ شده‌اند. لطفاً آن بخش را روشن‌تر بنویس.") from None
    except IntentUnavailable:
        session.rollback()
        raise HTTPException(503, "بررسی هوشمند موقتاً در دسترس نیست؛ نیازهای قبلی حفظ شده‌اند. دوباره تلاش کن.") from None
    except OperationalError as error:
        session.rollback()
        if getattr(error.orig, "sqlstate", None) == "55P03":
            raise HTTPException(409, "پیام قبلی هنوز در حال بررسی است؛ کمی بعد دوباره تلاش کن.") from None
        raise
