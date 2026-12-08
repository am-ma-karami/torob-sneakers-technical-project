import asyncio
import logging
import time
from collections import OrderedDict, deque
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.gzip import GZipMiddleware

from app.api.admin import router as admin_router
from app.api.advisor import router as advisor_router
from app.api.evaluations import router as evaluations_router
from app.api.explanations import router as explanations_router
from app.api.observability import router as observability_router
from app.api.pages import router as pages_router
from app.api.routes import router
from app.core.ai_security import SensitiveAIContext
from app.core.config import get_settings, validate_runtime
from app.core.observability import CorrelationMiddleware
from app.core.security import SECURITY_HEADERS, BodyLimitMiddleware, HTTPBoundaryMiddleware, trusted_proxy
from app.services.ai_runtime import AIQuotaExceeded
from app.services.catalog import NotFound
from app.services.observability import persist as persist_trace

settings = get_settings()


@asynccontextmanager
async def lifespan(app):
    from app.services.ai_maintenance import maintenance_loop

    validate_runtime(settings)
    if settings.semantic_required:
        from app.embeddings.runtime import initialize
        initialize()  # Local pinned encoders only; fail startup before serving degraded AI.
    if settings.environment == "production":
        from app.db.session import SessionLocal
        from app.repositories.runtime_security import validate_runtime_role
        with SessionLocal() as session:
            validate_runtime_role(session)
    from app.services.observability import runtime_version

    runtime_version()  # Fingerprint this loaded runtime before the first request.
    from app.services.exchange_rates import refresh_loop

    task = asyncio.create_task(refresh_loop()) if settings.fx_auto_refresh else None
    maintenance = asyncio.create_task(maintenance_loop())
    from app.evaluations.runner import worker_loop
    evaluation = asyncio.create_task(worker_loop()) if settings.evaluation_worker_enabled else None
    try:
        yield
    finally:
        if evaluation:
            evaluation.cancel()
            with suppress(asyncio.CancelledError):
                await evaluation
        maintenance.cancel()
        with suppress(asyncio.CancelledError):
            await maintenance
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


app = FastAPI(
    title="RAD · Footwear atlas",
    version="0.1.0",
    docs_url="/api/docs" if settings.environment == "development" else None,
    openapi_url="/api/openapi.json" if settings.environment == "development" else None,
    redoc_url=None,
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(BodyLimitMiddleware)
app.add_middleware(CorrelationMiddleware, on_complete=persist_trace)

windows: OrderedDict[str, deque] = OrderedDict()


@app.middleware("http")
async def controls(request: Request, call_next):
    if (settings.rate_limit_backend == "proxy" and request.url.path.startswith("/api/")
            and request.url.path not in ("/api/health", "/api/ready") and not trusted_proxy(request)):
        return JSONResponse({"error": {"code": "untrusted_proxy", "message": "Trusted edge required"}}, 403)
    if len(request.url.query) > 8192:
        return JSONResponse(
            {"error": {"code": "request_too_large", "message": "Request exceeds size limit"}}, 413
        )
    # Production quotas live at the unexposed backend's nginx edge, shared by workers.
    # Development uses the actual peer; arbitrary forwarded headers are never trusted here.
    if settings.rate_limit_backend == "memory" and request.url.path not in ("/api/health", "/api/ready"):
        host = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = windows.setdefault(host, deque())
        windows.move_to_end(host)
        if len(windows) > 4096:
            windows.popitem(last=False)
        while window and window[0] < now - 60:
            window.popleft()
        if len(window) >= settings.rate_limit:
            return JSONResponse(
                {"error": {"code": "rate_limited", "message": "Please retry in a minute"}},
                429,
                headers={"Retry-After": "60"},
            )
        window.append(now)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if request.url.path.startswith(("/api/admin/", "/api/advisor/")):
        response.headers["Cache-Control"] = "no-store"
    return response


app.add_middleware(HTTPBoundaryMiddleware)


@app.exception_handler(StarletteHTTPException)
async def http_error(request, exc):
    return JSONResponse(
        {"error": {"code": "http_error", "message": str(exc.detail)}}, exc.status_code, headers=exc.headers
    )


@app.exception_handler(NotFound)
async def not_found(request, exc):
    return JSONResponse({"error": {"code": "not_found", "message": str(exc)}}, 404)


@app.exception_handler(SensitiveAIContext)
async def sensitive_ai_context(request, exc):
    from app.core.observability import event
    event("ai_outcome", outcome="blocked_sensitive_input", error_category="SensitiveAIContext")
    return JSONResponse({"error": {"code": "sensitive_ai_context",
        "message": "این پیام شامل اطلاعات حساسی مثل کلید یا توکن است؛ آن بخش را حذف کن و دوباره بفرست."}},
        422, headers={"Cache-Control": "no-store"})


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    errors = [{"field": ".".join(map(str, e["loc"])), "message": e["msg"]} for e in exc.errors()]
    return JSONResponse(
        {"error": {"code": "validation_error", "message": "Invalid input", "details": errors}}, 422
    )


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    logging.getLogger("rad").error("Database operation failed: %s", type(exc).__name__)
    return JSONResponse(
        {"error": {"code": "database_unavailable", "message": "Catalog temporarily unavailable"}}, 503
    )


@app.exception_handler(Exception)
async def unexpected(request, exc):
    logging.getLogger("rad").error("Request failed: %s", type(exc).__name__)
    return JSONResponse({"error": {"code": "internal_error", "message": "Unexpected error"}}, 500,
                        headers={**SECURITY_HEADERS, "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"})


app.include_router(router)
app.include_router(pages_router)
app.include_router(admin_router)

app.include_router(advisor_router)
app.include_router(explanations_router)


@app.exception_handler(AIQuotaExceeded)
async def ai_quota(request, exc):
    return JSONResponse({"error": {"code": "ai_rate_limited", "message": str(exc)}}, 429,
                        headers={"Retry-After": "60"})

app.include_router(evaluations_router)
app.include_router(observability_router)
