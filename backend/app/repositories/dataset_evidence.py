"""Read-only dataset projections; never performs imports or embedding writes."""
from sqlalchemy import select

from app.models.catalog import Measurement, Offer, Shoe
from app.models.embeddings import ProductEmbedding, ProductTextEmbedding
from app.repositories.offer_quality import latest_evidence


def domestic_rows(session, identifiers=None):
    statement = select(Offer).where(Offer.market == "iran").order_by(Offer.shoe_id, Offer.key)
    if identifiers is not None:
        statement = statement.where(Offer.shoe_id.in_(identifiers))
    return list(session.scalars(statement))


def quality_rows(session, rows):
    return latest_evidence(session, [row.key for row in rows])


def products(session):
    return list(session.execute(select(Shoe.id, Shoe.slug, Shoe.name).order_by(Shoe.id)).mappings())


def catalog_facts(session):
    products = list(session.execute(select(
        Shoe.id, Shoe.slug, Shoe.name, Shoe.brand, Shoe.facets, Shoe.score, Shoe.weight, Shoe.drop,
    ).order_by(Shoe.id)).mappings())
    measurements = list(session.scalars(select(Measurement)))
    return products, measurements


def vector_counts(session):
    # Counts of stored vectors only, not claims about fresh external image contents.
    from sqlalchemy import func

    from app.embeddings.spec import MODEL_KEY
    from app.embeddings.text import KEY
    clip = dict(session.execute(select(ProductEmbedding.modality, func.count()).where(
        ProductEmbedding.model_key == MODEL_KEY).group_by(ProductEmbedding.modality)).all())
    e5 = session.scalar(select(func.count()).select_from(ProductTextEmbedding).where(ProductTextEmbedding.model_key == KEY))
    return dict(e5_text=e5 or 0, clip_text=clip.get("text", 0), clip_image=clip.get("image", 0))
