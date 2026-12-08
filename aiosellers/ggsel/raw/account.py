from __future__ import annotations

from typing import Any

from .base import RawBase


class RawAccount(RawBase):
    """V1 account: balance, receipts, login."""

    async def balance(self, *, locale: str | None = None) -> dict:
        return await self._v1("GET", "/api_sellers/api/sellers/account/balance/info", locale=locale)

    async def receipts(self, *, params: dict[str, Any], locale: str | None = None) -> dict:
        return await self._v1(
            "GET", "/api_sellers/api/sellers/account/receipts", params=params, locale=locale
        )
