from __future__ import annotations

from typing import Any

from pydantic import Field

from .basic import ApiModel
from .enums import BidSources


class SellerRef(ApiModel):
    id: int
    name: str


class AdvertisingBid(ApiModel):
    offer_id: int
    sum: float
    date: str
    is_own: bool
    seller: SellerRef | None = None


class BidItem(ApiModel):
    offer_id: int
    bid: float


class BidOffer(ApiModel):
    offer_id: int


class TemplateItemSkipped(ApiModel):
    offer_id: int
    code: str
    message: str


class AdvertisingTemplate(ApiModel):
    id: int
    name: str
    status: str
    items_count: int


class AdvertisingTemplateDetail(AdvertisingTemplate):
    items: list[BidItem] = Field(default_factory=list)


class TemplateItems(ApiModel):
    offer_id: int
    offer_title: str
    offer_status: str
    bid: str
    kind: str


class AddedOffers(ApiModel):
    added_offer_ids: list[int] = Field(default_factory=list)
    skipped: list[TemplateItemSkipped] = Field(default_factory=list)


class RemovedOffers(ApiModel):
    removed_offer_ids: list[int] = Field(default_factory=list)


class UpdatedBids(ApiModel):
    updated_offer_ids: list[int] = Field(default_factory=list)
    errors_by_offer: list[dict[str, Any]] = Field(default_factory=list)


class BidCalculationSource(ApiModel):
    type: BidSources
    items: list[BidOffer] | None = None
    template_summpay_id: int | None = None


class BidCalculationPeriod(ApiModel):
    date_from: str
    date_to: str


class BidCalculationRequest(ApiModel):
    source: BidCalculationSource
    period: BidCalculationPeriod
    daily_total: float

    def payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)


class BidCost(ApiModel):
    currency: str
    daily_total: str
    period_total: str
    days: int


class BidCreateRequest(ApiModel):
    offer_ids: list[int] | None = None
    sum: float | None = None
    template_id: int | None = None
    period: BidCalculationPeriod

    def payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)


class TemplateCreateRequest(ApiModel):
    name: str
    items: list[BidItem]

    def payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)
