"""Explicit, bounded real-provider regression run; synthetic Persian cases only.

No catalog mutations. At most eight calls; reports observed latency/tokens, not prices.
Run: PYTHONPATH=backend .venv/bin/python scripts/evaluate_ai.py --live
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from app.db.session import SessionLocal
from app.repositories.recommendations import known_brands
from app.schemas.search import SearchIntent
from app.services import advisor_graph
from app.services.ai_runtime import observe_calls

CASES = [
    ('برای کوه سایز ۴۲ میخوام', {'category': ['hiking-shoes']}),
    ('برای دویدن کفش Nike زیر ۲۵۰ گرم میخوام', {'brand': ['Nike'], 'weight_max': 250}),
    ('برای دویدن روزانه روی آسفالت فوم نرم میخوام', {'surface': 'road', 'cushion': 'soft'}),
    ('وزنش بیشتر از ۲۵۰ گرم نباشه برای دویدن', {'weight_max': 250, 'weight_max_exclusive': False}),
    ('برای پیاده روی فضای جلوی پای جادار میخوام', {'category': ['walking-shoes'], 'width': 'wide'}),
]


def run():
    rows = []
    def save(observations):
        Path("docs/ai-live-evaluation.json").write_text(json.dumps(dict(
            at=datetime.now(timezone.utc).isoformat(), rows=rows, calls=observations,
            limitations="Synthetic cases; real Metis; actual catalog; no monetary cost or human relevance inferred"), ensure_ascii=False, indent=2)+"\n")
    with observe_calls() as observations, SessionLocal() as session:
        brands = known_brands(session)
        for query, expected in CASES:
            before = len(observations)
            try:
                state = advisor_graph.run(advisor_graph.initial_state(), {'action': 'message', 'message': query}, session, brands)
                intent = SearchIntent.model_validate(state['intent'])
                actual = dict(intent.hard_filters.active(), **intent.preferences.model_dump(exclude_none=True))
                passed = all(actual.get(k, False if k.endswith('_exclusive') else None) == v for k, v in expected.items())
                if 'سایز' in query:
                    passed = passed and bool(state['purchase_requirements']) and not intent.unsupported_requirements
                rows.append(dict(query=query, expected=expected, passed=passed, actual=actual, phase=state['phase']))
            except Exception as error:
                rows.append(dict(query=query, expected=expected, passed=False, error=type(error).__name__, cause=type(error.__cause__).__name__))
            rows[-1]['calls'] = observations[before:]
            save(observations)
            print('case',len(rows), 'passed', rows[-1]['passed'], flush=True)
        # Two genuine conversational refinements; the first list is actual SQL-ranked shoes.
        state = advisor_graph.initial_state()
        state['intent'] = SearchIntent(hard_filters={'brand':['Nike'], 'category':['running-shoes'], 'weight_max':250}, semantic_query='Nike running shoes under 250 grams').model_dump()
        state['phase'] = 'review'
        state = advisor_graph.run(state, {'action':'confirm'}, session, brands)
        for query in ['فوم نرم تری داشته باشه', 'کفش اول و سوم رو از نظر وزن مقایسه کن']:
            before = len(observations)
            try:
                result = advisor_graph.run(state, {'action':'message','message':query}, session, brands)
                hard = result['intent']['hard_filters']
                passed = hard['brand'] == ['Nike'] and hard['weight_max'] == 250
                if 'مقایسه' in query:
                    expected_ids = [state['current_products'][i]['product_id'] for i in [0,2]]
                    passed = passed and result.get('comparison_targets') == expected_ids
                else:
                    passed = passed and result['intent']['preferences']['cushion'] == 'soft'
                rows.append(dict(query=query, passed=passed, hard_filters=hard))
            except Exception as error:
                rows.append(dict(query=query, passed=False, error=type(error).__name__, cause=type(error.__cause__).__name__))
            rows[-1]['calls'] = observations[before:]
            save(observations)
            print('case',len(rows),'passed',rows[-1]['passed'],flush=True)
        session.rollback()
    report = dict(at=datetime.now(timezone.utc).isoformat(), rows=rows, calls=observations,
                  limitations='Synthetic Persian cases; real Metis calls, actual catalog, no human relevance labels; no monetary cost inferred from tokens.')
    Path('docs/ai-live-evaluation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print('passed',sum(r['passed'] for r in rows),'of',len(rows),'provider_calls',len(observations),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', required=True)
    parser.parse_args()
    run()
