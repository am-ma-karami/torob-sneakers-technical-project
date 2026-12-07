"""One read-only native tool plan; argument validation and execution stay server-owned."""

from contextlib import contextmanager
from contextvars import ContextVar

catalog_tool_enabled: ContextVar[bool] = ContextVar("catalog_tool_enabled", default=False)


@contextmanager
def catalog_tool_scope(enabled=True):
    token = catalog_tool_enabled.set(enabled)
    try:
        yield
    finally:
        catalog_tool_enabled.reset(token)
