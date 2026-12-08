"""Current-turn extraction through the common bounded LangChain service."""

from app.core.observability import timed
from app.schemas.search import CatalogSearchTool, SearchIntent
from app.services.ai_prompts import ADVISOR_TURN
from app.services.ai_runtime import AIQuotaExceeded
from app.services.llm import structured
from app.services.search_intent import (
    IntentNeedsClarification,
    IntentUnavailable,
    canonical_interpretation,
    intent_instructions,
    validate_intent,
)


@timed("intent_extraction")
def extract_turn(message, previous, question, brands):
    from app.services.advisor_tools import catalog_tool_enabled
    schema = CatalogSearchTool if catalog_tool_enabled.get() else SearchIntent
    try:
        parsed = structured(schema, intent_instructions(brands) + ADVISOR_TURN,
                            {"PREVIOUS": previous, "QUESTION": question, "CURRENT_MESSAGE": message})
    except AIQuotaExceeded:
        raise
    except Exception as error:
        raise IntentUnavailable("advisor_intent_unavailable") from error
    try:
        return canonical_interpretation(validate_intent(parsed.model_dump(), message, brands), message)
    except ValueError as error:
        raise IntentNeedsClarification("advisor_intent_needs_clarification") from error
