"""Bound API request bodies before JSON parsing, including chunked requests."""

import asyncio
import hmac
import ipaddress
import re
from collections import deque
from urllib.parse import urlsplit

from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import get_settings

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
    "Cache-Control": "no-store",
}
PAGE_CSP = ("default-src 'self'; img-src 'self' https: data:; font-src 'self'; "
            "style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'")


def trusted_proxy(request):
    secret = get_settings().ai_proxy_secret.get_secret_value()
    return bool(secret and hmac.compare_digest(request.headers.get("x-rad-proxy-key", "").encode(), secret.encode()))


def client_address(request):
    """Only our authenticated edge may supply an IP used by admission/throttles."""
    if trusted_proxy(request):
        try:
            return str(ipaddress.ip_address(request.headers.get("x-real-ip", "")))
        except ValueError:
            pass
    return request.client.host if request.client else "unknown"


class HTTPBoundaryMiddleware:
    """Wrap early responses too; request Host never grants origin authority."""
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        settings = get_settings()
        hosts = {urlsplit(origin).hostname for origin in settings.cors_origins}
        # Direct loopback health probes remain possible without a public edge.
        allowed = {"localhost", "127.0.0.1", "[::1]"}
        allowed.update(f"[{host}]" if ":" in host else host for host in hosts if host)
        if settings.environment == "development":
            allowed.add("testserver")

        async def secured_send(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                policy = dict(SECURITY_HEADERS)
                if (b"referrer-policy", b"no-referrer") in headers:
                    policy["Referrer-Policy"] = "no-referrer"  # Purchase redirects deliberately omit attribution.
                if scope.get("path", "").startswith("/api/"):
                    policy["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
                    if scope.get("path", "").startswith("/api/pages/"):
                        policy["Content-Security-Policy"] = PAGE_CSP
                    if scope.get("path") == "/api/docs":
                        policy.pop("Content-Security-Policy")  # Development Swagger needs its own assets.
                names = {key.lower().encode() for key in policy}
                message["headers"] = [(k, v) for k, v in headers if k.lower() not in names]
                message["headers"].extend((k.lower().encode(), v.encode()) for k, v in policy.items())
            await send(message)

        # Ambiguous authority/session headers must not acquire different meanings
        # at the edge, ASGI server and application. Ordinary repeatable headers stay valid.
        singletons = {b"host", b"origin", b"cookie", b"x-csrf-token", b"x-real-ip",
                      b"x-rad-proxy-key", b"sec-fetch-site", b"content-type",
                      b"content-length", b"transfer-encoding"}
        seen = set()
        raw_headers = scope.get("headers", [])
        if len(raw_headers) > 128 or sum(len(k) + len(v) for k, v in raw_headers) > 32768:
            return await JSONResponse({"error": {"code": "headers_too_large", "message": "Request headers exceed limit"}}, 431)(scope, receive, secured_send)
        for key, _ in raw_headers:
            key = key.lower()
            if key in singletons:
                if key in seen:
                    return await JSONResponse({"error": {"code": "ambiguous_headers", "message": "Ambiguous request headers"}}, 400)(scope, receive, secured_send)
                seen.add(key)

        await TrustedHostMiddleware(self.app, allowed_hosts=sorted(allowed), www_redirect=False)(
            scope, receive, secured_send
        )


class BodyLimitMiddleware:
    def __init__(self, app: ASGIApp, max_bytes: int = 16384):
        self.app = app
        self.max_bytes = max_bytes
        self.read_timeout = 10.0
        self.max_messages = 1024

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        raw_headers = scope.get("headers", [])
        headers = {k.lower(): v for k, v in raw_headers}
        lengths = [v for k, v in raw_headers if k.lower() == b"content-length"]
        if len(lengths) > 1 or (lengths and b"transfer-encoding" in headers):
            return await JSONResponse({"error": {"code": "invalid_length", "message": "Ambiguous request framing"}}, 400)(scope, receive, send)
        try:
            length = headers.get(b"content-length", b"0")
            if not re.fullmatch(rb"[0-9]{1,20}", length):
                raise ValueError
            declared = int(length)
        except ValueError:
            return await JSONResponse(
                {"error": {"code": "invalid_length", "message": "Invalid content length"}}, 400
            )(scope, receive, send)
        if declared > self.max_bytes:
            return await self.reject(scope, receive, send)
        if scope.get("method") in ["POST", "PUT", "PATCH"]:
            messages: deque[Message] = deque()
            size = 0
            deadline = asyncio.get_running_loop().time() + self.read_timeout
            while True:
                try:
                    message = await asyncio.wait_for(receive(), max(0, deadline - asyncio.get_running_loop().time()))
                except TimeoutError:
                    return await JSONResponse({"error": {"code": "request_timeout", "message": "Request body timed out"}}, 408)(scope, receive, send)
                messages.append(message)
                if len(messages) > self.max_messages:
                    return await self.reject(scope, receive, send)
                if message["type"] == "http.disconnect":
                    return
                size += len(message.get("body", b""))
                if size > self.max_bytes:
                    return await self.reject(scope, receive, send)
                if not message.get("more_body", False):
                    break
            if lengths and size != declared:
                return await JSONResponse({"error": {"code": "invalid_length", "message": "Body length does not match framing"}}, 400)(scope, receive, send)

            async def buffered_receive():
                return messages.popleft() if messages else await receive()

            return await self.app(scope, buffered_receive, send)
        return await self.app(scope, receive, send)

    async def reject(self, scope, receive, send):
        await JSONResponse(
            {"error": {"code": "request_too_large", "message": "Request exceeds size limit"}}, 413
        )(scope, receive, send)
