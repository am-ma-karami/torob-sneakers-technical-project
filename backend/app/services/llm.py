"""Bounded LangChain structured calls shared by routing and grounded generation."""

import json

from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langsmith import tracing_context

from app.core.config import get_settings
from app.services.ai_runtime import provider_call, record_token_details


def generation_options(model):
    return ({"max_completion_tokens": 4000, "reasoning_effort": "low"}
            if model == "gpt-6-luna" else {"temperature": 0, "max_tokens": 1200})


def structured(schema, instructions, payload):
    settings = get_settings()
    if not settings.metis_api_key.get_secret_value():
        raise ValueError("model_not_configured")
    options = generation_options(settings.metis_model)
    encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False)
    if len(encoded) > 48000:
        raise ValueError("ai_context_budget_exceeded")
    model = ChatOpenAI(
        model=settings.metis_model,
        api_key=settings.metis_api_key,
        base_url="https://api.metisai.ir/openai/v1",
        timeout=15,
        max_retries=0,
        use_responses_api=False,
        stream_usage=False,
        **options,
    )
    prompt = ChatPromptTemplate.from_messages(
        [
            SystemMessage(content=instructions + "\nSCHEMA: " + json.dumps(schema.model_json_schema())),
            ("human", "{context}"),
        ]
    )
    with tracing_context(enabled=False), provider_call(schema.__name__, settings.metis_model) as usage:
        result = model.with_structured_output(schema, method="json_mode", include_raw=True).invoke(
            prompt.format_messages(context=encoded)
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
