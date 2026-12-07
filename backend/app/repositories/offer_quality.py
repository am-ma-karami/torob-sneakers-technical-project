from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.models.catalog import Offer, OfferQualityEvidence


def foreign_prices(session, shoe_ids):
    return list(session.scalars(select(Offer).where(
        Offer.shoe_id.in_(shoe_ids), Offer.market == "foreign",
    ).order_by(Offer.shoe_id, Offer.retailer_id, Offer.key)))


def offers_by_keys(session, shoe_id, keys):
    return list(session.scalars(select(Offer).where(Offer.shoe_id == shoe_id, Offer.key.in_(keys))))


def latest_evidence(session, keys):
    if not keys:
        return {}
    rows = session.scalars(select(OfferQualityEvidence)
        .where(OfferQualityEvidence.offer_key.in_(keys))
        .distinct(OfferQualityEvidence.offer_key)
        .order_by(OfferQualityEvidence.offer_key, OfferQualityEvidence.captured_at.desc(), OfferQualityEvidence.id.desc()))
    return {row.offer_key: row for row in rows}


def save_evidence(session, identity, capture):
    session.execute(insert(OfferQualityEvidence).values(id=identity,
        shoe_id=capture.shoe_id, offer_key=capture.offer_key,
        captured_at=capture.captured_at, payload=capture.model_dump(mode="json"))
        .on_conflict_do_nothing())
