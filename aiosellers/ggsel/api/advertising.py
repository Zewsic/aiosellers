from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..schemas import (
    AddedOffers,
    AdvertisingBid,
    AdvertisingTemplate,
    AdvertisingTemplateDetail,
    BidCalculationPeriod,
    BidCalculationRequest,
    BidCalculationSource,
    BidCost,
    BidCreateRequest,
    BidItem,
    BidOffer,
    Page,
    RemovedOffers,
    TemplateCreateRequest,
    TemplateItems,
    UpdatedBids,
)

if TYPE_CHECKING:
    from ..ggsel import GGSel


class AdvertisingAPI:
    """Paid placement: bids and bid templates."""

    def __init__(self, client: GGSel) -> None:
        self._client = client

    def _require(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw.advertising

    async def calculate_costs(
        self,
        *,
        source: BidCalculationSource | dict[str, Any],
        date_from: str,
        date_to: str,
        daily_total: float,
        locale: str | None = None,
    ) -> BidCost:
        request = BidCalculationRequest(
            source=source
            if isinstance(source, BidCalculationSource)
            else BidCalculationSource.model_validate(source),
            period=BidCalculationPeriod(date_from=date_from, date_to=date_to),
            daily_total=daily_total,
        )
        payload = await self._require().calculate_costs(request.payload(), locale=locale)
        data = payload.get("data") if isinstance(payload, dict) else None
        return BidCost.model_validate(data or {})

    async def bids(
        self,
        *,
        date: str | None = None,
        category_id: int | None = None,
        page: int | None = None,
        limit: int | None = None,
        locale: str | None = None,
    ) -> Page[AdvertisingBid]:
        payload = await self._require().bids(
            params={"date": date, "category_id": category_id, "page": page, "limit": limit},
            locale=locale,
        )
        return Page[AdvertisingBid].model_validate(payload)

    async def create_bids(
        self,
        *,
        period: BidCalculationPeriod,
        offer_ids: list[int] | None = None,
        sum: float | None = None,
        template_id: int | None = None,
        locale: str | None = None,
    ) -> bool:
        request = BidCreateRequest(
            offer_ids=offer_ids, sum=sum, template_id=template_id, period=period
        )
        payload = await self._require().create_bids(request.payload(), locale=locale)
        return bool(payload.get("success"))

    async def templates(
        self,
        *,
        page: int | None = None,
        limit: int | None = None,
        locale: str | None = None,
    ) -> Page[AdvertisingTemplate]:
        payload = await self._require().templates(
            params={"page": page, "limit": limit}, locale=locale
        )
        return Page[AdvertisingTemplate].model_validate(payload)

    async def template(
        self, template_id: int, *, locale: str | None = None
    ) -> AdvertisingTemplateDetail | None:
        payload = await self._require().template(template_id, locale=locale)
        data = payload.get("data") if isinstance(payload, dict) else None
        return None if data is None else AdvertisingTemplateDetail.model_validate(data)

    async def create_template(
        self, *, name: str, items: list[BidItem], locale: str | None = None
    ) -> AdvertisingTemplate | None:
        request = TemplateCreateRequest(name=name, items=items)
        payload = await self._require().create_template(request.payload(), locale=locale)
        data = payload.get("data") if isinstance(payload, dict) else None
        return None if data is None else AdvertisingTemplate.model_validate(data)

    async def rename_template(
        self, template_id: int, name: str, *, locale: str | None = None
    ) -> AdvertisingTemplate | None:
        payload = await self._require().rename_template(template_id, name, locale=locale)
        data = payload.get("data") if isinstance(payload, dict) else None
        return None if data is None else AdvertisingTemplate.model_validate(data)

    async def delete_templates(self, ids: list[int], *, locale: str | None = None) -> bool:
        payload = await self._require().delete_templates(ids, locale=locale)
        return bool(payload.get("success"))

    async def template_items(
        self,
        template_id: int,
        *,
        page: int | None = None,
        limit: int | None = None,
        kind: str | None = None,
        locale: str | None = None,
    ) -> Page[TemplateItems]:
        payload = await self._require().template_items(
            template_id, params={"page": page, "limit": limit, "kind": kind}, locale=locale
        )
        return Page[TemplateItems].model_validate(payload)

    async def add_template_offers(
        self, template_id: int, offer_ids: list[int], *, locale: str | None = None
    ) -> AddedOffers:
        payload = await self._require().add_template_offers(template_id, offer_ids, locale=locale)
        data = payload.get("data") if isinstance(payload, dict) else None
        return AddedOffers.model_validate(data or {})

    async def update_template_bids(
        self, template_id: int, items: list[BidItem], *, locale: str | None = None
    ) -> UpdatedBids:
        body = [item.model_dump(mode="json") for item in items]
        payload = await self._require().update_template_bids(template_id, body, locale=locale)
        data = payload.get("data") if isinstance(payload, dict) else None
        return UpdatedBids.model_validate(data or {})

    async def remove_template_offers(
        self, template_id: int, offer_ids: list[int], *, locale: str | None = None
    ) -> RemovedOffers:
        payload = await self._require().remove_template_offers(
            template_id, offer_ids, locale=locale
        )
        data = payload.get("data") if isinstance(payload, dict) else None
        return RemovedOffers.model_validate(data or {})

    @staticmethod
    def product_source(offer_ids: list[int]) -> BidCalculationSource:
        return BidCalculationSource(
            type="products", items=[BidOffer(offer_id=item) for item in offer_ids]
        )

    @staticmethod
    def template_source(template_id: int) -> BidCalculationSource:
        return BidCalculationSource(type="template_summpay", template_summpay_id=template_id)
