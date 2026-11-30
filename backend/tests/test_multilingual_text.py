from app.embeddings.text import KEY, generate, passage
from app.models.embeddings import ProductTextEmbedding
from app.repositories import recommendations as repository
from app.schemas.search import HardFilters, Preferences, SearchIntent, SearchRequest
from app.services import recommendations
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker


class Encoder:
    def encode(self, texts):
        return [[1.] + [0.] * 383 for _ in texts]


def test_text_vectors_incremental_and_stale_evidence_excluded(store):
    factory = sessionmaker(store[0].get_bind(), expire_on_commit=False)
    report = generate(factory, Encoder)
    assert report['written'] == 4
    assert generate(factory, lambda: None) == dict(written=0, skipped=4)
    products = repository.eligible(store[0], HardFilters())
    docs = repository.evidence(store[0], products)
    assert 'lab_measured' in passage(next(iter(docs.values())) )
    scores = repository.multilingual_scores(store[0], docs, [1.] + [0.] * 383)
    assert len(scores) == 4
    row = store[0].scalar(select(ProductTextEmbedding).where(ProductTextEmbedding.model_key == KEY))
    row.content_hash = 'outdated'
    store[0].flush()
    assert row.shoe_id not in repository.multilingual_scores(store[0], docs, [1.] + [0.] * 383)


def test_technical_search_uses_multilingual_text_without_loading_clip(store, monkeypatch):
    generate(sessionmaker(store[0].get_bind(), expire_on_commit=False), Encoder)
    monkeypatch.setattr('app.services.search.text_query_vector', lambda *args: [1.] + [0.] * 383)
    intent = SearchIntent(preferences=Preferences(cushion='soft'), semantic_query='soft foam')
    def no_clip(*args):
        raise AssertionError('Technical E5 query must not run CLIP')
    result = recommendations.search(store[0], SearchRequest(q='فوم نرم'), no_clip, validated_intent=intent)
    assert result['text_model_key'] == KEY and result['items']
    assert result['semantic_channel_weights'] == {'text':1., 'image':0.}
    assert all(row['semantic_scores'] == {'text':1.} for row in result['items'])


def test_optional_clip_failure_keeps_valid_multilingual_scores(store, monkeypatch):
    generate(sessionmaker(store[0].get_bind(), expire_on_commit=False), Encoder)
    monkeypatch.setattr('app.services.search.text_query_vector', lambda *args: [1.] + [0.] * 383)
    def unavailable(*args):
        raise RuntimeError('CLIP not installed')
    result = recommendations.search(store[0], SearchRequest(q='ظاهر حجیم'), unavailable,
        validated_intent=SearchIntent(semantic_query='chunky look'))
    assert result['status'] == 'ok'
    assert all(row['semantic_scores'].get('text') == 1. for row in result['items'])
