"""Stable internal categories; error strings/payloads never enter diagnostics."""


class EvidenceValidationError(ValueError):
    def __init__(self, code, reason=None):
        self.code = code
        super().__init__(reason or code)
