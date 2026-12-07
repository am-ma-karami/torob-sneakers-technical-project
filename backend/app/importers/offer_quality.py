"""Export coverage/review queue; ingest manually scoped, reviewed product statements.

No website-wide claims, arbitrary HTTP fetches, stock updates or paid inference.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from sqlalchemy import exists, select, text

from app.core.commerce import retailer_url
from app.core.offer_quality import VERSION, extract_quality
from app.db.session import SessionLocal
from app.models.catalog import Offer, OfferQualityEvidence, Shoe
from app.repositories.offer_quality import save_evidence
from app.schemas.offer_quality import QualityCapture


def import_captures(session, rows):
    counts = dict(reviewed=0, unknown=0, conflicting=0)
    for raw in rows:
        capture = QualityCapture.model_validate(raw)
        offer = session.get(Offer, (capture.shoe_id, capture.offer_key))
        if not offer or capture.source_url != offer.payload["url"]:
            raise ValueError("capture_offer_url_mismatch")
        retailer_url(capture.source_url, offer.source, offer.retailer_id)
        data = capture.model_dump(mode="json")
        identity = hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        lock = int.from_bytes(hashlib.sha256(("quality:" + offer.key).encode()).digest()[:8], "big", signed=True)
        session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": lock})
        at_same_time = list(session.scalars(select(OfferQualityEvidence.id).where(
            OfferQualityEvidence.offer_key == offer.key, OfferQualityEvidence.captured_at == capture.captured_at)))
        if any(existing != identity for existing in at_same_time):
            raise ValueError("conflicting_capture_at_same_time")
        save_evidence(session, identity, capture)
        category = extract_quality(capture.product_text)["category"]
        counts["reviewed"] += 1
        if category in ("unknown", "conflicting"):
            counts[category] += 1
    return counts


def export_queue(session, directory):
    directory.mkdir(parents=True, exist_ok=True)
    missing = list(session.execute(select(Shoe.id, Shoe.name, Shoe.slug).where(
        ~exists(select(1).where(Offer.shoe_id == Shoe.id, Offer.market == "iran")))
        .order_by(Shoe.score.desc().nullslast(), Shoe.id)))
    with (directory / "missing-domestic.csv").open("w") as handle:
        writer = csv.writer(handle)
        writer.writerow(["shoe_id", "name", "slug"])
        writer.writerows(missing)
    offers = list(session.scalars(select(Offer).where(Offer.market == "iran").order_by(Offer.key)))
    with (directory / "quality-review.jsonl").open("w") as handle:
        for offer in offers:
            # Not importable until a human checks the exact product and capture time.
            row = dict(shoe_id=offer.shoe_id, offer_key=offer.key, source_url=offer.payload["url"],
                       captured_at=None, product_text="", identity_reviewed=False)
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return dict(domestic_listings=len(offers), models_without_domestic=len(missing), extractor=VERSION)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--export", type=Path)
    group.add_argument("--input", type=Path)
    group.add_argument("--audit", type=Path, help="Fetch existing approved domestic product pages into a private review directory")
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--apply", action="store_true", help="Commit reviewed evidence (default rollback)")
    args = parser.parse_args()
    with SessionLocal() as session:
        if args.export:
            report = export_queue(session, args.export)
        elif args.audit:
            from app.importers.quality_pages import audit_pages
            if not 1 <= args.limit <= 1000:
                parser.error("limit must be 1..1000")
            rows = session.scalars(select(Offer).where(Offer.market == "iran")
                                   .order_by(Offer.key).limit(args.limit))
            offers = [dict(shoe_id=o.shoe_id, key=o.key, source=o.source, retailer_id=o.retailer_id,
                           url=o.payload["url"]) for o in rows]
            session.rollback()  # No DB transaction/locks held during network waits.
            report = audit_pages(offers, args.audit)
        else:
            with args.input.open() as handle:
                report = import_captures(session, (json.loads(line) for line in handle if line.strip()))
            if args.apply:
                session.commit()
            else:
                session.rollback()
            report["applied"] = args.apply
        print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
