from __future__ import annotations

from typing import TYPE_CHECKING, Any, AsyncIterator

from ..schemas import (
    Offer,
    OfferBody,
    OfferData,
    OfferSummary,
    Page,
    SuccessJob,
)

if TYPE_CHECKING:
    from ..ggsel import GGSel


class OffersAPI:
    """Offers: the sellable card on GGSel (`/api_sellers/v2/offers`)."""

    def __init__(self, client: GGSel) -> None:
        self._client = client

    def _require(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw.offers

    async def list(
        self,
        *,
        page: int | None = None,
        limit: int | None = None,
        search: str | None = None,
        category_id: int | None = None,
        status: str | None = None,
        sort: str | None = None,
        delivery: str | None = None,
        updated_at_from: str | None = None,
        locale: str | None = None,
    ) -> Page[OfferSummary]:
        payload = await self._require().list(
            params={
                "page": page,
                "limit": limit,
                "search": search,
                "category_id": category_id,
                "status": status,
                "sort": sort,
                "delivery": delivery,
                "updated_at_from": updated_at_from,
            },
            locale=locale,
        )
        return Page[OfferSummary].model_validate(payload)

    async def iter(
        self,
        *,
        limit: int = 100,
        **filters: Any,
    ) -> AsyncIterator[OfferSummary]:
        page = 1
        while True:
            chunk = await self.list(page=page, limit=limit, **filters)
            for row in chunk.data:
                yield row
            if not chunk.has_next_page:
                return
            page += 1

    async def get(self, offer_id: int, *, locale: str | None = None) -> Offer | None:
        payload = await self._require().get(offer_id, locale=locale)
        return OfferData.model_validate(payload).data

    async def create(
        self, body: OfferBody | dict[str, Any], *, locale: str | None = None
    ) -> Offer | None:
        data = body.payload() if isinstance(body, OfferBody) else dict(body)
        payload = await self._require().create(data, locale=locale)
        return OfferData.model_validate(payload).data

    async def update(
        self, offer_id: int, body: OfferBody | dict[str, Any], *, locale: str | None = None
    ) -> Offer | None:
        data = body.payload() if isinstance(body, OfferBody) else dict(body)
        payload = await self._require().update(offer_id, data, locale=locale)
        return OfferData.model_validate(payload).data

    async def activate(self, offer_ids: list[int], *, locale: str | None = None) -> SuccessJob:
        payload = await self._require().batch("activate", offer_ids, locale=locale)
        return SuccessJob.model_validate(payload)

    async def pause(self, offer_ids: list[int], *, locale: str | None = None) -> SuccessJob:
        payload = await self._require().batch("pause", offer_ids, locale=locale)
        return SuccessJob.model_validate(payload)

    async def delete(self, offer_ids: list[int], *, locale: str | None = None) -> SuccessJob:
        payload = await self._require().batch("delete", offer_ids, locale=locale)
        return SuccessJob.model_validate(payload)
