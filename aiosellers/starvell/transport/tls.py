"""HTTP transport for Starvell.

Two explicit credential boundaries:

* Seller API (``https://api-seller.starvell.com``) sends only ``X-Api-Key``.
* Website API (``https://starvell.com``) sends only ``Cookie: session=...``.

Neither boundary is ever tried as a fallback for the other, and redirects are
disabled so credentials cannot follow a redirect to another origin.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import time
from collections import deque
from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Literal
from urllib.parse import urlencode

from pydantic import BaseModel

from ...network import install_async_tls
from ..core.config import StarvellConfig
from ..core.exceptions import (
    AccountBannedError,
    ApiKeyRequiredError,
    ApiValidationError,
    ConflictError,
    ForbiddenError,
    IpNotAllowedError,
    NotFoundError,
    RateLimitedError,
    RequestFailedError,
    ServerError,
    SessionRequiredError,
    StarvellError,
    UnauthorizedError,
)

Gateway = Literal["seller", "website"]

# Account-wide request buckets documented by Starvell.
BUCKET_LIMITS: dict[str, int] = {
    "chats.list": 90,
    "chats.get": 90,
    "messages.list": 60,
    "messages.send": 60,
    "messages.image": 10,
    "orders.list": 60,
    "orders.mark": 60,
    "orders.refund": 30,
    "reviews.list": 60,
    "reviews.response": 30,
    "offers.update": 25,
    "offers.partial": 100,
    "offers.bump": 30,
}
_BUCKET_PERIOD = 60.0


def response_json(response: Any) -> Any:
    """Decode a tls_requests response body."""
    if hasattr(response, "json"):
        try:
            data = response.json()
        except Exception:
            data = None
        else:
            if not inspect.isawaitable(data) and data is not None:
                return data
    text = getattr(response, "text", "") or ""
    if isinstance(text, bytes):
        text = text.decode("utf-8", "replace")
    return json.loads(text or "null")


def _jsonable(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return _jsonable(value.model_dump(by_alias=True, mode="json"))
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return value


class _RateBucket:
    def __init__(self, limit: int, period: float = _BUCKET_PERIOD) -> None:
        self._limit = max(1, limit)
        self._period = period
        self._stamps: deque[float] = deque()

    async def acquire(self, sleep: Callable[[float], Any] = asyncio.sleep) -> None:
        while True:
            now = time.monotonic()
            cutoff = now - self._period
            while self._stamps and self._stamps[0] <= cutoff:
                self._stamps.popleft()
            if len(self._stamps) < self._limit:
                self._stamps.append(now)
                return
            delay = self._stamps[0] + self._period - now
            if delay > 0:
                await sleep(delay)


class StarvellTransport:
    """Credential-isolated HTTP access to the Seller and website APIs."""

    def __init__(self, config, *, http: Any = None) -> None:
        self._config: StarvellConfig = (
            config if isinstance(config, StarvellConfig) else StarvellConfig.from_client(config)
        )
        self._injected = http
        self._seller_http = http if http is not None else self._build_client()
        self._website_http = http if http is not None else self._build_client()
        self._buckets: dict[str, _RateBucket] = {}
        self._rate_limited_until = 0.0

    def _build_client(self):
        from tls_requests import AsyncClient  # type: ignore

        install_async_tls()
        kwargs: dict[str, Any] = {
            "timeout": self._config.request_timeout,
            "headers": {
                "accept": "application/json",
                "user-agent": self._config.user_agent,
            },
            "follow_redirects": False,
        }
        if self._config.proxy is not None:
            kwargs["proxy"] = self._config.proxy
        return AsyncClient(**kwargs)

    @property
    def config(self) -> StarvellConfig:
        return self._config

    @property
    def seller_available(self) -> bool:
        return self._config.api_key is not None

    @property
    def website_available(self) -> bool:
        return self._config.session is not None

    async def close(self) -> None:
        clients = []
        if self._injected is None:
            for client in (self._seller_http, self._website_http):
                if all(client is not other for other in clients):
                    clients.append(client)
        else:
            clients.append(self._seller_http)
        self._seller_http = None
        self._website_http = None
        for client in clients:
            await _close_client(client)

    def _bucket(self, name: str | None) -> _RateBucket | None:
        if not name:
            return None
        limit = BUCKET_LIMITS.get(name)
        if limit is None:
            return None
        bucket = self._buckets.get(name)
        if bucket is None:
            bucket = _RateBucket(limit)
            self._buckets[name] = bucket
        return bucket

    def _headers(self, gateway: Gateway) -> dict[str, str]:
        headers = {
            "accept": "application/json",
            "user-agent": self._config.user_agent,
        }
        if gateway == "seller":
            headers["X-Api-Key"] = self._config.api_key or ""
        else:
            headers["Cookie"] = f"session={self._config.session or ''}"
        return headers

    def _base_url(self, gateway: Gateway) -> str:
        if gateway == "seller":
            return self._config.seller_base_url.rstrip("/")
        return self._config.website_base_url.rstrip("/")

    async def request(
        self,
        gateway: Gateway,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        files: Any = None,
        bucket: str | None = None,
        timeout: float | None = None,
    ) -> Any:
        self._check_credentials(gateway)
        limiter = self._bucket(bucket)
        if limiter is not None:
            await limiter.acquire()
        delay = self._rate_limited_until - time.monotonic()
        if delay > 0:
            await asyncio.sleep(delay)
        url = self._build_url(gateway, path, params)
        headers = self._headers(gateway)
        client = self._seller_http if gateway == "seller" else self._website_http
        verb = method.upper()
        kwargs: dict[str, Any] = {"headers": headers, "follow_redirects": False}
        if json_body is not None:
            kwargs["json"] = _jsonable(json_body)
        if files is not None:
            kwargs["files"] = files
        if timeout is not None:
            kwargs["timeout"] = timeout
        try:
            response = await client.request(verb, url, **kwargs)
        except asyncio.CancelledError:
            raise
        except (OSError, TimeoutError) as exc:
            raise RequestFailedError(
                f"{verb} {url} transport failure: {exc}",
            ) from exc
        return self._decode(response, verb, url)

    def _check_credentials(self, gateway: Gateway) -> None:
        if gateway == "seller":
            if not self._config.api_key:
                raise ApiKeyRequiredError("Starvell Seller API requires api_key")
        elif not self._config.session:
            raise SessionRequiredError("Starvell website API requires session")

    def _build_url(self, gateway: Gateway, path: str, params: dict[str, Any] | None) -> str:
        # Only API-relative paths are allowed: credentials must never follow a
        # caller-supplied absolute URL.
        base = self._base_url(gateway) + "/" + path.lstrip("/")
        query = {key: value for key, value in (params or {}).items() if value is not None}
        if query:
            base += ("&" if "?" in base else "?") + urlencode(query, doseq=True)
        return base

    def _decode(self, response: Any, verb: str, url: str) -> Any:
        status = getattr(response, "status_code", None)
        text = getattr(response, "text", "") or ""
        if isinstance(text, bytes):
            text = text.decode("utf-8", "replace")
        payload: Any = None
        parse_failed = False
        if text.strip():
            try:
                payload = json.loads(text)
            except ValueError:
                parse_failed = True
        if payload is None and not parse_failed and status is not None and 200 <= status < 300:
            try:
                payload = response_json(response)
            except Exception:
                payload = None
        code, message, retry_after, error_id = _error_fields(payload)
        if retry_after is None:
            retry_after = _header_retry_after(response)
        message = message or f"{verb} {url} answered {status}"
        if status is not None and status >= 400 or status in (301, 302, 303, 307, 308):
            error = self._error_for(
                status,
                message,
                payload=payload if payload is not None else text,
                code=code,
                retry_after=retry_after,
                error_id=error_id,
            )
            if (
                isinstance(error, RateLimitedError)
                and retry_after
                and code in (None, "RATE_LIMITED")
            ):
                self._rate_limited_until = max(
                    self._rate_limited_until, time.monotonic() + retry_after
                )
            raise error
        if status is not None and 300 <= status < 400:
            raise RequestFailedError(
                f"{verb} {url} answered redirect {status}",
                status_code=status,
                body=payload if payload is not None else text,
                code=code,
            )
        if parse_failed or (text.strip() and payload is None):
            raise RequestFailedError(
                f"{verb} {url} answered non-json",
                status_code=status,
                body=text,
            )
        return payload

    def _error_for(
        self,
        status: int | None,
        message: str,
        *,
        payload: Any,
        code: str | None,
        retry_after: int | None,
        error_id: str | None,
    ) -> StarvellError:
        kwargs = {
            "status_code": status,
            "body": payload,
            "code": code,
            "retry_after": retry_after,
            "error_id": error_id,
        }
        if status == 401:
            return UnauthorizedError(message, **kwargs)
        if status == 403:
            if code == "ACCOUNT_IS_BANNED":
                return AccountBannedError(message, **kwargs)
            if code == "API_KEY_IP_NOT_ALLOWED":
                return IpNotAllowedError(message, **kwargs)
            return ForbiddenError(message, **kwargs)
        if status == 429:
            return RateLimitedError(message, **kwargs)
        if status == 400:
            return ApiValidationError(message, **kwargs)
        if status == 404:
            return NotFoundError(message, **kwargs)
        if status == 409:
            return ConflictError(message, **kwargs)
        if status is not None and status >= 500:
            return ServerError(message, **kwargs)
        return RequestFailedError(message, **kwargs)


def _error_fields(payload: Any) -> tuple[str | None, str, int | None, str | None]:
    if not isinstance(payload, dict):
        if isinstance(payload, str):
            return None, payload[:500], None, None
        return None, "", None, None
    error = payload.get("error")
    if isinstance(error, dict):
        code = error.get("code")
        message = error.get("message")
        retry_after = _as_int(error.get("retryAfter"))
        error_id = error.get("errorId")
        return (
            str(code) if code is not None else None,
            str(message) if message is not None else "",
            retry_after,
            str(error_id) if error_id is not None else None,
        )
    code = payload.get("code")
    message = payload.get("message")
    retry_after = _as_int(payload.get("retryAfter"))
    error_id = payload.get("errorId")
    return (
        str(code) if code is not None else None,
        str(message) if message is not None else "",
        retry_after,
        str(error_id) if error_id is not None else None,
    )


def _as_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _header_retry_after(response: Any) -> int | None:
    headers = getattr(response, "headers", None)
    if not headers:
        return None
    try:
        value = headers.get("Retry-After") or headers.get("retry-after")
    except Exception:
        return None
    return _as_int(value)


async def _close_client(client: Any) -> None:
    if client is None:
        return
    close = getattr(client, "aclose", None) or getattr(client, "close", None)
    if close is None:
        return
    result = close()
    if inspect.isawaitable(result):
        await result
