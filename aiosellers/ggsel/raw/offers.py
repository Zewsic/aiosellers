from __future__ import annotations

from typing import Any

from .base import RawBase


class RawOffers(RawBase):
    """`/api_sellers/v2/offers`."""

    async def list(self, *, params: dict[str, Any], locale: str | None = None) -> dict:
        return await self._v2("GET", "/api_sellers/v2/offers", params=params, locale=locale)

    async def get(self, offer_id: int, *, locale: str | None = None) -> dict:
        return await self._v2("GET", f"/api_sellers/v2/offers/{int(offer_id)}", locale=locale)

    async def create(self, body: dict[str, Any], *, locale: str | None = None) -> dict:
        return await self._v2("POST", "/api_sellers/v2/offers", json_body=body, locale=locale)

    async def update(
        self, offer_id: int, body: dict[str, Any], *, locale: str | None = None
    ) -> dict:
        return await self._v2(
            "PATCH", f"/api_sellers/v2/offers/{int(offer_id)}", json_body=body, locale=locale
        )

    async def batch(self, action: str, offer_ids: list[int], *, locale: str | None = None) -> dict:
        return await self._v2(
            "POST",
            f"/api_sellers/v2/offers/batch_{action}",
            json_body={"offer_ids": [int(item) for item in offer_ids]},
            locale=locale,
        )
