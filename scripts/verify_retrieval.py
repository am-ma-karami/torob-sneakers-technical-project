"""Read-only real-vector/RAG audit. --encoders uses cached local weights, never a provider."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import numpy as np
from app.core.config import ROOT
from app.db.session import SessionLocal
from app.embeddings.spec import MODEL_KEY, MODEL_SPEC
from app.embeddings.text import KEY, SPEC, passage
from app.models.catalog import Measurement
from app.models.embeddings import EmbeddingModel, ProductEmbedding, ProductTextEmbedding
from app.repositories.embeddings import documents
from app.schemas.search import SearchIntent, SearchRequest
from app.services import rag_generation, recommendations
from app.services.rag_context import build, retrieve
from sqlalchemy import select


def cosine(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def verify(encoders=False):
    started = perf_counter()
    report = dict(generated_at=datetime.now(timezone.utc).isoformat(), paid_calls=0, writes=0, errors=[])
    with SessionLocal() as session:
        session.connection().exec_driver_sql("SET TRANSACTION READ ONLY")
        docs = {d.shoe_id: d for d in documents(session)}
        clip = list(session.scalars(select(ProductEmbedding).where(ProductEmbedding.model_key == MODEL_KEY)))
        e5 = list(session.scalars(select(ProductTextEmbedding).where(ProductTextEmbedding.model_key == KEY)))
        assert session.get(EmbeddingModel, MODEL_KEY).configuration == MODEL_SPEC
        assert session.get(EmbeddingModel, KEY).configuration == SPEC
        for row in [*clip, *e5]:
            v = np.asarray(row.embedding)
            if not np.isfinite(v).all() or abs(float(np.linalg.norm(v)) - 1) > 0.0001:
                report["errors"].append(f"invalid_vector:{row.shoe_id}")
        by_clip = {(r.shoe_id, r.modality): r for r in clip}
        by_e5 = {r.shoe_id: r for r in e5}
        cached = {}
        for sid, doc in docs.items():
            for modality in ("text", "image"):
                row = by_clip.get((sid, modality))
                if row is None:
                    report["errors"].append(f"missing_clip_{modality}:{sid}")
                elif modality == "text" and row.content_hash != doc.content_hash:
                    report["errors"].append(f"stale_clip_text:{sid}")
                elif modality == "image":
                    if row.provenance.get("source_url") != doc.image_url:
                        report["errors"].append(f"stale_image_url:{sid}")
                    path = (
                        ROOT
                        / ".local/embeddings/images"
                        / (hashlib.sha256(doc.image_url.encode()).hexdigest() + ".image")
                    )
                    if path.exists():
                        digest = hashlib.sha256(path.read_bytes()).hexdigest()
                        if digest != row.provenance.get("photo", {}).get("sha256"):
                            report["errors"].append(f"image_bytes_mismatch:{sid}")
                        cached[sid] = path
            if sid not in by_e5 or by_e5[sid].content_hash != doc.content_hash:
                report["errors"].append(f"missing_or_stale_e5:{sid}")
        report.update(
            products=len(docs),
            clip_vectors=len(clip),
            e5_vectors=len(e5),
            cached_images_verified=len(cached),
            dimensions=dict(clip=512, e5=384),
        )
        ids = [40586, 40390, 41349]
        context = build(
            retrieve(session, ids),
            kind="compare",
            message="کدام سبک‌تر و نرم‌تر است؟",
            requirements={},
            attributes=["weight", "foam"],
        )
        answer = rag_generation.answer(
            session,
            identifiers=ids,
            kind="compare",
            message="وزن و فوم",
            requirements={},
            attributes=["weight", "foam"],
        )
        truth = {
            (r.shoe_id, r.key): r
            for r in session.scalars(select(Measurement).where(Measurement.shoe_id.in_(ids)))
        }
        numeric = 0
        for claim in answer["claims"]:
            if len(claim["product_ids"]) == 1:
                metric = truth.get((claim["product_ids"][0], claim["field"]))
                if metric:
                    assert claim["value"] == metric.value and claim["unit"] == metric.unit
                    numeric += 1
        assert numeric >= 3 and answer["validation_status"] == "deterministic_verified"
        assert set(context["required_fact_ids"]) <= {c["evidence_id"] for c in answer["claims"]}
        report["rag"] = dict(
            sql_numeric_claims_verified=numeric,
            product_ids=answer["referenced_product_ids"],
            source=answer["generation_source"],
        )
        if encoders:
            from app.services.search import encoder, query_vector, text_encoder

            clip_encoder = encoder()
            e5_encoder = text_encoder()
            report["recomputed"] = []
            for sid in ids:
                doc = docs[sid]
                text, _ = clip_encoder.text(doc)
                image = clip_encoder.images([cached[sid]])[0]
                multilingual = e5_encoder.encode([passage(doc)])[0]
                similarities = dict(
                    clip_text=cosine(text, by_clip[(sid, "text")].embedding),
                    clip_image=cosine(image, by_clip[(sid, "image")].embedding),
                    e5_text=cosine(multilingual, by_e5[sid].embedding),
                )
                assert min(similarities.values()) > 0.999, similarities
                report["recomputed"].append(dict(product_id=sid, cosines=similarities))
            report["queries"] = []
            for q, semantic, hard, prefs in [
                (
                    "برای دویدن کفش سبک",
                    "light running shoes",
                    {"category": ["running-shoes"]},
                    {"weight": "light"},
                ),
                (
                    "نایک زیر 250 گرم",
                    "Nike shoes under 250 grams",
                    {"brand": ["Nike"], "weight_max": 250, "weight_max_exclusive": True},
                    {},
                ),
                ("adidas Adizero EVO SL", "adidas Adizero EVO SL", {}, {}),
                ("کفش با ظاهر حجیم", "chunky looking shoes", {}, {}),
            ]:
                t = perf_counter()
                r = recommendations.search(
                    session,
                    SearchRequest(q=q, hard_filters=hard, preferences=prefs),
                    query_vector,
                    validated_intent=SearchIntent(semantic_query=semantic),
                )
                assert r["returned"] == 9 and not r["degraded_reason"]
                assert all(not hard.get("brand") or p["brand"] in hard["brand"] for p in r["items"])
                assert all(
                    hard.get("weight_max") is None or p["weight_g"] < hard["weight_max"] for p in r["items"]
                )
                if q == "adidas Adizero EVO SL":
                    assert r["items"][0]["product_id"] == 40586
                report["queries"].append(
                    dict(
                        query=q,
                        ids=[p["product_id"] for p in r["items"]],
                        elapsed_ms=round((perf_counter() - t) * 1000, 2),
                        policy=r["model_policy"],
                    )
                )
    report.update(
        status="pass" if not report["errors"] else "fail",
        elapsed_ms=round((perf_counter() - started) * 1000, 2),
        limitations="Cached-image byte agreement is not a fresh remote image check; semantic descriptions are smoke cases, not human relevance labels.",
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encoders", action="store_true")
    parser.add_argument("--output", type=Path, default=Path(".local/verification/retrieval.json"))
    args = parser.parse_args()
    result = verify(args.encoders)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(
        json.dumps(
            {
                k: result[k]
                for k in (
                    "status",
                    "products",
                    "clip_vectors",
                    "e5_vectors",
                    "cached_images_verified",
                    "errors",
                    "elapsed_ms",
                )
            }
        )
    )
    raise SystemExit(0 if result["status"] == "pass" else 1)


if __name__ == "__main__":
    main()
