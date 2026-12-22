"""Public demo integrity, privacy and non-destructive import contracts."""
import gzip
import hashlib
import json

import pytest
from app.importers import public_demo as demo
from app.models.catalog import Shoe
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker


def test_public_snapshot_contains_all_models_but_no_product_images_or_private_collections():
    manifest, data = demo.read_bundle()
    assert manifest['counts']['shoes'] == 1167
    assert manifest['counts']['measurements'] == 27048
    assert manifest['counts']['text_vectors'] == 1167
    # read_bundle checks all384D vectors against exact current fact and passage hashes.
    assert set(data) == demo.COLLECTIONS
    assert all(r['summary']['image_url'] is None for r in data['shoes'])
    assert all(r['payload']['image_url'] is None for r in data['variants'])
    assert all('?' not in r['payload']['url'] for r in data['offers'])
    assert not {'accounts', 'sessions', 'ai_traces', 'source_payloads'} & set(data)


def test_public_cleaning_retains_unknown_zero_false_and_source_provenance():
    raw = {'value': 0, 'known': False, 'unknown': None, 'source_url': 'https://runrepeat.com/nike-pegasus-41',
           'image_url': 'https://cdn.runrepeat.com/shoe.jpg', 'password': 'private',
           'nested': [{'images': ['photo'], 'unit': 'mm', 'token': 'secret'}]}
    clean = demo.clean(raw)
    assert clean == {'value': 0, 'known': False, 'unknown': None,
                     'source_url': raw['source_url'], 'nested': [{'unit': 'mm'}]}


def test_corrupt_bundle_is_rejected_before_database_access(tmp_path, monkeypatch):
    target = tmp_path/'catalog.json.gz'
    target.write_bytes(b'changed')
    (tmp_path/'manifest.json').write_text(json.dumps({'sha256':'0'*64}))
    monkeypatch.setattr(demo, 'SessionLocal', lambda: pytest.fail('must not access DB'))
    with pytest.raises(ValueError, match='checksum'):
        demo.import_bundle(target)


def test_unknown_private_collection_cannot_be_imported(tmp_path):
    raw={'format':demo.FORMAT,'captured_at':'2026-01-01T00:00:00+00:00','collections':{'admin_users':[]}}
    content=gzip.compress(json.dumps(raw).encode())
    path=tmp_path/'catalog.json.gz'
    path.write_bytes(content)
    (tmp_path/'manifest.json').write_text(json.dumps({'sha256':hashlib.sha256(content).hexdigest()}))
    with pytest.raises(ValueError, match='unsupported_public_snapshot'):
        demo.read_bundle(path)


def test_public_import_refuses_a_populated_catalog_and_preserves_its_rows(store, monkeypatch):
    session=store[0]
    factory=sessionmaker(session.get_bind(),expire_on_commit=False)
    monkeypatch.setattr(demo,'SessionLocal',factory)
    before=session.scalar(select(func.count()).select_from(Shoe))
    with pytest.raises(ValueError,match='refusing_nonempty'):
        demo.import_bundle()
    assert session.scalar(select(func.count()).select_from(Shoe))==before


def test_measurement_photo_citations_remain_evidence_not_downloaded_images():
    source={'origin':'photo_estimated','source_url':'https://example.com/measurement.jpg','uncertain':True,'token':'private'}
    assert demo.measurement_provenance(source)=={k:v for k,v in source.items() if k!='token'}
