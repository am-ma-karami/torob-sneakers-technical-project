"""Task-specific memory views; no transcript summaries or inferred historical intent."""
from copy import deepcopy

from app.schemas.search import SearchIntent


def result_requirements(conversation, scope):
    key = "previous_requirements" if scope == "previous" else "result_requirements"
    saved = conversation.get(key)
    verified = bool(saved)
    # Current intent is a safe legacy fallback only for the current result scope.
    values = saved or (conversation["intent"] if scope == "current" else SearchIntent().model_dump())
    result = deepcopy(SearchIntent.model_validate(values).model_dump())
    result["snapshot_requirements_verified"] = verified
    return result
