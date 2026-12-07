"""Synthetic, local-only HTTP adversarial contracts; no paid models or real secrets."""
import asyncio
from pathlib import Path

import pytest
from app.core.admin_auth import validate_origin
from app.core.config import Settings, get_settings, validate_runtime
from app.core.security import BodyLimitMiddleware, client_address
from app.main import app
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import SecretStr
from starlette.requests import Request


def request(host="untrusted.example", origin="http://untrusted.example"):
    return Request(dict(type="http", method="POST", scheme="http", path="/api/search",
                        headers=[(b"host", host.encode()), (b"origin", origin.encode())], server=(host, 80)))


def test_host_header_cannot_authorize_its_own_origin():
    with pytest.raises(HTTPException) as error:
        validate_origin(request())
    assert error.value.status_code == 403


def test_configured_origin_is_accepted_and_no_origin_api_clients_remain_supported():
    validate_origin(request("127.0.0.1", get_settings().cors_origins[0]))
    validate_origin(Request(dict(type="http", headers=[])))


@pytest.mark.parametrize("host", ["127.0.0.1:8000", "localhost:8000", "[::1]:8000"])
def test_loopback_health_remains_available(host):
    assert TestClient(app).get("/api/health", headers={"Host": host}).status_code == 200


def test_proxy_ip_requires_matching_key_and_valid_ip(monkeypatch):
    secret = "synthetic-proxy-" + "z" * 32
    monkeypatch.setattr(get_settings(), "ai_proxy_secret", SecretStr(secret))
    def peer(key, value):
        return client_address(Request(dict(type="http", client=("127.0.0.1", 1234),
            headers=[(b"x-rad-proxy-key", key.encode("latin1")), (b"x-real-ip", value.encode())])))
    assert peer("wrong", "192.0.2.17") == "127.0.0.1"
    assert peer("é", "192.0.2.17") == "127.0.0.1"
    assert peer(secret, "192.0.2.17") == "192.0.2.17"
    assert peer(secret, "malformed") == "127.0.0.1"


@pytest.mark.parametrize("host", ["untrusted.example", "localhost.untrusted.example", "evil.localhost"])
def test_unconfigured_hosts_are_rejected_before_application_work(host):
    response = TestClient(app).get("/api/health", headers={"Host": host})
    assert response.status_code == 400


def test_forged_same_host_origin_cannot_reach_paid_search(monkeypatch):
    monkeypatch.setattr("app.services.search.search", lambda *a, **k: pytest.fail("untrusted host reached search"))
    response = TestClient(app).post("/api/search", json={"q": "walking shoes"},
                                   headers={"Host": "untrusted.example", "Origin": "http://untrusted.example"})
    assert response.status_code in (400, 403)


@pytest.mark.parametrize("path,kwargs,code", [
    ("/api/health", {}, 200),
    ("/api/unknown-path", {}, 404),
    ("/api/search", {"method": "POST", "json": {"q": "x" * 17000}}, 413),
])
def test_security_headers_cover_success_and_early_errors(path, kwargs, code):
    method = kwargs.pop("method", "GET")
    response = TestClient(app).request(method, path, **kwargs)
    assert response.status_code == code
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"
    assert "camera=()" in response.headers["permissions-policy"]


def test_internal_errors_do_not_leak_context_and_keep_security_headers(client, monkeypatch):
    def broken(*args):
        raise RuntimeError("synthetic-private-exception-context")
    monkeypatch.setattr("app.repositories.catalog.CatalogRepository.catalog", broken)
    response = TestClient(app, raise_server_exceptions=False).get("/api/catalog")
    assert response.status_code == 500
    assert "private-exception" not in response.text
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"


def run_body(headers, messages, *, delayed=False):
    output = []
    called = []
    async def application(scope, receive, send):
        called.append(True)
        await send(dict(type="http.response.start", status=200, headers=[]))
        await send(dict(type="http.response.body", body=b"ok"))
    async def receive():
        if delayed:
            await asyncio.sleep(1)
        return messages.pop(0)
    async def send(message):
        output.append(message)
    middleware = BodyLimitMiddleware(application)
    middleware.read_timeout = 0.01 if delayed else 10
    async def invoke():
        await asyncio.wait_for(middleware(dict(type="http", method="POST", headers=headers), receive, send), .2)
    asyncio.run(invoke())
    return output[0]["status"], called


@pytest.mark.parametrize("headers", [
    [(b"content-length", b"1"), (b"content-length", b"2")],
    [(b"content-length", b"1"), (b"transfer-encoding", b"chunked")],
])
def test_ambiguous_request_framing_rejected(headers):
    status, called = run_body(headers, [dict(type="http.request", body=b"a")])
    assert status == 400 and not called


def test_normal_body_and_size_boundary():
    assert run_body([(b"content-length", b"2")], [dict(type="http.request", body=b"ok")])[0] == 200
    status, called = run_body([], [dict(type="http.request", body=b"x" * 16385)])
    assert status == 413 and not called


def test_body_buffer_has_an_event_count_bound_even_for_empty_chunks():
    messages = [dict(type="http.request", body=b"", more_body=True) for _ in range(1100)]
    messages.append(dict(type="http.request", body=b"", more_body=False))
    status, called = run_body([], messages)
    assert status == 413 and not called


def test_body_read_has_a_deadline():
    status, called = run_body([], [dict(type="http.request", body=b"", more_body=False)], delayed=True)
    assert status == 408 and not called


def test_proxy_mode_rejects_direct_api_access_without_trusted_key(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "rate_limit_backend", "proxy")
    monkeypatch.setattr(settings, "ai_proxy_secret", SecretStr("synthetic-proxy-" + "z" * 32))
    monkeypatch.setattr("app.repositories.catalog.CatalogRepository.catalog", lambda *a: pytest.fail("bypassed edge"))
    response = TestClient(app).get("/api/catalog")
    assert response.status_code == 403


@pytest.mark.parametrize("origin", ["http://rad.example", "*", "null", "https://rad.example/path", "https://user@rad.example", "https://rad.example?query=1"])
def test_production_requires_explicit_https_origins(origin):
    settings = Settings(_env_file=None, environment="production", admin_cookie_secure=True,
                        ai_hash_secret="synthetic-" * 5, cors_origins=[origin])
    with pytest.raises((RuntimeError, ValueError)):
        validate_runtime(settings)


def test_production_proxy_requires_shared_secret():
    settings = Settings(_env_file=None, environment="production", admin_cookie_secure=True,
                        ai_hash_secret="synthetic-" * 5, cors_origins=["https://rad.example"],
                        rate_limit_backend="proxy", ai_proxy_secret="")
    with pytest.raises(RuntimeError, match="proxy_secret"):
        validate_runtime(settings)


@pytest.mark.parametrize("unsafe", [True, None])
def test_production_role_guard_fails_closed(unsafe):
    from types import SimpleNamespace

    from app.repositories.runtime_security import validate_runtime_role
    with pytest.raises(RuntimeError, match="database_role"):
        validate_runtime_role(SimpleNamespace(scalar=lambda statement: unsafe))


def test_production_role_guard_accepts_only_explicit_safe_result():
    from types import SimpleNamespace

    from app.repositories.runtime_security import validate_runtime_role
    validate_runtime_role(SimpleNamespace(scalar=lambda statement: False))


def test_role_guard_sql_rejects_owner_and_accepts_restricted_role(store):
    from app.repositories.runtime_security import validate_runtime_role
    from sqlalchemy import text
    session = store[0]
    with pytest.raises(RuntimeError, match="database_role"):
        validate_runtime_role(session)
    # SET LOCAL changes only this test transaction; no role or catalog data is altered.
    session.execute(text("SET LOCAL ROLE pg_read_all_data"))
    try:
        validate_runtime_role(session)
    finally:
        session.execute(text("RESET ROLE"))


def test_nginx_does_not_drop_security_headers_in_nested_header_contexts():
    root = Path(__file__).resolve().parents[2]
    config = (root / "frontend/nginx.conf").read_text()
    # Each context with its own add_header must explicitly import the shared policy.
    for location in ("location @rate_limited", "location /assets/"):
        block = config.split(location, 1)[1].split("}", 1)[0]
        assert "include /etc/nginx/security-headers.conf;" in block
