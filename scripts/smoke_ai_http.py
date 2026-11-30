"""Explicit local HTTP smoke; one intent and one explanation provider call at most."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import httpx

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--live', action='store_true', required=True)
parser.parse_args()
with httpx.Client(base_url='http://127.0.0.1:8000', timeout=40) as client:
    started = perf_counter()
    response = client.post('/api/search', json=dict(q='برای دویدن روزانه کفش Nike زیر 250 گرم با فوم نرم میخوام',
        mode='hybrid', hard_filters={'brand':['Nike']}, limit=9, defer_explanation=True))
    response.raise_for_status()
    result = response.json()
    cards_ms = (perf_counter()-started)*1000
    assert result['status']=='ok' and len(result['items'])==9 and not result.get('grounded_response')
    assert all(item['brand']=='Nike' and item['weight_g']<250 for item in result['items'])
    assert result['retrieval_focus']=='technical' and result.get('text_model_key')
    identifier = result['explanation_job_id']
    started = perf_counter()
    response = client.post('/api/search/explanation/'+identifier)
    response.raise_for_status()
    explanation = response.json()
    explanation_ms = (perf_counter()-started)*1000
    assert explanation['status']=='complete'
    repeated = client.post('/api/search/explanation/'+identifier)
    assert repeated.status_code==200 and repeated.json()==explanation
    report=dict(cards_returned=9,hard_filter_violations=0, cards_ms=round(cards_ms,2),
        explanation_ms=round(explanation_ms,2),text_model_key=result['text_model_key'],
        generation_source=explanation['response']['generation_source'],
        validation_status=explanation['response']['validation_status'],
        repeated_job_cached=True,limitations='One synthetic local HTTP request; no SLA or human fit/relevance claim.')
    Path('docs/ai-http-smoke.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))
