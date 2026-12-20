"""Bounded refresh of reviewed existing listings. Default dry run; no paid AI.

Use a new private output directory per run. A scheduler may invoke --apply --due-only;
changed identities, delivery ambiguity and unstructured prices stay in the review queue.
"""

import argparse
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select

from app.core.config import ROOT
from app.db.session import SessionLocal
from app.importers.domestic_crawls import check_model_qualifiers
from app.importers.offer_quality import import_captures
from app.importers.quality_pages import audit_pages
from app.importers.snapshot_parser import parse_snapshot, title_key
from app.models.catalog import Offer, Shoe
from app.schemas.offers import OfferInput
from app.services.offers import refresh_offers


def load_attempts(path):
    if path is None or not path.exists():
        return {}
    if path.stat().st_size > 2_000_000:
        raise ValueError('refresh_queue_too_large')
    value = json.loads(path.read_text())
    if not isinstance(value, dict) or len(value) > 10_000:
        raise ValueError('invalid_refresh_queue')
    for key, stamp in value.items():
        if not re.fullmatch(r'[a-f0-9]{64}', key):
            raise ValueError('invalid_refresh_queue_key')
        parsed = datetime.fromisoformat(stamp)
        if parsed.tzinfo is None or parsed > datetime.now(timezone.utc):
            raise ValueError('invalid_refresh_queue_time')
    return value


def prioritize(offers, attempts, limit, priority_ids=()):
    # Stable original checked_at/key order for unattempted rows. Failures rotate
    # behind untouched listings instead of starving the rest of the catalog.
    priority = set(priority_ids)
    return sorted(offers, key=lambda offer: (attempts.get(offer['key'], ''),
                  0 if offer.get('shoe_id') in priority else 1))[:limit]

# Operator policy: an Iranian storefront is not evidence of Iranian inventory.
# Long-fulfilment/import sources require separate inventory verification.
LOCAL_STOCK_REVIEW = frozenset({"shikpoush.com"})


def captured_body(directory, record):
    raw = (directory / (record["capture"]["offer_key"] + ".html")).read_bytes()
    if hashlib.sha256(raw).hexdigest() != record["page_hash"]:
        raise ValueError("capture_hash_mismatch")
    return raw.decode("utf-8")  # Preserve CRLF bytes that read_text would normalize.


def prepare(offer, shoe, capture, body, *, reviewed_hash=None):
    if offer.market == "iran" and offer.retailer_id in LOCAL_STOCK_REVIEW:
        raise ValueError("domestic_inventory_requires_separate_review")
    if (
        capture["source_url"] != offer.payload["url"]
        or capture["offer_key"] != offer.key
        or capture["shoe_id"] != shoe.id
    ):
        raise ValueError("capture_identity_changed")
    current_hash = hashlib.sha256(body.encode()).hexdigest()
    snapshot = parse_snapshot(body, capture["source_url"])
    expected = offer.payload.get("store_product_title")
    if not expected or title_key(snapshot["product_title"]) != title_key(expected):
        if reviewed_hash != current_hash:
            raise ValueError("changed_heading_needs_exact_identity_review")
    check_model_qualifiers(snapshot["product_title"], capture["source_url"], shoe.name)
    if "next nature" in title_key(snapshot["product_title"]) and "next nature" not in title_key(shoe.name):
        raise ValueError("unresolved_special_edition")
    if (
        offer.payload.get("match_status") not in {"reviewed_exact_model", "product_title"}
        and reviewed_hash != current_hash
    ):
        raise ValueError("unreviewed_existing_identity")
    if offer.market == "iran" and snapshot["currency"] not in {"IRT", "IRR"}:
        raise ValueError("domestic_currency_not_confirmed")
    captured = datetime.fromisoformat(capture["captured_at"])
    if not captured.tzinfo or captured > datetime.now(timezone.utc):
        raise ValueError("invalid_capture_time")
    raw = {k: v for k, v in offer.payload.items() if k in OfferInput.model_fields}
    raw.update(
        price=snapshot["price"],
        currency=snapshot["currency"],
        availability=snapshot["availability"],
        checked_at=captured.isoformat(),
        snapshot=captured.isoformat(),
        expires_at=None,
        inventory=snapshot["inventory"],
        sizes_available_raw=snapshot["sizes_available_raw"],
        store_product_title=snapshot["product_title"],
        verification_status="reviewed_product_snapshot",
        match_status="reviewed_exact_model",
    )
    value = OfferInput.model_validate(raw)
    assert value.key == offer.key
    quality = dict(
        shoe_id=shoe.id,
        offer_key=offer.key,
        source_url=capture["source_url"],
        captured_at=capture["captured_at"],
        product_text=snapshot["product_text"],
        identity_reviewed=True,
    )
    return value, quality


def apply_capture(session, offer, shoe, capture, body, *, reviewed_hash=None):
    value, quality = prepare(offer, shoe, capture, body, reviewed_hash=reviewed_hash)
    current = offer.checked_at
    if current and value.checked_at and value.checked_at < current:
        raise ValueError("older_capture_preserved_newer_observation")
    result = refresh_offers(
        session,
        shoe.id,
        offer.source,
        [value.model_dump(mode="json", exclude={"key", "price_amount"})],
        complete=False,
    )
    if result["rejected"]:
        raise ValueError("source_refresh_rejected")
    if offer.market == "iran":
        import_captures(session, [quality])
    return dict(
        shoe_id=shoe.id,
        key=value.key,
        availability=value.availability,
        price_amount=str(value.price),
        currency=value.currency,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--market", choices=["iran", "foreign"], default="iran")
    parser.add_argument("--limit", type=int, default=60)
    parser.add_argument("--shoe-ids", nargs="+", type=int)
    parser.add_argument("--retailer")
    parser.add_argument('--initial-delay', action='store_true', help='Wait one interval before the first repeated cycle')
    parser.add_argument("--due-only", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--audit-dir", type=Path, help="Use previously captured pages, without more network requests"
    )
    parser.add_argument(
        "--reviews", type=Path, help="Operator-written offer_key -> exact reviewed page SHA256"
    )
    parser.add_argument("--repeat-hours", type=int, help="Opt-in single-host worker interval,1..24 hours")
    args = parser.parse_args()
    if args.repeat_hours is not None and (not 1 <= args.repeat_hours <= 24 or args.audit_dir or args.reviews):
        parser.error("repeat-hours must be1..24 and cannot reuse captures/manual reviews")
    if not 1 <= args.limit <= 100:
        parser.error("limit must be1..100")
    if args.repeat_hours is None:
        run_cycle(args)
        return
    base = args.output
    args.queue_state = base / 'attempts.json'
    args.due_only = True
    if args.initial_delay:
        time.sleep(args.repeat_hours * 3600)
    while True:
        args.output = base / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        run_cycle(args)
        time.sleep(args.repeat_hours * 3600)


def run_cycle(args):
    folder = args.output.resolve()
    if not folder.is_relative_to((ROOT / ".local").resolve()) or folder.exists():
        raise ValueError("output must be a NEW ignored .local directory")
    reviews = json.loads(args.reviews.read_text()) if args.reviews else {}
    folder.mkdir(parents=True)
    state_path = getattr(args, 'queue_state', None)
    attempts = load_attempts(state_path)
    if args.audit_dir:
        directory = args.audit_dir
    else:
        with SessionLocal() as session:
            statement = select(Offer).where(Offer.market == args.market)
            statement = statement.where(Offer.payload['match_status'].astext.in_(['reviewed_exact_model', 'product_title']))
            if args.market == 'iran':
                statement = statement.where(Offer.retailer_id.not_in(LOCAL_STOCK_REVIEW))
            if args.shoe_ids:
                statement = statement.where(Offer.shoe_id.in_(args.shoe_ids))
            if args.retailer:
                statement = statement.where(Offer.retailer_id == args.retailer)
            if args.due_only:
                statement = statement.where(
                    (Offer.expires_at <= datetime.now(timezone.utc)) | Offer.expires_at.is_(None)
                )
            rows = session.scalars(
                statement.order_by(Offer.checked_at.asc().nullsfirst(), Offer.key).limit(10_001 if state_path else args.limit)
            )
            offers = [
                dict(
                    shoe_id=o.shoe_id,
                    key=o.key,
                    retailer_id=o.retailer_id,
                    source=o.source,
                    url=o.payload["url"],
                )
                for o in rows
            ]
            if len(offers) > 10_000:
                raise ValueError('refresh_queue_requires_partitioning')
            offers = prioritize(offers, attempts, args.limit, getattr(args, 'priority_ids', ()))
        (folder / "plan.json").write_text(json.dumps(offers, ensure_ascii=False, indent=2))
        directory = folder / "pages"
        audit_pages(offers, directory)
    outcomes = []
    before = []
    with SessionLocal() as session:
        for line in (directory / "audit.jsonl").read_text().splitlines()[: args.limit]:
            record = json.loads(line)
            capture = record["capture"]
            result = dict(shoe_id=capture["shoe_id"], key=capture["offer_key"])
            try:
                if record["status"] != "needs_identity_review":
                    raise ValueError("source_unavailable")
                body = captured_body(directory, record)
                offer = session.get(Offer, (capture["shoe_id"], capture["offer_key"]))
                if offer is None or offer.market != args.market:
                    raise ValueError("unknown_listing_or_wrong_market")
                before.append(dict(shoe_id=offer.shoe_id, key=offer.key, payload=offer.payload))
                with session.begin_nested():
                    updated = apply_capture(
                        session,
                        offer,
                        session.get(Shoe, offer.shoe_id),
                        capture,
                        body,
                        reviewed_hash=reviews.get(offer.key),
                    )
                result.update(status="updated", **{k: v for k, v in updated.items() if k not in result})
            except (ValueError, KeyError, FileNotFoundError) as error:
                result.update(status="review_required", reason=str(error)[:160])
            outcomes.append(result)
        (folder / "before.json").write_text(json.dumps(before, ensure_ascii=False, indent=2))
        (folder / "before.json").chmod(0o600)
        (folder / "report.json").write_text(
            json.dumps(
                dict(applied=args.apply, paid_calls=0, outcomes=outcomes), ensure_ascii=False, indent=2
            )
        )
        if args.apply:
            session.commit()
        else:
            session.rollback()
    if state_path is not None:
        now = datetime.now(timezone.utc).isoformat()
        active = {o['key'] for o in offers}
        attempts.update({row['key']: now for row in outcomes})
        if len(attempts) > 10_000:
            attempts = {key: value for key, value in attempts.items() if key in active}
        temporary = state_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(attempts, indent=2))
        temporary.replace(state_path)
    print(
        json.dumps(
            dict(
                applied=args.apply,
                pages=len(outcomes),
                updated=sum(r["status"] == "updated" for r in outcomes),
                review_required=sum(r["status"] == "review_required" for r in outcomes),
                paid_calls=0,
            )
        )
    )


if __name__ == "__main__":
    main()
