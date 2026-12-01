"""Eligibility and same-product vector evidence; no provider/model decisions here."""

from sqlalchemy import select

from app.core.observability import timed
from app.embeddings.spec import MODEL_KEY
from app.models.ai import ProductImageVersion
from app.models.catalog import Brand, Measurement, Shoe
from app.models.embeddings import ProductEmbedding, ProductTextEmbedding
from app.repositories.catalog import CatalogRepository
from app.repositories.embeddings import documents
from app.schemas.catalog import CatalogQuery


def known_brands(session):
    return list(session.scalars(select(Brand.name).order_by(Brand.name)))


def conditions(hard, legacy=None):
    fields = {k: v for k, v in hard.model_dump().items() if not k.endswith("_exclusive")}
    query = CatalogQuery.model_validate(fields)
    result = CatalogRepository.conditions(query)
    if legacy is not None:
        result += CatalogRepository.conditions(legacy.model_copy(update={"q": ""}))
    for prefix, metric_key, unit, column in [
        ("weight", "weight_g", "g", Shoe.weight),
        ("drop", "drop_mm", "mm", Shoe.drop),
    ]:
        if any(getattr(hard, prefix + "_" + side) is not None for side in ("min", "max")):
            result.append(
                select(Measurement.shoe_id)
                .where(
                    Measurement.shoe_id == Shoe.id,
                    Measurement.key == metric_key,
                    Measurement.unit == unit,
                    Measurement.value == column,
                    Measurement.provenance["origin"].as_string().in_(["lab_measured", "manufacturer_stated"]),
                )
                .exists()
            )
        for side in ("min", "max"):
            key = prefix + "_" + side
            value = getattr(hard, key)
            if value is not None and getattr(hard, key + "_exclusive"):
                result.append(column > value if side == "min" else column < value)
    return result


@timed("sql_filter")
def eligible(session, hard, legacy=None, identifiers=None):
    statement = select(Shoe).where(*conditions(hard, legacy)).order_by(Shoe.id)
    if identifiers is not None:
        statement = statement.where(Shoe.id.in_(identifiers)).execution_options(populate_existing=True)
    return list(session.scalars(statement))


@timed("catalog_evidence")
def evidence(session, products):
    ids = [p.id for p in products]
    return {doc.shoe_id: doc for doc in documents(session, ids)} if ids else {}


@timed("vector_retrieval")
def semantic_scores(session, docs, vector):
    values: dict[int, dict[str, float]] = {sid: {} for sid in docs}
    if not docs:
        return values
    versions = {v.shoe_id: v for v in session.scalars(select(ProductImageVersion).where(ProductImageVersion.shoe_id.in_(list(docs))))}
    rows = session.execute(
        select(
            ProductEmbedding.shoe_id,
            ProductEmbedding.modality,
            ProductEmbedding.content_hash,
            ProductEmbedding.provenance,
            ProductEmbedding.embedding.cosine_distance(vector).label("distance"),
        ).where(ProductEmbedding.model_key == MODEL_KEY, ProductEmbedding.shoe_id.in_(list(docs)))
    )
    for row in rows:
        doc = docs[row.shoe_id]
        fresh = (
            row.content_hash == doc.content_hash
            if row.modality == "text"
            else row.provenance.get("source_url") == doc.image_url
        )
        if fresh:
            if row.modality == 'image' and row.shoe_id in versions:
                version = versions[row.shoe_id]
                if version.url != doc.image_url or version.sha256 != row.provenance.get('photo', {}).get('sha256'):
                    continue
            values[row.shoe_id][row.modality] = max(0.0, min(1.0, 1 - float(row.distance)))
    return values


def has_multilingual_text(session, docs):
    from app.embeddings.text import KEY
    return session.scalar(select(ProductTextEmbedding.shoe_id).where(
        ProductTextEmbedding.model_key == KEY, ProductTextEmbedding.shoe_id.in_(list(docs))).limit(1)) is not None


@timed("text_vector_retrieval")
def multilingual_scores(session, docs, vector):
    from app.embeddings.text import KEY
    rows = session.execute(select(ProductTextEmbedding.shoe_id, ProductTextEmbedding.content_hash,
        ProductTextEmbedding.embedding.cosine_distance(vector).label('distance')).where(
            ProductTextEmbedding.model_key == KEY, ProductTextEmbedding.shoe_id.in_(list(docs))))
    return {r.shoe_id: max(0.,min(1.,1-float(r.distance))) for r in rows
            if r.content_hash == docs[r.shoe_id].content_hash}


def reference_vector(session, shoe_id):
    """Same-model CLIP reference for an explicitly selected similar-shoe request."""
    import math

    docs = documents(session, [shoe_id])
    if len(docs) != 1:
        return None
    doc = docs[0]
    version = session.get(ProductImageVersion, shoe_id)
    rows = session.scalars(
        select(ProductEmbedding).where(
            ProductEmbedding.model_key == MODEL_KEY, ProductEmbedding.shoe_id == shoe_id
        )
    )
    vectors = [
        list(row.embedding)
        for row in rows
        if (row.modality == "text" and row.content_hash == doc.content_hash)
        or (row.modality == "image" and row.provenance.get("source_url") == doc.image_url
            and (version is None or (version.url == doc.image_url and
                 version.sha256 == row.provenance.get('photo', {}).get('sha256'))))
    ]
    if not vectors:
        return None
    pooled = [sum(float(v[i]) for v in vectors) / len(vectors) for i in range(512)]
    norm = math.sqrt(sum(v * v for v in pooled))
    return [v / norm for v in pooled] if norm > 0 else None
