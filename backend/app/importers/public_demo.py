"""Portable public catalog snapshot. Never exports accounts, traces or raw archives."""
import argparse
import gzip
import hashlib
import json
import math
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import func, inspect, select, text
from sqlalchemy.dialects.postgresql import insert

from app.core.config import ROOT
from app.db.session import SessionLocal
from app.embeddings.documents import build_document
from app.embeddings.text import KEY, SPEC, passage
from app.models.catalog import Brand, Category, Family, Measurement, Offer, Shoe, SourcePayload, Variant
from app.models.embeddings import EmbeddingModel, ProductTextEmbedding
from app.schemas.catalog import Card, MetricInput
from app.schemas.offers import OfferInput, VariantResponse
from app.services.offers import map_product, refresh_offers

FORMAT = 'rad-public-demo-v1'
BUNDLE = ROOT / 'demo/catalog.json.gz'
MAX_BYTES = 128 * 1024**2
SHOE_FIELDS = ('id', 'slug', 'name', 'brand', 'family_id', 'search_text', 'facets', 'summary',
               'detail', 'weight', 'price_usd', 'score', 'heel', 'forefoot', 'drop', 'internal_width')
DETAIL_FIELDS = {'shoe_id', 'slug', 'summary', 'fit', 'scores', 'sources', 'construction',
                 'quality_flags', 'visualization', 'solehunt_source_specific', 'commerce_context'}
COLLECTIONS = {'brands', 'categories', 'families', 'shoes', 'measurements', 'variants', 'offers',
               'embedding_model', 'text_vectors'}
MEDIA_KEYS = {'image_url', 'catalog_image_url', 'image', 'images', 'photo', 'photos', 'videos',
              'video', 'thumbnail', 'thumbnail_url', 'poster', 'cdn_path', 'media'}
PRIVATE_KEYS = {'password', 'token', 'api_key', 'authorization', 'email', 'session', 'session_id',
                'visitor_id', 'ip_address', 'prompt', 'trace', 'raw', 'raw_payload', 'duplicate_source_records'}


def clean(value):
    """Public normalized facts only; preserve null/zero/false and measurement provenance."""
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if k.lower() not in MEDIA_KEYS | PRIVATE_KEYS}
    if isinstance(value, list):
        return [clean(v) for v in value]
    if isinstance(value, str) and value.startswith(('https://', 'http://')):
        url = urlsplit(value)
        if url.username or url.password or url.query or url.fragment:
            return None
        if (url.hostname or '').startswith('cdn.') or url.path.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.glb', '.mp4', '.avif')):
            return None
    return value


def measurement_provenance(value):
    # Measurement/photo-estimate citations are evidence links, not shipped photos.
    # Preserve the exact public provenance used by the text-vector document.
    if isinstance(value, dict):
        return {k: measurement_provenance(v) for k, v in value.items() if k.lower() not in PRIVATE_KEYS}
    if isinstance(value, list):
        return [measurement_provenance(v) for v in value]
    return value


def encode(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if hasattr(value, 'tolist'):
        return value.tolist()
    raise TypeError(type(value).__name__)


def export_bundle(path=BUNDLE):
    """Explicit read-only export of named public catalog tables; never a DB dump."""
    if path.exists():
        raise ValueError('existing_public_snapshot_preserved')
    data: dict[str, Any] = {k: [] for k in COLLECTIONS}
    with SessionLocal.begin() as s:
        s.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY'))
        for model, key, fields in [(Brand, 'brands', ('name',)), (Category, 'categories', ('key', 'label')),
                                   (Family, 'families', ('id', 'brand', 'name'))]:
            data[key] = sorted(({f: getattr(r, f) for f in fields} for r in s.scalars(select(model))), key=lambda v: json.dumps(v, sort_keys=True))
        for shoe in s.scalars(select(Shoe).order_by(Shoe.id)):
            record = {f: getattr(shoe, f) for f in SHOE_FIELDS}
            record['detail'] = {k: v for k, v in record['detail'].items() if k in DETAIL_FIELDS}
            record = clean(record)
            record['summary'].update(image_url=None, catalog_image_url=None)
            record['detail']['summary'] = record['summary']
            record['detail']['media'] = {'images': [], 'videos': []}
            data['shoes'].append(record)
        for measurement in s.scalars(select(Measurement).order_by(Measurement.shoe_id, Measurement.key)):
            data['measurements'].append(dict(shoe_id=measurement.shoe_id, key=measurement.key, value=measurement.value, unit=measurement.unit, owner=measurement.owner, provenance=measurement_provenance(measurement.provenance)))
        for variant in s.scalars(select(Variant).order_by(Variant.shoe_id, Variant.key)):
            payload = VariantResponse.model_validate(variant.payload).model_dump(mode='json')
            payload['image_url'] = None
            data['variants'].append(dict(shoe_id=variant.shoe_id, key=variant.key, owner=variant.owner, payload=payload))
        omitted = 0
        for offer in s.scalars(select(Offer).order_by(Offer.shoe_id, Offer.key)):
            # Public direct URLs only. Query-bearing redirects are omitted, not rewritten.
            url = urlsplit(offer.payload.get('url', ''))
            if url.scheme != 'https' or url.username or url.password or url.query or url.fragment:
                omitted += 1
                continue
            payload = {k: v for k, v in offer.payload.items() if k in OfferInput.model_fields}
            for k in ('sizes_available_raw', 'available_widths_raw'):
                payload[k] = None
            value = OfferInput.model_validate(payload)
            data['offers'].append(dict(shoe_id=offer.shoe_id, payload=value.model_dump(mode='json', exclude={'key', 'price_amount'})))
        model_record = s.get(EmbeddingModel, KEY)
        data['embedding_model'] = ({k: getattr(model_record, k) for k in ('key', 'name', 'revision', 'dimensions', 'recipe_version', 'configuration')} if model_record else None)
        if model_record:
            for vector_row in s.scalars(select(ProductTextEmbedding).where(ProductTextEmbedding.model_key == KEY).order_by(ProductTextEmbedding.shoe_id)):
                data['text_vectors'].append(dict(shoe_id=vector_row.shoe_id, model_key=vector_row.model_key, embedding=vector_row.embedding.tolist(), content_hash=vector_row.content_hash, provenance=vector_row.provenance))
    payload = dict(format=FORMAT, captured_at=datetime.now(timezone.utc).isoformat(), collections=data)
    raw = json.dumps(payload, ensure_ascii=False, separators=(',', ':'), allow_nan=False, default=encode).encode()
    if len(raw) > MAX_BYTES:
        raise ValueError('public_snapshot_too_large')
    compressed = gzip.compress(raw, compresslevel=9, mtime=0)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(compressed)
    manifest = dict(format=FORMAT, sha256=hashlib.sha256(compressed).hexdigest(), bytes=len(compressed),
                    unpacked_bytes=len(raw), captured_at=payload['captured_at'],
                    counts={k: len(v) for k, v in data.items() if isinstance(v, list)},
                    omitted_query_bearing_offers=omitted, image_policy='one shared labeled sample; no product photography or image vectors',
                    excludes=['accounts', 'sessions', 'visitors', 'traces', 'eval history', 'raw archives', 'source captures', 'quality evidence history', 'image/CLIP vectors', 'model weights'])
    path.with_name('manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest


def read_bundle(path=BUNDLE):
    manifest = json.loads(path.with_name('manifest.json').read_text())
    content = path.read_bytes()
    if len(content) > 32*1024**2 or hashlib.sha256(content).hexdigest() != manifest['sha256']:
        raise ValueError('public_snapshot_checksum_mismatch')
    with gzip.open(path, 'rb') as stream:
        raw = stream.read(MAX_BYTES+1)
    if len(raw) > MAX_BYTES:
        raise ValueError('public_snapshot_too_large')
    value = json.loads(raw, parse_constant=lambda _: (_ for _ in ()).throw(ValueError('invalid_numeric_value')))
    if set(value) != {'format', 'captured_at', 'collections'} or value['format'] != FORMAT or set(value['collections']) != COLLECTIONS:
        raise ValueError('unsupported_public_snapshot')
    data = value['collections']
    ids = {r['id'] for r in data['shoes']}
    if not ids or len(ids) != len(data['shoes']) or len(ids) > 5000:
        raise ValueError('invalid_public_model_identities')
    for r in data['shoes']:
        if set(r) != set(SHOE_FIELDS) or r['summary']['shoe_id'] != r['id']:
            raise ValueError('invalid_public_shoe')
        Card.model_validate(r['summary'])
    for r in data['measurements']:
        if set(r) != {'shoe_id', 'key', 'value', 'unit', 'owner', 'provenance'} or r['shoe_id'] not in ids:
            raise ValueError('invalid_public_measurement')
        metric = MetricInput.model_validate(r['provenance'])
        if metric.value != r['value'] or metric.unit != r['unit']:
            raise ValueError('public_measurement_provenance_mismatch')
    for r in data['variants']:
        if set(r) != {'shoe_id', 'key', 'owner', 'payload'} or r['shoe_id'] not in ids:
            raise ValueError('invalid_public_variant')
        VariantResponse.model_validate(r['payload'])
    for r in data['offers']:
        if set(r) != {'shoe_id', 'payload'} or r['shoe_id'] not in ids:
            raise ValueError('invalid_public_offer')
        OfferInput.model_validate(r['payload'])
    if data['embedding_model'] and data['embedding_model']['configuration'] != SPEC:
        raise ValueError('public_text_model_mismatch')
    shoes = {r['id']: r for r in data['shoes']}
    metrics: dict[int, list[Any]] = {}
    for r in data['measurements']:
        metrics.setdefault(r['shoe_id'], []).append(SimpleNamespace(**r))
    for r in data['text_vectors']:
        if set(r) != {'shoe_id', 'model_key', 'embedding', 'content_hash', 'provenance'} or r['shoe_id'] not in ids or r['model_key'] != KEY:
            raise ValueError('invalid_public_vector_identity')
        vector = r['embedding']
        if (len(vector) != 384 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in vector)
                or abs(sum(x*x for x in vector)-1) > .0001):
            raise ValueError('invalid_public_text_vector')
        source = shoes[r['shoe_id']]
        doc = build_document(SimpleNamespace(**source), metrics.get(r['shoe_id'], []))
        if doc.content_hash != r['content_hash'] or hashlib.sha256(passage(doc).encode()).hexdigest() != r['provenance'].get('input_sha256'):
            raise ValueError('public_text_vector_source_changed')
    if manifest['counts'] != {k: len(v) for k, v in data.items() if isinstance(v, list)}:
        raise ValueError('public_snapshot_count_mismatch')
    return manifest, data


def import_bundle(path=BUNDLE):
    manifest, data = read_bundle(path)
    first_id = data['shoes'][0]['id']
    with SessionLocal.begin() as s:
        s.execute(text("SELECT pg_advisory_xact_lock(hashtext('rad-public-demo-v1'))"))
        marker = s.get(SourcePayload, first_id)
        if marker and marker.payload == {'public_demo_sha256': manifest['sha256']}:
            if s.scalar(select(func.count()).select_from(Shoe)) != len(data['shoes']):
                raise ValueError('demo_catalog_changed_inspect_before_reloading')
            return dict(status='already_loaded', counts=manifest['counts'], paid_calls=0)
        preparer = s.get_bind().dialect.identifier_preparer
        for name in inspect(s.get_bind()).get_table_names():
            if name != 'alembic_version' and s.scalar(text('SELECT EXISTS (SELECT 1 FROM '+preparer.quote(name)+' LIMIT 1)')):
                raise ValueError('refusing_nonempty_database_use_a_separate_demo_database')
        for table, key in [(Brand,'brands'), (Category,'categories'), (Family,'families'),
                           (Shoe,'shoes'), (Measurement,'measurements'), (Variant,'variants')]:
            rows = data[key]
            for start in range(0, len(rows), 100):
                s.execute(insert(table), rows[start:start+100])
        groups: dict[tuple[int, str], list[dict[str, Any]]] = {}
        for row in data['offers']:
            p = row['payload']
            map_product(s, p['source'], p['source_product_id'], row['shoe_id'], p['variant_key'])
            groups.setdefault((row['shoe_id'],p['source']),[]).append(p)
        for (shoe_id, source), offers in groups.items():
            result = refresh_offers(s, shoe_id, source, offers, complete=False)
            if result['rejected']:
                raise ValueError('public_offer_import_rejected')
        if data['embedding_model']:
            s.add(EmbeddingModel(**data['embedding_model']))
            s.flush()
            for start in range(0, len(data['text_vectors']), 100):
                s.execute(insert(ProductTextEmbedding), data['text_vectors'][start:start+100])
        s.add(SourcePayload(shoe_id=first_id, payload={'public_demo_sha256': manifest['sha256']}))
    return dict(status='loaded', counts=manifest['counts'], paid_calls=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', action='store_true', help='Explicit read-only public product export; operator review required before publication')
    parser.add_argument('--check', action='store_true', help='Validate the committed snapshot without DB writes')
    args = parser.parse_args()
    if args.export and args.check:
        parser.error('choose export or check')
    result = export_bundle() if args.export else read_bundle()[0] if args.check else import_bundle()
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
