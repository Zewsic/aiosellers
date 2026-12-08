from __future__ import annotations

from typing import Any

from .base import RawBase


class RawCategories(RawBase):
    async def list(self, *, params: dict[str, Any], locale: str | None = None) -> dict:
        return await self._v2("GET", "/api_sellers/v2/categories", params=params, locale=locale)

    async def search(self, *, params: dict[str, Any], locale: str | None = None) -> dict:
        return await self._v2(
            "GET", "/api_sellers/v2/categories/search", params=params, locale=locale
        )

    async def legacy(self, *, params: dict[str, Any], locale: str | None = None) -> dict:
        return await self._v1("GET", "/api_sellers/api/categories", params=params, locale=locale)
