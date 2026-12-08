from __future__ import annotations

from typing import Any

from .base import RawBase


class RawOrders(RawBase):
    """V1 orders: last sales, invoice info, unique code."""

    async def last_sales(self, *, params: dict[str, Any], locale: str | None = None) -> dict:
        return await self._v1(
            "GET", "/api_sellers/api/seller-last-sales", params=params, locale=locale
        )

    async def info(self, invoice_id: int, *, locale: str | None = None) -> dict:
        return await self._v1(
            "GET", f"/api_sellers/api/purchase/info/{int(invoice_id)}", locale=locale
        )

    async def unique_code(self, code: str, *, locale: str | None = None) -> dict:
        return await self._v1(
            "GET",
            f"/api_sellers/api/purchases/unique-code/{code}",
            locale=locale,
            retry=False,
        )
