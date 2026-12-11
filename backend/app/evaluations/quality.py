"""Fixed-input production targets; expectations live only in the reviewed dataset."""
from datetime import datetime
from types import SimpleNamespace

from app.services.offer_quality import present_quality, price_hypothesis
from app.services.quality_summary import summarize


def evaluate(task, inp):
    if task == 'quality_hypothesis':
        value = price_hypothesis(inp['comparison']).model_dump()
        return dict(status=value['status'], category=value['category'],
                    has_country='country' in value, has_confidence='confidence' in value)
    now = datetime.fromisoformat(inp['now'])
    qualities = []
    for raw in inp['listings']:
        row = SimpleNamespace(captured_at=datetime.fromisoformat(raw['captured_at']), payload=dict(
            source_url=raw.get('source_url', 'https://redkicks.ir/product/example/'),
            identity_reviewed=raw.get('identity_reviewed', True), product_text=raw['text'],
        )) if raw.get('captured_at') else None
        qualities.append(present_quality(row, 'https://redkicks.ir/product/example/', now))
    summary = summarize(qualities).model_dump()
    return dict(seller_categories=[q.category for q in qualities],
                seller_countries=[q.country for q in qualities],
                **{k: summary[k] for k in ['status', 'categories', 'total_listings',
                    'unknown_listings', 'conflicting_listings', 'stale_listings', 'authentication']})
