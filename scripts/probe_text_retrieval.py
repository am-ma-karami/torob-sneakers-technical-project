"""Read-only deployed recipe/space smoke; no provider calls or invented relevance labels."""
import json
from pathlib import Path
from time import perf_counter

from app.db.session import SessionLocal
from app.embeddings.text import KEY, TextEncoder, passage
from app.models.embeddings import ProductEmbedding, ProductTextEmbedding
from app.repositories.embeddings import documents
from app.schemas.search import SearchIntent, SearchRequest
from app.services.recommendations import search
from app.services.search import query_vector
from sqlalchemy import func, select

cases = [
    ('برای دویدن کفش سبک', 'light running shoes', {'category':['running-shoes']}, {'weight':'light'}),
    ('برای دویدن فوم نرم', 'running shoes with soft foam', {'category':['running-shoes']}, {'cushion':'soft'}),
    ('فقط Nike زیر 250 گرم', 'Nike shoes under 250 grams', {'brand':['Nike'],'weight_max':250,'weight_max_exclusive':True}, {}),
    ('adidas Adizero EVO SL', 'adidas Adizero EVO SL', {}, {}),
    ('کفش با ظاهر حجیم', 'chunky looking shoes', {}, {}),
]
with SessionLocal() as session:
    rows = []
    for query, semantic, hard, preferences in cases:
        started = perf_counter()
        result = search(session, SearchRequest(q=query,hard_filters=hard, preferences=preferences), query_vector,
            validated_intent=SearchIntent(semantic_query=semantic))
        violations = sum(
            (hard.get('brand') and item['brand'] not in hard['brand']) or
            (hard.get('weight_max') is not None and (item.get('weight_g') is None or item['weight_g'] >= hard['weight_max']))
            for item in result['items'])
        assert result['text_model_key'] == KEY and result['items'] and not violations
        rows.append(dict(query=query,returned=len(result['items']),elapsed_ms=round((perf_counter()-started)*1000,2),
                         focus=result['retrieval_focus'],violations=int(violations),degraded_reason=result['degraded_reason'],
                         product_ids=[p['product_id'] for p in result['items']]))
    docs = documents(session)
    source_hashes = {d.shoe_id:d.content_hash for d in docs}
    saved = list(session.scalars(select(ProductTextEmbedding).where(ProductTextEmbedding.model_key==KEY)))
    stale = sum(row.content_hash != source_hashes.get(row.shoe_id) for row in saved)
    encoder = TextEncoder()
    lengths = [len(encoder.tokenizer.encode('passage: '+passage(d))) for d in docs]
    report = dict(cases=rows, e5_vectors=len(saved), stale_vectors=stale, clip_vectors=session.scalar(
        select(func.count()).select_from(ProductEmbedding)), passage_max_tokens=max(lengths),
        clipped_passages=sum(n>512 for n in lengths), model_key=KEY,
        limitations='One-run actual deployed FP16/provenance-recipe smoke; no provider calls, no semantic relevance accuracy claim.')
    assert not stale and len(saved)==1167 and not report['clipped_passages']
    Path('docs/text-retrieval-smoke.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))
