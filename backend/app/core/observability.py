"""Bounded, content-free correlation and stage diagnostics; never prompt logging."""

import asyncio
import json
import logging
import math
import re
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from functools import wraps
from time import perf_counter
from uuid import uuid4

from app.core.ai_security import sensitive_context
from app.core.config import get_settings

trace: ContextVar[dict | None] = ContextVar("rad_trace", default=None)
_parents: ContextVar[tuple] = ContextVar("rad_span_parents", default=())
logger = logging.getLogger("rad.harness")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.propagate = False
FIELDS = {"stage", "status", "elapsed_ms", "error_category", "purpose", "model", "prompt_version",
          "input_tokens", "output_tokens", "input_token_upper_bound", "calls", "candidate_count",
          "returned", "fallback", "method", "route", "cache_hit", "phase", "action",
          "outcome", "admitted", "cached_input_tokens", "cache_write_tokens",
          "reasoning_output_tokens", "job_state", "hard_count", "preference_count"}


def safe_attributes(values):
    safe = {}
    for key, value in values.items():
        if key not in FIELDS or type(value) not in {str, int, float, bool, type(None)}:
            continue
        if isinstance(value, float) and not math.isfinite(value):
            continue
        if isinstance(value, str):
            if sensitive_context(value):
                continue
            value = value[:120]
        safe[key] = value
    return safe


def event(name, **values):
    current = trace.get()
    if not current:
        return
    if current["events"] >= 128:
        current["dropped_events"] += 1
        return
    current["events"] += 1
    safe = safe_attributes(values)
    if re.fullmatch(r"[a-z_]{1,48}", name):
        current["records"].append(dict(event=name, span_id=(_parents.get() or (current["root_span_id"],))[-1],
            offset_ms=round((perf_counter()-current["started_perf"])*1000, 3), **safe))
    if get_settings().ai_diagnostics_enabled:
        logger.info(json.dumps(dict(event=name, request_id=current["id"], **safe), allow_nan=False))


def link_trace(identifier):
    current = trace.get()
    if current and isinstance(identifier, str) and re.fullmatch(r"[0-9a-f]{32}", identifier) and int(identifier, 16):
        current["parent_trace_id"] = identifier


@contextmanager
def correlation():
    current = {"id": uuid4().hex, "events": 0, "root_span_id": uuid4().hex[:16],
               "spans": [], "records": [], "dropped_events": 0, "dropped_spans": 0,
               "started_perf": perf_counter(), "started_at": datetime.now(timezone.utc).isoformat(),
               "parent_trace_id": None}
    token = trace.set(current)
    parents = _parents.set(())
    try:
        yield current
    finally:
        trace.reset(token)
        _parents.reset(parents)


@contextmanager
def stage(name):
    started = perf_counter()
    status, error = "ok", None
    current = trace.get()
    span = None
    parent_token = None
    if current and len(current["spans"]) < 128:
        span = dict(span_id=uuid4().hex[:16], parent_span_id=(_parents.get() or (current["root_span_id"],))[-1],
            name=name[:80], offset_ms=round((started-current["started_perf"])*1000, 3),
            elapsed_ms=0, status="running", error_category=None)
        current["spans"].append(span)
        parent_token = _parents.set((*_parents.get(), span["span_id"]))
    elif current:
        current["dropped_spans"] += 1
    try:
        yield
    except asyncio.CancelledError:
        status, error = "cancelled", "CancelledError"
        raise
    except Exception as exc:
        status = "error"
        code = getattr(exc, "code", None)
        error = code if isinstance(code, str) and re.fullmatch(r"[A-Z][A-Z0-9_]{0,59}", code) else type(exc).__name__
        raise
    finally:
        if span is not None:
            span.update(status=status, error_category=error, elapsed_ms=round((perf_counter()-started)*1000, 3))
        event("ai_stage", stage=name, status=status, error_category=error,
              elapsed_ms=round((perf_counter() - started) * 1000, 2))
        if parent_token is not None:
            _parents.reset(parent_token)


def timed(name):
    def decorate(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            with stage(name):
                return function(*args, **kwargs)
        return wrapped
    return decorate


class CorrelationMiddleware:
    def __init__(self, app, on_complete=None):
        self.app = app
        self.on_complete = on_complete

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        with correlation() as current:
            status = 500
            response_started = False
            cancelled = False
            started = perf_counter()

            async def correlated_send(message):
                nonlocal status, response_started
                if message["type"] == "http.response.start":
                    response_started = True
                    status = message["status"]
                    headers = [(k, v) for k, v in message.get("headers", []) if k.lower() != b"x-request-id"]
                    message = dict(message, headers=[*headers, (b"x-request-id", current["id"].encode())])
                await send(message)

            try:
                await self.app(scope, receive, correlated_send)
            except asyncio.CancelledError:
                cancelled = True
                if not response_started:
                    status = 0  # No response status was sent; never invent an HTTP code.
                event("ai_outcome", outcome="cancelled", error_category="CancelledError")
                raise
            finally:
                route = getattr(scope.get("route"), "path", "unmatched")
                event("http_request", method=scope["method"], route=route, status=status,
                      elapsed_ms=round((perf_counter() - started) * 1000, 2))
                operation = ("search" if scope["path"] == "/api/search" else
                    "advisor" if scope["path"] == "/api/advisor/turn" else
                    "explanation" if re.fullmatch(r"/api/(?:advisor|search)/explanation/[^/]+", scope["path"]) else None)
                if operation and scope["method"] == "POST" and self.on_complete and get_settings().ai_observability_enabled:
                    record = {k: v for k, v in current.items() if k not in {"started_perf", "events"}}
                    record.update(operation=operation, route=route, http_status=status, cancelled=cancelled,
                        elapsed_ms=round((perf_counter()-started)*1000, 3))
                    # The sink uses an independent bounded transaction after response delivery.
                    try:
                        await asyncio.to_thread(self.on_complete, record)
                    except Exception as error:
                        logger.warning("trace sink unavailable type=%s", type(error).__name__)
