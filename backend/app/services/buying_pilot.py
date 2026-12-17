"""Frozen business pilot hypothesis; observations remain actual source facts."""
import json
from datetime import datetime, timezone
from pathlib import Path

from app.core.retailer_evidence import assess
from app.repositories import dataset_evidence

POLICY = json.loads((Path(__file__).parents[1]/'content/buying-pilot.json').read_text())


def report(session, now=None):
    now=now or datetime.now(timezone.utc)
    products={p['id']:p for p in dataset_evidence.catalog_facts(session)[0]}
    offers=dataset_evidence.domestic_rows(session,POLICY['shoe_ids'])
    rows=[]
    for sid in POLICY['shoe_ids']:
        product=products.get(sid)
        candidates=[r for r in offers if r.shoe_id==sid]
        linked=[r for r in candidates if assess(r,now)['trusted_url']]
        valid=[r for r in linked if assess(r,now)['eligible_snapshot']]
        retailers={r.retailer_id for r in valid}
        prices=[int(assess(r,now)['price_toman'].split('.')[0]) for r in valid]
        categories=product['facets'].get('category',[]) if product else []
        identity_ok=bool(set(categories)&set(POLICY['categories']))
        rows.append(dict(shoe_id=sid,name=product['name'] if product else None,
                         identity_valid=identity_ok, linked_retailers=len({r.retailer_id for r in linked}),
                         fresh_retailers=len(retailers), minimum_toman=min(prices) if prices else None,
                         verified_size_listings=sum(any(i.get('availability')=='in_stock' for i in r.payload.get('inventory',[])) for r in valid),
                         action='review_identity' if not identity_ok else 'find_source' if not linked
                         else 'refresh_source' if not valid else 'add_retailers' if len(retailers)<POLICY['target_fresh_retailers'] else 'maintain'))
    fresh=sum(r['identity_valid'] and r['fresh_retailers']>0 for r in rows)
    prices=sorted(r['minimum_toman'] for r in rows if r['minimum_toman'] is not None and r['identity_valid'])
    enough=len(prices)>=POLICY['minimum_price_samples']
    return dict(**POLICY,as_of=now.isoformat(),models=len(rows),fresh_models=fresh,
                fresh_ratio=fresh/len(rows), sufficient_retailer_models=sum(r['identity_valid'] and r['fresh_retailers']>=POLICY['target_fresh_retailers'] for r in rows),
                price_sample_models=len(prices), economical_price_ceiling_toman=prices[(len(prices)-1)//3] if enough else None,
                price_basis='lower_third_of_observed_pilot_prices' if enough else 'insufficient_fresh_price_samples',
                rows=rows,definition='Curated research cohort, not observed demand or proof of economical pricing. Distinct retailer IDs do not prove corporate independence.')
