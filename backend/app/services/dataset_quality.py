"""Source-quality report and minimal buying context share the same conservative rules."""
import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from app.core.retailer_evidence import VERSION, assess
from app.core.taxonomy import CATEGORIES
from app.repositories import dataset_evidence as repository
from app.services.buying_health import buying_health
from app.services.buying_pilot import report as pilot_report
from app.services.model_policy import roles
from app.services.offer_quality import present_quality


def catalog_health(session, linked, eligible):
    products, rows = repository.catalog_facts(session)
    total = len(products)
    specifications = [
        ("weight_g", "وزن", "g"), ("drop_mm", "دراپ", "mm"),
        ("interior_forefoot_width_mm", "عرض داخلی پنجه", "mm"),
        ("midsole_firmness_asker_c", "سفتی فوم Asker C", "Asker C"),
        ("midsole_softness_shore_a", "نرمی فوم Shore A", "Shore A"),
        ("breathability_score_5", "تنفس‌پذیری", "1-5"),
        ("shock_absorption_heel_sa", "جذب ضربه پاشنه", "SA"),
    ]
    metrics = {(row.shoe_id, row.key): row for row in rows}
    measurements = []
    valid_sets = {}
    for key, label, unit in specifications:
        valid: set[int] = set()
        invalid: set[int] = set()
        origins: Counter[str] = Counter()
        for product in products:
            row = metrics.get((product["id"], key))
            if row is None:
                continue
            origin = row.provenance.get("origin", "unknown")
            origins[origin] += 1
            agrees = key not in {"weight_g", "drop_mm"} or row.value == product[
                "weight" if key == "weight_g" else "drop"
            ]
            accepted = (row.unit == unit and math.isfinite(row.value) and agrees
                        and origin in {"lab_measured", "manufacturer_stated"})
            (valid if accepted else invalid).add(product["id"])
        valid_sets[key] = valid
        measurements.append(dict(key=key, label=label, unit=unit, valid=len(valid), invalid=len(invalid),
                                 missing=total-len(valid)-len(invalid), origins=dict(origins)))
    categories = defaultdict(set)
    for product in products:
        for category in set(product["facets"].get("category", [])):
            categories[category].add(product["id"])
    breakdown = [dict(category=category, label=CATEGORIES.get(category, category), models=len(ids), domestic_links=len(ids & linked),
                      eligible_snapshots=len(ids & eligible), weight=len(ids & valid_sets["weight_g"]),
                      drop=len(ids & valid_sets["drop_mm"])) for category, ids in sorted(categories.items())]
    queue = sorted((p for p in products if p["id"] not in eligible), key=lambda p: (
        0 if p["id"] in linked else 1, -(p["score"] if p["score"] is not None else -1), p["id"],
    ))
    return dict(version="catalog-health-v1", models=total, measurements=measurements, categories=breakdown,
                research_queue=[dict(id=p["id"], name=p["name"], slug=p["slug"],
                    action="refresh_domestic_snapshot" if p["id"] in linked else "find_domestic_source")
                    for p in queue[:20]], research_queue_total=len(queue),
                definitions=dict(valid="Finite value, expected unit, lab/manufacturer provenance; weight/drop must also agree with canonical columns. Not a relevance or authenticity score.",
                                 categories="Overlapping categories; do not sum denominators.",
                                 queue="Refresh existing links first, then research gaps; within each group use stored catalog score/id. No inferred stock."))


def store_summaries(session, identifiers, *, now=None):
    now = now or datetime.now(timezone.utc)
    rows = repository.domestic_rows(session, list(dict.fromkeys(identifiers))[:9])
    quality = repository.quality_rows(session, rows)
    grouped = defaultdict(list)
    for row in rows:
        grouped[row.shoe_id].append((row, assess(row, now)))
    output = {}
    for sid in identifiers[:9]:
        entries = grouped[sid]
        trusted = [(row, status) for row, status in entries if status["trusted_url"]]
        eligible = [(row, status) for row, status in trusted if status["eligible_snapshot"]]
        minimum = min(eligible, key=lambda pair: Decimal(pair[1]["price_toman"])) if eligible else None
        claims: Counter[str] = Counter()
        countries: Counter[str] = Counter()
        stale = 0
        for row, _ in trusted:
            declaration = present_quality(quality.get(row.key), row.payload.get("url", ""), now)
            stale += int(declaration.stale)
            claims[declaration.category if not declaration.stale else "unknown"] += 1
            if declaration.country and not declaration.stale:
                countries[declaration.country] += 1
        values = dict(registered_links=len(trusted), eligible_snapshots=len(eligible),
                      minimum_toman=minimum[1]["price_toman"] if minimum else None,
                      price_observed_at=minimum[0].checked_at.isoformat() if minimum else None,
                      as_of=now.isoformat(), policy=VERSION,
                      seller_claims=dict(claims), stated_countries=dict(countries), stale_statements=stale)
        # Hash semantic evidence, excluding the moving observation clock.
        digest = hashlib.sha256(json.dumps({k: v for k, v in values.items() if k != "as_of"}, sort_keys=True).encode()).hexdigest()
        output[sid] = dict(values, evidence_hash=digest)
    return output


def maintenance_status(now):
    from app.core.config import ROOT
    path = ROOT / '.local/operations/status.json'
    if not path.exists():
        return dict(status='not_run', backup_status='unknown')
    try:
        state = json.loads(path.read_text())
        verified = datetime.fromisoformat(state.get('backup_created_at', ''))
        state['backup_status'] = 'fresh' if verified <= now <= verified + timedelta(hours=30) else 'stale'
        finished = datetime.fromisoformat(state['finished_at'])
        due = datetime.fromisoformat(state['next_due_at']) if state.get('next_due_at') else finished + timedelta(hours=8)
        if now > due + timedelta(hours=1):
            state['status'] = 'overdue'
        return state
    except (ValueError, KeyError, TypeError, OSError):
        return dict(status='invalid_status', backup_status='unknown')


def report(session, *, now=None):
    now = now or datetime.now(timezone.utc)
    products = repository.products(session)
    rows = repository.domestic_rows(session)
    quality = repository.quality_rows(session, rows)
    sources: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    names = {}
    linked, eligible = set(), set()
    for row in rows:
        status = assess(row, now)
        bucket = sources[(row.source, row.retailer_id)]
        names[(row.source, row.retailer_id)] = row.payload.get("retailer", row.retailer_id)
        bucket["listings"] += 1
        bucket["trusted_links"] += int(status["trusted_url"])
        bucket["fresh_snapshots"] += int(status["freshness"] == "fresh")
        bucket["eligible_snapshots"] += int(status["eligible_snapshot"])
        bucket["identity_reviewed"] += int(status["identity_reviewed"])
        claim = present_quality(quality.get(row.key), row.payload.get("url", ""), now)
        bucket["unknown_quality"] += int(claim.category == "unknown")
        bucket["conflicting_quality"] += int(claim.category == "conflicting")
        bucket["stale_quality"] += int(bool(claim.stale))
        bucket.update(status["reasons"])
        if status["trusted_url"]:
            linked.add(row.shoe_id)
        if status["eligible_snapshot"]:
            eligible.add(row.shoe_id)
    keys = ["listings", "trusted_links", "fresh_snapshots", "eligible_snapshots", "identity_reviewed",
            "unknown_quality", "conflicting_quality", "stale_quality", "unapproved_url", "refresh_snapshot",
            "review_exact_identity", "verify_price_currency", "review_domestic_market", "verify_stock"]
    sources_list = [dict(source=source, retailer_id=rid, retailer_name=names[(source, rid)], **{k: counts[k] for k in keys})
                    for (source, rid), counts in sources.items()]
    sources_list.sort(key=lambda row: (-row["refresh_snapshot"], -row["listings"], row["retailer_id"]))
    missing = [dict(p) for p in products if p["id"] not in linked]
    return dict(version=VERSION, generated_at=now.isoformat(),
                totals=dict(catalog_models=len(products), domestic_listings=len(rows), linked_models=len(linked),
                            eligible_snapshot_models=len(eligible), missing_domestic_models=len(missing)),
                buying_health=buying_health(repository.catalog_facts(session)[0], linked, eligible),
                maintenance=maintenance_status(now),
                buying_pilot=pilot_report(session,now),
                sources=sources_list, missing_examples=missing[:30], missing_examples_limit=30,
                stored_vectors=repository.vector_counts(session), model_roles=roles(),
                catalog_health=catalog_health(session, linked, eligible),
                definitions=dict(eligible_snapshot="Approved URL, reviewed product identity, IR market, non-future unexpired in-stock observation and positive IRT/IRR price; not live verification.",
                                 linked_models="Canonical models with at least one currently approved domestic URL, regardless of expiry.",
                                 quality="Seller evidence only; not an authenticity certificate. Missing claims stay unknown.",
                                 vectors="Stored counts only; no external photo refresh or vector replacement."))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".local/dataset-quality.json"))
    args = parser.parse_args()
    from app.db.session import SessionLocal
    with SessionLocal() as session:
        result = report(session)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result["totals"], ensure_ascii=False))


if __name__ == "__main__":
    main()
