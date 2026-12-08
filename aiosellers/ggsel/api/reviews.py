from __future__ import annotations

from typing import TYPE_CHECKING

from ..schemas import Review

if TYPE_CHECKING:
    from ..ggsel import GGSel


class ReviewsAPI:
    def __init__(self, client: GGSel) -> None:
        self._client = client

    def _require(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw.reviews

    async def list(
        self,
        *,
        type: str = "all",
        page: int = 1,
        count: int = 10,
        product_id: int | None = None,
        locale: str | None = None,
    ) -> list[Review]:
        payload = await self._require().list(
            params={
                "type": type,
                "page": page,
                "count": count,
                "product_id": product_id,
            },
            locale=locale,
        )
        return [Review.model_validate(item) for item in payload.get("reviews") or []]

    async def totals(self, **filters) -> dict[str, int | None]:
        """The counters that travel with the first reviews page."""
        payload = await self._require().list(
            params={"type": filters.get("type", "all"), "page": 1, "count": 1},
            locale=filters.get("locale"),
        )
        return {
            "total_pages": payload.get("totalPages"),
            "total_items": payload.get("totalItems"),
            "total_good": payload.get("totalGood"),
            "total_bad": payload.get("totalBad"),
        }
