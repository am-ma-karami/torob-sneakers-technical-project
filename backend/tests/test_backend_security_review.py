"""Adversarial regressions with synthetic streams and isolated database roles only."""
import asyncio
import gzip
import time
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest
from app.core.config import Settings, validate_runtime
from app.core.outbound import SourceResponseError, read_source, read_source_async
from app.core.security import BodyLimitMiddleware, HTTPBoundaryMiddleware
from app.embeddings.images import ImageSourceError, validate_url
from app.models.admin import AdminSession, AdminUser, LoginThrottle
from app.repositories.runtime_security import validate_runtime_role
from app.services.ai_maintenance import cleanup
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.orm import sessionmaker


@pytest.mark.parametrize("value", ["Production", "prod", "staging", "production ", ""])
def test_unknown_environment_cannot_skip_production_controls(value):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment=value)


@pytest.mark.parametrize("value", [0, -1, 1000001])
def test_http_rate_configuration_is_bounded(value):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, rate_limit=value)


def test_production_secrets_must_be_distinct():
    value = "synthetic-separate-secret-" + "x" * 32
    settings = Settings(_env_file=None, environment="production", admin_cookie_secure=True,
                        cors_origins=["https://rad.example"], ai_hash_secret=value,
                        ai_proxy_secret=value, rate_limit_backend="proxy")
    with pytest.raises(RuntimeError, match="distinct"):
        validate_runtime(settings)


def run_boundary(headers, *, middleware=HTTPBoundaryMiddleware, body=b"ok"):
    called, output = [], []
    async def application(scope, receive, send):
        called.append(True)
        await send(dict(type="http.response.start", status=200, headers=[]))
        await send(dict(type="http.response.body", body=b"ok"))
    async def receive():
        return dict(type="http.request", body=body)
    async def send(message):
        output.append(message)
    asyncio.run(middleware(application)(dict(type="http", method="POST", path="/api/search",
                headers=headers), receive, send))
    return output[0], called


@pytest.mark.parametrize("name", [b"host", b"origin", b"cookie", b"x-csrf-token",
                                   b"x-real-ip", b"x-rad-proxy-key", b"sec-fetch-site", b"content-type"])
def test_duplicate_security_headers_fail_before_application_work(name):
    value = b"testserver" if name == b"host" else b"synthetic"
    headers = [(b"host", b"testserver")] if name != b"host" else []
    response, called = run_boundary([*headers, (name, value), (name, value)])
    assert response["status"] == 400 and not called
    assert (b"cache-control", b"no-store") in response["headers"]


@pytest.mark.parametrize("value", [b"+2", b"2_0", b" 2", b"\x0b2", b"-0"])
def test_content_length_requires_ascii_decimal_framing(value):
    response, called = run_boundary([(b"content-length", value)], middleware=BodyLimitMiddleware)
    assert response["status"] == 400 and not called


def test_declared_and_actual_body_lengths_must_match():
    response, called = run_boundary([(b"content-length", b"3")], middleware=BodyLimitMiddleware)
    assert response["status"] == 400 and not called


@pytest.mark.parametrize("suffix", ["../2/photo.jpg", "%2e%2e/2/photo.jpg", "%252e%252e/2/photo.jpg",
                                     "a/../../2/photo.jpg", "x%2f..%2f..%2f2/photo.jpg"])
def test_canonical_photo_path_cannot_escape_product_identity(suffix):
    with pytest.raises(ImageSourceError):
        validate_url("https://cdn.runrepeat.com/storage/gallery/product_primary/1/" + suffix, 1)


@pytest.mark.parametrize("member", [False, True])
def test_runtime_role_rejects_replication_and_membership(store, member):
    session = store[0]
    role = "rad_test_replication_" + uuid4().hex
    schema = session.scalar(text("SELECT current_schema()"))
    session.execute(text(f'CREATE ROLE "{role}" NOLOGIN REPLICATION'))
    identity = role
    if member:
        identity = "rad_test_member_" + uuid4().hex
        session.execute(text(f'CREATE ROLE "{identity}" NOLOGIN'))
        session.execute(text(f'GRANT "{role}" TO "{identity}"'))
    session.execute(text(f'GRANT USAGE ON SCHEMA "{schema}" TO "{identity}"'))
    session.execute(text(f'SET LOCAL ROLE "{identity}"'))
    try:
        with pytest.raises(RuntimeError, match="database_role"):
            validate_runtime_role(session)
    finally:
        session.rollback()  # Rolls back both temporary roles/grants, never commits them.


def test_maintenance_bounds_auth_retention_and_preserves_active_limits(store):
    session = store[0]
    now = datetime.now(timezone.utc)
    user = AdminUser(username="synthetic", password_hash="unused", is_active=True)
    session.add(user)
    session.flush()
    for key, expiry in [("a", now - timedelta(seconds=1)), ("b", now + timedelta(hours=1))]:
        session.add(AdminSession(token_hash=key * 64, user_id=user.id, expires_at=expiry))
    for key, age in [("a", 16), ("b", 14)]:
        session.add(LoginThrottle(key=key * 64, failures=5, window_start=now - timedelta(minutes=age)))
    session.commit()
    factory = sessionmaker(session.get_bind(), expire_on_commit=False)
    report = cleanup(factory, now=now, batch=1)
    assert report["admin_sessions"] == 1 and report["admin_login_throttles"] == 1
    session.expire_all()
    assert list(session.scalars(select(AdminSession.token_hash))) == ["b" * 64]
    assert session.get(LoginThrottle, "b" * 64).failures == 5


def test_fx_advertised_oversized_body_is_rejected_without_reading(monkeypatch):
    from app.services import exchange_rates

    reads = []
    class Stream(httpx.AsyncByteStream):
        async def __aiter__(self):
            reads.append(True)
            yield b"synthetic untrusted body"
    client = httpx.AsyncClient
    def handler(request):
        return httpx.Response(200, stream=Stream(), headers={"Content-Length": "2000001"})
    monkeypatch.setattr(exchange_rates.httpx, "AsyncClient", lambda **kw: client(
        transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setattr(exchange_rates, "save_quotes", lambda quotes: pytest.fail("Unsafe quote persisted"))
    assert asyncio.run(exchange_rates.refresh_rates()) == []
    assert not reads


@pytest.mark.parametrize("encoding", ["identity", "gzip", "deflate"])
def test_source_stream_allows_bounded_valid_plain_and_compressed_content(encoding):
    import zlib
    content = b"valid product evidence" * 10
    wire = gzip.compress(content) if encoding == "gzip" else zlib.compress(content) if encoding == "deflate" else content
    response = httpx.Response(200, stream=httpx.ByteStream(wire), headers={"Content-Encoding": encoding})
    assert read_source(response, limit=1024, deadline=time.monotonic() + 2) == content


@pytest.mark.parametrize("async_mode", [False, True])
def test_compressed_source_bomb_stops_before_parsing(async_mode):
    wire = gzip.compress(b"x" * 200_000)
    class AsyncStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield wire
    stream = AsyncStream() if async_mode else httpx.ByteStream(wire)
    response = httpx.Response(200, stream=stream, headers={"Content-Encoding": "gzip"})
    with pytest.raises(SourceResponseError, match="exceeds_limit"):
        if async_mode:
            asyncio.run(read_source_async(response, limit=1000, deadline=time.monotonic() + 2))
        else:
            read_source(response, limit=1000, deadline=time.monotonic() + 2)


def test_source_chunked_stream_cannot_evade_byte_bound_or_deadline():
    consumed = []
    class Stream(httpx.SyncByteStream):
        def __iter__(self):
            for _ in range(10):
                consumed.append(True)
                yield b"x" * 65536
    with pytest.raises(SourceResponseError, match="exceeds_limit"):
        read_source(httpx.Response(200, stream=Stream()), limit=100000, deadline=time.monotonic() + 2)
    assert len(consumed) == 2
    with pytest.raises(SourceResponseError, match="deadline"):
        read_source(httpx.Response(200, stream=httpx.ByteStream(b"ok")), limit=10, deadline=0)


def test_sync_source_deadline_is_checked_between_small_network_reads(monkeypatch):
    from app.core import outbound
    clock = [0]
    monkeypatch.setattr(outbound.time, "monotonic", lambda: clock[0])
    class Drip(httpx.SyncByteStream):
        def __iter__(self):
            for tick in range(1, 5):
                clock[0] = tick
                yield b"x"
            pytest.fail("Reader buffered tiny chunks instead of enforcing its deadline")
    with pytest.raises(SourceResponseError, match="deadline"):
        read_source(httpx.Response(200, stream=Drip()), limit=100000, deadline=2)


def test_fx_total_deadline_cancels_slow_drip_stream_without_saving(monkeypatch):
    from app.services import exchange_rates
    closed = []
    class SlowStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            while True:
                await asyncio.sleep(.01)
                yield b"x"
        async def aclose(self):
            closed.append(True)
    client = httpx.AsyncClient
    monkeypatch.setattr(exchange_rates, "FETCH_DEADLINE_SECONDS", .04)
    monkeypatch.setattr(exchange_rates.httpx, "AsyncClient", lambda **kw: client(
        transport=httpx.MockTransport(lambda req: httpx.Response(200, stream=SlowStream())), **kw))
    monkeypatch.setattr(exchange_rates, "save_quotes", lambda quotes: pytest.fail("Unsafe quote persisted"))
    assert asyncio.run(exchange_rates.refresh_rates()) == []
    assert len(closed) == 4


def test_normal_framing_and_repeatable_headers_remain_accepted():
    response, called = run_boundary([(b"content-length", b"2")], middleware=BodyLimitMiddleware)
    assert response["status"] == 200 and called
    response, called = run_boundary([(b"host", b"testserver"), (b"accept", b"text/plain"),
                                     (b"accept", b"application/json")])
    assert response["status"] == 200 and called


@pytest.mark.parametrize("headers", [[(b"host", b"testserver")] + [(b"x-a", b"x")] * 128,
                                    [(b"host", b"testserver"), (b"cookie", b"x" * 32768)]])
def test_header_count_and_size_bounds_cover_early_errors(headers):
    response, called = run_boundary(headers)
    assert response["status"] == 431 and not called
    assert (b"x-frame-options", b"DENY") in response["headers"]


def test_every_protected_admin_route_rejects_anonymous_access(client):
    from app.main import app
    identifier = str(uuid4())
    seen = []
    # FastAPI may defer included routers; inspect its fully expanded API contract.
    for template, methods in app.openapi()["paths"].items():
        if not template.startswith("/api/admin/") or template.endswith("/login"):
            continue
        path = template.replace("{identifier}", identifier).replace("{case_id}", "synthetic_case").replace("{trial}", "1")
        body = ({"verdict": "accept", "relevance": 3, "faithfulness": 3, "helpfulness": 3}
                if "/reviews/" in path else {})
        for method in (value.upper() for value in methods if value in {"get", "post"}):
            response = client.request(method, path, json=body) if method == "POST" else client.request(method, path)
            assert response.status_code == 401, (method, path, response.status_code)
            assert response.headers["cache-control"] == "no-store"
            seen.append((method, path))
    assert len(seen) >= 17


@pytest.mark.parametrize("format", ["BMP", "TIFF", "GIF"])
def test_unneeded_photo_formats_are_rejected_before_decoder_use(format):
    from io import BytesIO

    from app.embeddings.images import check_image
    image = pytest.importorskip("PIL.Image")
    buffer = BytesIO()
    image.new("RGB", (40, 40)).save(buffer, format=format)
    with pytest.raises(ImageSourceError):
        check_image(buffer.getvalue())
