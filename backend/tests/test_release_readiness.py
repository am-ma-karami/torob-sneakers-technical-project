"""Release boundaries: no provider, model download or shared database writes."""
import hashlib
import json
from types import SimpleNamespace

import pytest
from app.core.config import get_settings
from app.embeddings import runtime
from app.services import search


@pytest.fixture
def model_state(monkeypatch):
    runtime.initialize.cache_clear()
    monkeypatch.setattr(runtime, '_ready', False)
    yield
    runtime.initialize.cache_clear()


def test_required_semantic_runtime_rejects_missing_assets_before_model_use(tmp_path, monkeypatch, model_state):
    monkeypatch.setattr(get_settings(), 'semantic_required', True)
    monkeypatch.setattr(get_settings(), 'embedding_cache_dir', tmp_path)
    monkeypatch.setattr(search, 'query_vector', lambda _: pytest.fail('must validate assets first'))
    with pytest.raises(RuntimeError, match='semantic_runtime_unavailable'):
        runtime.initialize()
    assert runtime.readiness() == dict(required=True, status='unchecked')


def test_verified_manifest_rejects_changed_weights_and_escape(tmp_path):
    for directory in ['model', 'e5']:
        (tmp_path / directory).mkdir()
        (tmp_path / directory / 'weights').write_bytes(b'pinned')
    digest = hashlib.sha256(b'pinned').hexdigest()
    manifest = dict(version=1, files={'model/weights': digest, 'e5/weights': digest})
    path = tmp_path / 'manifest.json'
    path.write_text(json.dumps(manifest))
    runtime.verify_manifest(tmp_path)
    (tmp_path / 'model/weights').write_bytes(b'changed')
    with pytest.raises(ValueError, match='checksum'):
        runtime.verify_manifest(tmp_path)
    manifest['files'] = {'../outside': digest, 'e5/weights': digest}
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match='path'):
        runtime.verify_manifest(tmp_path)


def test_readiness_does_not_run_encoders_and_requires_successful_warmup(monkeypatch, model_state):
    monkeypatch.setattr(get_settings(), 'semantic_required', True)
    monkeypatch.setattr(runtime, 'verify_manifest', lambda _: None)
    calls = []
    monkeypatch.setattr(search, 'query_vector', lambda _: calls.append('clip') or [0.] * 512)
    monkeypatch.setattr(search, 'text_query_vector', lambda _: calls.append('e5') or [0.] * 384)
    from app.api.routes import ready
    repo = SimpleNamespace(session=SimpleNamespace(execute=lambda _: None), count=lambda: 4)
    response = SimpleNamespace(status_code=200)
    assert ready(repo, response)['status'] == 'unavailable'
    assert response.status_code == 503 and calls == []
    runtime.initialize()
    response.status_code = 200
    assert ready(repo, response)['semantic']['status'] == 'ready'
    assert calls == ['clip', 'e5']
    ready(repo, response)
    assert calls == ['clip', 'e5']


def test_public_html_has_real_status_safe_metadata_and_noindex(client, tmp_path, monkeypatch):
    template = tmp_path / 'index.html'
    template.write_text('<html><head><title>shell</title><meta name="description" content="old"></head><body><div id="root"></div><script src="/assets/app.js"></script></body></html>')
    monkeypatch.setattr(get_settings(), 'frontend_shell_path', template)
    monkeypatch.setattr(get_settings(), 'public_site_url', 'https://rad.example')
    response = client.get('/api/pages/shoes/adidas-adizero-evo-sl', headers={'Host':'testserver'})
    assert response.status_code == 200 and 'adidas Adizero EVO SL | راد' in response.text
    assert '<link rel="canonical" href="https://rad.example/shoes/adidas-adizero-evo-sl">' in response.text
    assert "script-src 'self'" in response.headers['content-security-policy']
    for path in ['/api/pages/not-a-page', '/api/pages/shoes/nonexistent']:
        response = client.get(path)
        assert response.status_code == 404
        assert 'noindex,follow' in response.text
    assert 'noindex,follow' in client.get('/api/pages/admin').text
    assert client.get('/api/pages/shoes/%3Cscript%3E').status_code == 404
    assert '<script>alert' not in client.get('/api/pages/%3Cscript%3Ealert').text


def test_robots_and_sitemap_use_configured_origin_only(client, monkeypatch):
    monkeypatch.setattr(get_settings(), 'public_site_url', 'https://rad.example')
    response = client.get('/api/robots.txt')
    assert response.status_code == 200 and 'Sitemap: https://rad.example/sitemap.xml' in response.text
    response = client.get('/api/sitemap.xml')
    assert response.status_code == 200 and response.headers['content-type'].startswith('application/xml')
    from xml.etree import ElementTree as ET
    urls = [e.text for e in ET.fromstring(response.content).iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    assert len(urls) == 9  # Five public index pages + four fixture products.
    assert all(url.startswith('https://rad.example/') for url in urls)
    assert not any('/admin' in url or '/finder' in url for url in urls)


def test_missing_shell_fails_closed_instead_of_wrong_http_success(client, tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), 'frontend_shell_path', tmp_path / 'missing')
    assert client.get('/api/pages/').status_code == 503


def test_model_export_is_atomic_and_preserves_cache_on_copy_failure(tmp_path, monkeypatch):
    from app.embeddings.spec import MODEL_NAME, MODEL_REVISION
    cache = tmp_path / 'cache'
    snapshot = cache / 'model' / ('models--' + MODEL_NAME.replace('/', '--')) / 'snapshots' / MODEL_REVISION
    snapshot.mkdir(parents=True)
    (snapshot / 'weights').write_bytes(b'pinned')
    (cache / 'e5').mkdir()
    (cache / 'e5/weights').write_bytes(b'pinned')
    monkeypatch.setattr(get_settings(), 'embedding_cache_dir', cache)
    monkeypatch.setattr(runtime, 'initialize', lambda: {})
    destination = tmp_path / 'serving'
    original = runtime.shutil.copytree
    def fail(*args, **kwargs):
        raise OSError('synthetic_disk_full')
    monkeypatch.setattr(runtime.shutil, 'copytree', fail)
    with pytest.raises(OSError, match='synthetic_disk_full'):
        runtime.export(destination)
    assert not destination.exists() and not list(tmp_path.glob('.model-export-*'))
    assert (snapshot / 'weights').read_bytes() == b'pinned'
    monkeypatch.setattr(runtime.shutil, 'copytree', original)
    assert runtime.export(destination, link=True)['status'] == 'exported'
    runtime.verify_manifest(destination)


def test_evidence_page_resolves_exact_product_and_stays_noindex(client, tmp_path, monkeypatch):
    template = tmp_path / 'evidence-shell.html'
    template.write_text('<html><head><title>shell</title></head><body></body></html>')
    monkeypatch.setattr(get_settings(), 'frontend_shell_path', template)
    response = client.get('/api/pages/shoes/adidas-adizero-evo-sl/evidence')
    assert response.status_code == 200
    assert 'شواهد کیفیت و قیمت adidas Adizero EVO SL' in response.text
    assert 'noindex,follow' in response.text
    assert client.get('/api/pages/shoes/nonexistent/evidence').status_code == 404
