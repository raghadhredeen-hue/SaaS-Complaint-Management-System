"""The parent of every error raised when a business rule refuses a request.

Use cases raise subclasses of `DomainRuleViolation` and never build HTTP
responses. The translation to an HTTP status and an `ApiErrorCode` happens in
one place: `complaint_api/domain_error_http_mapping.py`.
"""

from collections.abc import Mapping


class DomainRuleViolation(Exception):
    def __init__(self, message: str, details: Mapping[str, object] | None = None) -> None:
        super().__init__(message)
        self.details: Mapping[str, object] = dict(details or {})
