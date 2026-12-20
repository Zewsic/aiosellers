"""Starvell API errors."""

from __future__ import annotations

from typing import Any


class StarvellError(Exception):
    """Base error for every Starvell call."""

    def __init__(
        self,
        message: str = "",
        *,
        status_code: int | None = None,
        body: Any = None,
        code: str | None = None,
        retry_after: int | None = None,
        error_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.body = body
        self.code = code
        self.retry_after = retry_after
        self.error_id = error_id


class CredentialError(StarvellError):
    """A local credential is missing; raised before any network call."""


class ApiKeyRequiredError(CredentialError):
    """A Seller API method needs ``api_key``."""


class SessionRequiredError(CredentialError):
    """A website method needs ``session``."""


class UnauthorizedError(StarvellError):
    """The API key or session cookie was rejected (401)."""


class ForbiddenError(StarvellError):
    """Access denied (403): IP allowlist, ban, blacklist or read-only chat."""


class AccountBannedError(ForbiddenError):
    """The key owner's account is banned (403 ACCOUNT_IS_BANNED)."""


class IpNotAllowedError(ForbiddenError):
    """The request IP is not on the key's allowlist (403 API_KEY_IP_NOT_ALLOWED)."""


class RateLimitedError(StarvellError):
    """Rate limit or bump cooldown (429)."""


class ApiValidationError(StarvellError):
    """The API rejected the request payload (400)."""


class NotFoundError(StarvellError):
    """The requested entity was not found (404)."""


class ConflictError(StarvellError):
    """The request conflicts with the current state (409)."""


class ServerError(StarvellError):
    """The server answered with 5xx."""


class RequestFailedError(StarvellError):
    """Transport failure, redirect or non-JSON answer."""

    def __init__(
        self,
        message: str = "",
        *,
        status_code: int | None = None,
        body: Any = None,
        code: str | None = None,
        retry_after: int | None = None,
        error_id: str | None = None,
    ) -> None:
        super().__init__(
            message,
            status_code=status_code,
            body=body,
            code=code,
            retry_after=retry_after,
            error_id=error_id,
        )
