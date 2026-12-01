"""Bounded, content-free correlation and stage diagnostics; never prompt logging."""

import json
import logging
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from time import perf_counter
from uuid import uuid4

from app.core.config import get_settings

trace: ContextVar[dict | None] = ContextVar("rad_trace", default=None)
logger = logging.getLogger("rad.harness")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.propagate = False
FIELDS = {"stage", "status", "elapsed_ms", "error_category", "purpose", "model", "prompt_version",
          "input_tokens", "output_tokens", "input_token_upper_bound", "calls", "candidate_count",
          "returned", "fallback", "method", "route", "cache_hit"}


def event(name, **values):
    current = trace.get()
    if not get_settings().ai_diagnostics_enabled or not current or current["events"] >= 128:
        return
    current["events"] += 1
    safe = {k: v for k, v in values.items() if k in FIELDS and type(v) in {str, int, float, bool, type(None)}}
    safe = {k: v[:120] if isinstance(v, str) else v for k, v in safe.items()}
    logger.info(json.dumps(dict(event=name, request_id=current["id"], **safe), allow_nan=False))


@contextmanager
def correlation():
    current = {"id": uuid4().hex, "events": 0}
    token = trace.set(current)
    try:
        yield current
    finally:
        trace.reset(token)


@contextmanager
def stage(name):
    started = perf_counter()
    status, error = "ok", None
    try:
        yield
    except Exception as exc:
        status = "error"
        error = getattr(exc, "code", type(exc).__name__)
        raise
    finally:
        event("ai_stage", stage=name, status=status, error_category=error,
              elapsed_ms=round((perf_counter() - started) * 1000, 2))


def timed(name):
    def decorate(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            with stage(name):
                return function(*args, **kwargs)
        return wrapped
    return decorate


class CorrelationMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        with correlation() as current:
            status = 500
            started = perf_counter()

            async def correlated_send(message):
                nonlocal status
                if message["type"] == "http.response.start":
                    status = message["status"]
                    headers = [(k, v) for k, v in message.get("headers", []) if k.lower() != b"x-request-id"]
                    message = dict(message, headers=[*headers, (b"x-request-id", current["id"].encode())])
                await send(message)

            try:
                await self.app(scope, receive, correlated_send)
            finally:
                route = getattr(scope.get("route"), "path", "unmatched")
                event("http_request", method=scope["method"], route=route, status=status,
                      elapsed_ms=round((perf_counter() - started) * 1000, 2))
