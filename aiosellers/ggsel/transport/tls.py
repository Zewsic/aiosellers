from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import time
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from urllib.parse import urlencode

from ...network import install_async_tls
from ..core.config import GGSelConfig
from ..core.exceptions import (
    ApiError,
    RateLimitedError,
    RequestFailedError,
    TokenRequiredError,
    UnauthorizedError,
)

Auth = Literal["v2", "v1", "none"]


def response_json(response: Any) -> Any:
    """Decode a tls_requests response body."""
    if hasattr(response, "json"):
        try:
            data = response.json()
        except Exception:
            data = None
        else:
            if not inspect.isawaitable(data):
                return data
    text = getattr(response, "text", "") or ""
    if isinstance(text, bytes):
        text = text.decode("utf-8", "replace")
    return json.loads(text or "null")


class GGSelTransport:
    """One tls_requests session for a GGSel api key.

    V2 authenticates with the `Authorization` header. V1 takes `token` in the
    query string, and that token comes from `POST /api_sellers/api/apilogin`
    signed with the same api key. Both are kept here so callers never see it.
    """

    def __init__(self, config, *, http: Any = None) -> None:
        self._config = GGSelConfig.from_client(config)
        if http is not None:
            self._client = http
        else:
            from tls_requests import AsyncClient  # type: ignore

            install_async_tls()
            self._client = AsyncClient(
                timeout=self._config.request_timeout,
                headers={"accept": "application/json", "user-agent": "aiosellers/ggsel"},
            )
        self._lock = asyncio.Lock()
        self._token: str | None = None
        self._token_until: datetime | None = None
        self.seller_id: int | None = self._config.seller_id
        self.last_refresh: float = 0.0

    @property
    def config(self) -> GGSelConfig:
        return self._config

    @property
    def api_key(self) -> str:
        return self._config.api_key

    @property
    def locale(self) -> str:
        return self._config.locale

    @property
    def token_valid_thru(self) -> datetime | None:
        """Expiry of the cached V1 token."""
        return self._token_until

    async def close(self) -> None:
        close = getattr(self._client, "aclose", None) or getattr(self._client, "close", None)
        if close is None:
            return
        result = close()
        if inspect.isawaitable(result):
            await result

    def _url(self, path: str) -> str:
        if path.startswith("http://") or path.startswith("https://"):
            return path
        return self._config.base_url + path.lstrip("/")

    def _headers(self, auth: Auth, locale: str | None) -> dict[str, str]:
        headers = {
            "accept": "application/json",
            "locale": locale or self._config.locale,
            "lang": self._config.lang,
        }
        if auth == "v2":
            headers["authorization"] = self._config.api_key
        return headers

    async def token(self, *, force: bool = False) -> str:
        """V1 access token, refreshed before `valid_thru`."""
        async with self._lock:
            if not force and self._token and self._valid(self._token_until):
                return self._token
            if self._config.seller_id is None:
                raise TokenRequiredError("V1 calls need seller_id together with api_key")
            stamp = str(int(time.time()))
            payload = {
                "seller_id": self._config.seller_id,
                "timestamp": stamp,
                "sign": hashlib.sha256(f"{self._config.api_key}{stamp}".encode()).hexdigest(),
            }
            try:
                data = await self._exchange("POST", "/api_sellers/api/apilogin", json_body=payload)
            except (UnauthorizedError, RequestFailedError) as exc:
                raise UnauthorizedError(
                    exc.message or "ggsel rejected the api key",
                    status_code=exc.status_code,
                    body=exc.body,
                    code=exc.code,
                ) from exc
            token = str((data or {}).get("token") or "")
            if not token:
                raise RequestFailedError("apilogin returned no token", body=data)
            self._token = token
            self._token_until = _parse_stamp((data or {}).get("valid_thru"))
            seller_id = (data or {}).get("seller_id")
            if isinstance(seller_id, int):
                self.seller_id = seller_id
            self.last_refresh = time.monotonic()
            return token

    @staticmethod
    def _valid(until: datetime | None) -> bool:
        if until is None:
            return True
        return until - datetime.now(UTC) > timedelta(seconds=30)

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json_body: Any = None,
        data: dict | None = None,
        headers: dict[str, str] | None = None,
        locale: str | None = None,
        auth: Auth = "v2",
        v1_envelope: bool = False,
        retry: bool = True,
    ) -> Any:
        query = dict(params or {})
        if auth == "v1":
            query["token"] = await self.token()
        attempts = self._config.max_retries + 1 if retry else 1
        last: BaseException | None = None
        for attempt in range(attempts):
            if attempt:
                await asyncio.sleep(0.4 * attempt)
            try:
                payload = await self._exchange(
                    method,
                    path,
                    params=query,
                    json_body=json_body,
                    data=data,
                    headers=headers,
                    locale=locale,
                    auth=auth,
                )
            except RateLimitedError as exc:
                last = exc
                continue
            except (OSError, TimeoutError) as exc:
                last = exc
                continue
            if v1_envelope:
                _raise_v1(payload)
            return payload
        raise RequestFailedError(str(last or "ggsel request failed"), body=last)

    async def _exchange(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json_body: Any = None,
        data: dict | None = None,
        headers: dict[str, str] | None = None,
        locale: str | None = None,
        auth: Auth = "v2",
    ) -> Any:
        url = self._url(path)
        query = {key: value for key, value in (params or {}).items() if value is not None}
        if query:
            url += ("&" if "?" in url else "?") + urlencode(query, doseq=True)
        request_headers = self._headers(auth, locale)
        if headers:
            request_headers.update({key.lower(): value for key, value in headers.items()})
        verb = method.upper()
        response = await self._client.request(
            verb,
            url,
            headers=request_headers,
            json=json_body,
            data=data,
        )
        return _decode(response, verb, url)


def _decode(response: Any, verb: str, url: str) -> Any:
    status = getattr(response, "status_code", None)
    text = getattr(response, "text", "") or ""
    if isinstance(text, bytes):
        text = text.decode("utf-8", "replace")
    payload: Any = None
    if text.strip():
        try:
            payload = json.loads(text)
        except ValueError:
            payload = None
    if status in (401, 403):
        raise UnauthorizedError(
            "ggsel rejected the api key" if status == 401 else "ggsel forbade the call",
            status_code=status,
            body=payload if payload is not None else text,
            code=_first_code(payload),
        )
    if status == 429:
        raise RateLimitedError("ggsel rate limit", status_code=status, body=payload)
    if status is not None and status >= 400:
        api_error = ApiError.from_payload(payload, status_code=status)
        if api_error is not None:
            raise api_error
        if isinstance(payload, dict) and payload.get("retdesc"):
            raise RequestFailedError(
                str(payload.get("retdesc")),
                status_code=status,
                body=payload,
                code=str(payload.get("retval", "")),
            )
        raise RequestFailedError(
            f"{verb} {url} answered {status}",
            status_code=status,
            body=payload if payload is not None else text,
        )
    if payload is None:
        raise RequestFailedError(f"{verb} {url} answered no json", status_code=status, body=text)
    return payload


def _first_code(payload: Any) -> str | None:
    errors = payload.get("errors") if isinstance(payload, dict) else None
    if isinstance(errors, list) and errors and isinstance(errors[0], dict):
        code = errors[0].get("code")
        return None if code is None else str(code)
    return None


def _raise_v1(payload: Any) -> None:
    """V1 answers 200 with ``retval`` 0 on success and a message otherwise."""
    if not isinstance(payload, dict) or "retval" not in payload:
        return
    try:
        retval = int(payload.get("retval") or 0)
    except (TypeError, ValueError):
        return
    if retval == 0:
        return
    raise RequestFailedError(
        str(payload.get("retdesc") or payload.get("desc") or "ggsel v1 error"),
        body=payload,
        code=str(retval),
    )


def _parse_stamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)
