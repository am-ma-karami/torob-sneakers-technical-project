"""Deterministic egress guards; no prompts, credentials or user text are logged."""

import re
import unicodedata

_CREDENTIAL = re.compile(
    r"\b(?:tpsg-|sk-(?:proj-|svcacct-)?)[A-Za-z0-9_-]{20,}"
    r"|\b(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}"
    r"|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
    r"|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----"
    r"|\bBearer\s+[A-Za-z0-9._~+/-]{24,}", re.I,
)


class SensitiveAIContext(ValueError):
    pass


def canonical_security_text(text):
    value = unicodedata.normalize("NFKC", text)
    return " ".join("".join(c for c in value if unicodedata.category(c) != "Cf").split())


def sensitive_context(text, secrets=()):
    value = canonical_security_text(text)
    return bool(_CREDENTIAL.search(value)) or any(
        len(secret) >= 16 and canonical_security_text(secret) in value for secret in secrets if secret
    )


def require_safe_context(text, secrets=()):
    if sensitive_context(text, secrets):
        raise SensitiveAIContext("sensitive_ai_context")
