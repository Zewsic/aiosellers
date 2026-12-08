from __future__ import annotations

from typing import Any

from .base import RawBase


class RawReviews(RawBase):
    async def list(self, *, params: dict[str, Any], locale: str | None = None) -> dict:
        return await self._v1("GET", "/api_sellers/api/reviews", params=params, locale=locale)
