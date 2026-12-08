"""The external HTTPS gate rejects green-but-degraded and soft404 deployments."""

import importlib.util
from pathlib import Path

import httpx
import pytest

spec = importlib.util.spec_from_file_location(
    "release_smoke", Path(__file__).resolve().parents[2] / "scripts/release_smoke.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def response(request, *, degraded=False, soft404=False):
    path = request.url.path
    headers = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Content-Security-Policy": "script-src 'self'",
    }
    if path == "/api/ready":
        return httpx.Response(
            200,
            headers=headers,
            json={
                "status": "ready",
                "shoes": 1,
                "semantic": {"required": True, "status": "unchecked" if degraded else "ready"},
            },
        )
    if path == "/api/shoes/test-shoe":
        return httpx.Response(200, headers=headers, json={"summary": {"name": "Test Shoe"}})
    if path == "/shoes/test-shoe":
        return httpx.Response(
            200,
            headers=headers,
            text='<title>Test Shoe | راد</title><link href="https://rad.example/shoes/test-shoe">',
        )
    if path == "/this-route-must-not-exist":
        return httpx.Response(200 if soft404 else 404, headers=headers, text="noindex,follow")
    if path == "/robots.txt":
        return httpx.Response(
            200,
            headers={**headers, "content-type": "text/plain"},
            text="Sitemap: https://rad.example/sitemap.xml",
        )
    if path == "/sitemap.xml":
        return httpx.Response(
            200, headers=headers, text='<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"/>'
        )
    return httpx.Response(200, headers=headers, json={"status": "ok"})


def test_release_smoke_accepts_verified_contract_without_network():
    assert (
        module.verify("https://rad.example", "test-shoe", transport=httpx.MockTransport(response))[
            "paid_calls"
        ]
        == 0
    )


@pytest.mark.parametrize(
    "url", ["http://rad.example", "https://user:password@rad.example", "https://rad.example/other"]
)
def test_release_smoke_refuses_unsafe_targets_before_network(url):
    with pytest.raises(ValueError, match="https_origin"):
        module.verify(url, "test-shoe")


@pytest.mark.parametrize("kind", ["degraded", "soft404"])
def test_release_smoke_rejects_misleading_success(kind):
    transport = httpx.MockTransport(lambda req: response(req, **{kind: True}))
    with pytest.raises(ValueError, match="not_ready|unexpected_http_status"):
        module.verify("https://rad.example", "test-shoe", transport=transport)


def test_rootless_model_export_does_not_change_private_source_inode(tmp_path):
    import hashlib
    import json
    import os
    import stat

    path = Path(__file__).resolve().parents[2] / "scripts/prepare_model_export.py"
    spec = importlib.util.spec_from_file_location("prepare_model_export", path)
    exporter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(exporter)
    source = tmp_path / "private-weight"
    source.write_bytes(b"public model with private cache permissions")
    source.chmod(0o600)
    root = tmp_path / "export"
    (root / "model").mkdir(parents=True)
    (root / "e5").mkdir()
    for name in ["model/weights", "e5/weights"]:
        os.link(source, root / name)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    (root / "manifest.json").write_text(
        json.dumps({"version": 1, "files": {"model/weights": digest, "e5/weights": digest}})
    )
    exporter.prepare(root)
    assert stat.S_IMODE(source.stat().st_mode) == 0o600
    for name in ["model/weights", "e5/weights"]:
        assert (root / name).stat().st_ino != source.stat().st_ino
        assert (root / name).stat().st_mode & stat.S_IROTH
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest
    assert root.stat().st_mode & stat.S_IXOTH
