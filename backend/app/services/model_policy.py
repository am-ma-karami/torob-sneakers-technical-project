"""Explicit role/coverage policy; embedding spaces are never averaged together."""
from app.core.config import get_settings
from app.embeddings.spec import MODEL_KEY, MODEL_SPEC
from app.embeddings.text import KEY, SPEC

VERSION = "rad-model-roles-v1"


def roles():
    return dict(version=VERSION, intent_and_language=dict(model=get_settings().metis_model, authority="validated_proposals_only"),
                semantic_text=dict(model=SPEC['name'], key=KEY, dimensions=384),
                appearance_and_text_fallback=dict(model=MODEL_SPEC['name'], key=MODEL_KEY, dimensions=512),
                hard_constraints="SQL", ranking="deterministic_python", store_facts="verified_source_snapshots",
                images_prove_authenticity=False)


def retrieval_report(docs, semantic, e5, focus):
    identifiers = set(docs)
    return dict(version=VERSION, focus=focus, eligible_products=len(identifiers),
                e5_text_products=len(identifiers & set(e5)),
                clip_text_fallback_products=sum(sid not in e5 and "text" in semantic.get(sid, {}) for sid in identifiers),
                clip_image_products=sum("image" in semantic.get(sid, {}) for sid in identifiers),
                image_influences_ranking=focus != "technical" and any("image" in semantic.get(sid, {}) for sid in identifiers), vector_spaces_mixed=False)
