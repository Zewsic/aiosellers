"""GGSel seller API errors."""

from __future__ import annotations

from typing import Any


class GGSelError(Exception):
    """Base error for every GGSel call."""

    def __init__(
        self,
        message: str = "",
        *,
        status_code: int | None = None,
        body: Any = None,
        code: str | None = None,
        errors: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.body = body
        self.code = code
        self.errors = errors or []

    @property
    def entity(self) -> dict[str, Any] | None:
        """First error entity (``id``, ``resource``, ``description``), if any."""
        for item in self.errors:
            entity = item.get("entity")
            if isinstance(entity, dict):
                return entity
        return None


class UnauthorizedError(GGSelError):
    """API key or seller token was rejected."""


class TokenRequiredError(GGSelError):
    """A V1 call needs a seller token, but no seller_id/api_key is configured."""


class RateLimitedError(GGSelError):
    """Too many requests; retry later."""


class RequestFailedError(GGSelError):
    """Transport or HTTP failure."""


class ApiError(GGSelError):
    """The API answered with an ``errors`` list."""

    @classmethod
    def from_payload(cls, payload: Any, *, status_code: int | None = None) -> ApiError | None:
        errors = payload.get("errors") if isinstance(payload, dict) else None
        if not isinstance(errors, list) or not errors:
            return None
        codes = [str(item.get("code")) for item in errors if isinstance(item, dict)]
        return cls(
            ", ".join(code for code in codes if code) or "api error",
            status_code=status_code,
            body=payload,
            code=codes[0] if codes else None,
            errors=[item for item in errors if isinstance(item, dict)],
        )
