"""Local same-space query encoder and unified recommendation entry point."""

import math
import threading
from functools import lru_cache
from types import SimpleNamespace

from app.core.config import get_settings
from app.core.observability import timed
from app.embeddings.clip import ClipEncoder

_lock = threading.Lock()


class SearchUnavailable(ValueError):
    pass


@lru_cache(maxsize=1)
def encoder():
    return ClipEncoder(get_settings().embedding_cache_dir / "model", device="cpu", local_files_only=True)


@lru_cache(maxsize=128)
@timed("clip_query_encoding")
def query_vector(english):
    # Serialized local inference bounds memory/CPU use across concurrent requests.
    with _lock:
        clip = encoder()
        # Combined filters can exceed one CLIP context; preserve all tokens using
        # the same normalized chunk pooling as product specification embeddings.
        vector, _ = clip.text(SimpleNamespace(name="Footwear search", statements=[english]))
    if len(vector) != 512 or not all(math.isfinite(v) for v in vector):
        raise SearchUnavailable("invalid_query_vector")
    return vector


@lru_cache(maxsize=1)
def text_encoder():
    from app.embeddings.text import TextEncoder
    return TextEncoder(get_settings().embedding_cache_dir / "e5")


@lru_cache(maxsize=128)
@timed("e5_query_encoding")
def text_query_vector(text):
    with _lock:
        vector = text_encoder().encode([text], query=True)[0]
    if len(vector) != 384 or not all(math.isfinite(v) for v in vector):
        raise SearchUnavailable('invalid_multilingual_vector')
    return vector


def search(session, request, *, owner=None):
    from app.services.recommendations import search as recommend

    result = recommend(session, request, query_vector)
    if request.q and result["status"] == "ok" and result["items"]:
        from app.services.rag_generation import answer

        requirements = dict(
            hard_filters=result["applied_hard_filters"], preferences=result["applied_preferences"]
        )
        parameters = dict(
            identifiers=[x["product_id"] for x in result["items"]],
            kind="recommendation",
            message=request.q,
            requirements=requirements,
            result=result,
        )
        if request.defer_explanation and owner:
            from app.services.ai_jobs import enqueue
            result['explanation_job_id'] = enqueue(session, owner, parameters)
            session.commit()
            return result
        result['grounded_response'] = answer(session, **parameters)
        invalid = set(result["grounded_response"].get("invalidated_product_ids", []))
        if invalid:
            result["items"] = [x for x in result["items"] if x["product_id"] not in invalid]
            result["returned"] = len(result["items"])
            result["degraded_reason"] = "catalog_changed_during_generation"
    return result
