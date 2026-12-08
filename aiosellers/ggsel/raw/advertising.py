from __future__ import annotations

from typing import Any

from .base import RawBase


class RawAdvertising(RawBase):
    """`/api_sellers/v2/advertising`."""

    async def calculate_costs(self, body: dict[str, Any], *, locale: str | None = None) -> dict:
        return await self._v2(
            "POST",
            "/api_sellers/v2/advertising/bid_cost_calculations",
            json_body=body,
            locale=locale,
        )

    async def bids(self, *, params: dict[str, Any], locale: str | None = None) -> dict:
        return await self._v2(
            "GET", "/api_sellers/v2/advertising/bids", params=params, locale=locale
        )

    async def create_bids(self, body: dict[str, Any], *, locale: str | None = None) -> dict:
        return await self._v2(
            "POST", "/api_sellers/v2/advertising/bids", json_body=body, locale=locale
        )

    async def templates(self, *, params: dict[str, Any], locale: str | None = None) -> dict:
        return await self._v2(
            "GET", "/api_sellers/v2/advertising/templates", params=params, locale=locale
        )

    async def template(self, template_id: int, *, locale: str | None = None) -> dict:
        return await self._v2(
            "GET", f"/api_sellers/v2/advertising/templates/{int(template_id)}", locale=locale
        )

    async def create_template(self, body: dict[str, Any], *, locale: str | None = None) -> dict:
        return await self._v2(
            "POST", "/api_sellers/v2/advertising/templates", json_body=body, locale=locale
        )

    async def rename_template(
        self, template_id: int, name: str, *, locale: str | None = None
    ) -> dict:
        return await self._v2(
            "PATCH",
            f"/api_sellers/v2/advertising/templates/{int(template_id)}",
            json_body={"name": name},
            locale=locale,
        )

    async def delete_templates(self, ids: list[int], *, locale: str | None = None) -> dict:
        return await self._v2(
            "DELETE",
            "/api_sellers/v2/advertising/templates",
            json_body={"ids": [int(item) for item in ids]},
            locale=locale,
        )

    async def template_items(
        self, template_id: int, *, params: dict[str, Any], locale: str | None = None
    ) -> dict:
        return await self._v2(
            "GET",
            f"/api_sellers/v2/advertising/templates/{int(template_id)}/items",
            params=params,
            locale=locale,
        )

    async def add_template_offers(
        self, template_id: int, offer_ids: list[int], *, locale: str | None = None
    ) -> dict:
        return await self._v2(
            "POST",
            f"/api_sellers/v2/advertising/templates/{int(template_id)}/items",
            json_body={"offer_ids": [int(item) for item in offer_ids]},
            locale=locale,
        )

    async def update_template_bids(
        self, template_id: int, items: list[dict[str, Any]], *, locale: str | None = None
    ) -> dict:
        return await self._v2(
            "PUT",
            f"/api_sellers/v2/advertising/templates/{int(template_id)}/items",
            json_body={"items": items},
            locale=locale,
        )

    async def remove_template_offers(
        self, template_id: int, offer_ids: list[int], *, locale: str | None = None
    ) -> dict:
        return await self._v2(
            "DELETE",
            f"/api_sellers/v2/advertising/templates/{int(template_id)}/items",
            json_body={"offer_ids": [int(item) for item in offer_ids]},
            locale=locale,
        )
