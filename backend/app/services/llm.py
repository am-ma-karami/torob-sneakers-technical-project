"""Bounded LangChain structured calls shared by routing and grounded generation."""

import hashlib
import json
from typing import Literal

from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langsmith import tracing_context

from app.core.ai_security import require_safe_context
from app.core.config import get_settings
from app.core.observability import event, timed
from app.services.ai_runtime import provider_call, record_token_details


def generation_options(model):
    return ({"max_completion_tokens": 4000, "reasoning_effort": "low"}
            if model == "gpt-6-luna" else {"temperature": 0, "max_tokens": 1200})


def input_upper_bound(messages):
    total = 128
    for message in messages:
        if not isinstance(message.content, str):
            raise ValueError("text_only_prompt_required")
        total += len(message.content.encode("utf-8"))
    return total


def effective_options(settings, *, tool_calling=False):
    options = generation_options(settings.metis_model)
    # Verified Metis error: gpt-6-luna Chat Completions rejects reasoning=low
    # with function tools. Keep the existing reasoning mode for other purposes.
    if tool_calling and settings.metis_model == 'gpt-6-luna':
        options['reasoning_effort'] = 'none'
    key = "max_completion_tokens" if "max_completion_tokens" in options else "max_tokens"
    options[key] = min(options[key], settings.ai_max_output_tokens)
    return options


@timed("llm_structured")
def structured(schema, instructions, payload):
    settings = get_settings()
    if not settings.metis_api_key.get_secret_value():
        raise ValueError("model_not_configured")
    options = effective_options(settings, tool_calling=schema.__name__ == 'CatalogSearchTool')
    encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False)
    if len(encoded) > 48000:
        raise ValueError("ai_context_budget_exceeded")
    require_safe_context(instructions + "\n" + encoded, secrets=(
        settings.metis_api_key.get_secret_value(), settings.ai_hash_secret.get_secret_value(),
        settings.ai_proxy_secret.get_secret_value(),
    ))
    prompt = ChatPromptTemplate.from_messages(
        [
            SystemMessage(content=instructions + "\nSCHEMA: " + json.dumps(schema.model_json_schema())),
            ("human", "{context}"),
        ]
    )
    messages = prompt.format_messages(context=encoded)
    # Byte-level tokenizers cannot emit more content tokens than UTF-8 bytes.
    # Include the SYSTEM/schema and a conservative envelope reserve; no downloads.
    # This is an upper bound, not reported or billed provider token usage.
    upper_bound = input_upper_bound(messages)
    if upper_bound > settings.ai_input_token_budget:
        raise ValueError("ai_context_budget_exceeded")
    prompt_version = hashlib.sha256((instructions + json.dumps(schema.model_json_schema())).encode()).hexdigest()[:16]
    event("ai_prompt", prompt_version=prompt_version, input_token_upper_bound=upper_bound)
    with tracing_context(enabled=False), provider_call(schema.__name__, settings.metis_model) as usage:
        model = ChatOpenAI(
            model=settings.metis_model,
            api_key=settings.metis_api_key,
            base_url="https://api.metisai.ir/openai/v1",
            timeout=(settings.metis_generation_timeout_seconds if schema.__name__ == 'GroundedDraft'
                     else settings.metis_timeout_seconds),
            max_retries=0,
            use_responses_api=False,
            stream_usage=False,
            **options,
        )

        method: Literal['function_calling', 'json_mode'] = "function_calling" if schema.__name__ == "CatalogSearchTool" else "json_mode"
        result = model.with_structured_output(schema, method=method, include_raw=True).invoke(
            messages
        )
        if isinstance(result, dict) and 'parsed' in result:
            metadata = getattr(result.get('raw'), 'usage_metadata', None) or {}
            record_token_details(metadata)
            usage['input_tokens'] = metadata.get('input_tokens')
            usage['output_tokens'] = metadata.get('output_tokens')
            if result.get('parsing_error'):
                raise ValueError('provider_structured_parse_failed')
            result = result['parsed']
        return schema.model_validate(result.model_dump() if hasattr(result, "model_dump") else result)
