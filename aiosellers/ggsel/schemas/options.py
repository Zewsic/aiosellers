from __future__ import annotations

from typing import Any

from pydantic import Field

from .basic import ApiModel
from .enums import (
    OptionStatuses,
    OptionTypes,
    VariantDiscountTypes,
    VariantImpactTypes,
    VisibilityStatuses,
)


class Variant(ApiModel):
    id: int | None = None
    title_ru: str | None = None
    title_en: str | None = None
    price: float | None = None
    discount_type: VariantDiscountTypes | None = None
    impact_type: VariantImpactTypes | None = None
    is_default: bool = False
    status: OptionStatuses | None = None
    position: int = 0
    in_stock_products_count: int = 0
    sold_products_count: int = 0


class VariantSummary(ApiModel):
    """Variant row of `list` and batch answers: no stock counters."""

    id: int | None = None
    title_ru: str | None = None
    title_en: str | None = None
    price: float | None = None
    discount_type: VariantDiscountTypes | None = None
    impact_type: VariantImpactTypes | None = None
    is_default: bool | None = None
    status: VisibilityStatuses | None = None
    position: int = 0


class Option(ApiModel):
    """`GET /offers/{offer_id}/options/{id}`."""

    id: int | None = None
    type: OptionTypes | None = None
    status: OptionStatuses | None = None
    title_ru: str | None = None
    title_en: str | None = None
    comment_ru: str | None = None
    comment_en: str | None = None
    is_required: bool = False
    is_price_modifier_hidden: bool = False
    position: int = 0
    has_splitted_products: bool = False
    variants: list[Variant] = Field(default_factory=list)


class OptionSummary(ApiModel):
    """Option row of `list` and batch answers."""

    id: int | None = None
    status: VisibilityStatuses | None = None
    type: OptionTypes | None = None
    title_ru: str | None = None
    title_en: str | None = None
    comment_ru: str | None = None
    comment_en: str | None = None
    is_required: bool = False
    is_price_modifier_hidden: bool = False
    has_splitted_products: bool | None = None
    position: int = 0
    variants: list[VariantSummary] = Field(default_factory=list)


class OptionData(ApiModel):
    data: Option | None = None


class OptionBody(ApiModel):
    """One element of the create-many body; `id` updates instead of creating."""

    id: int | None = None
    type: OptionTypes | None = None
    status: OptionStatuses | None = None
    has_splitted_products: bool | None = None
    title_ru: str | None = None
    title_en: str | None = None
    comment_ru: str | None = None
    comment_en: str | None = None
    is_required: bool = False
    is_price_modifier_hidden: bool = False
    position: int = 0

    def payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)


class VariantBody(ApiModel):
    """One element of the upsert-variants body."""

    id: int | None = None
    title_ru: str | None = None
    title_en: str | None = None
    price: float | None = None
    discount_type: VariantDiscountTypes | None = None
    impact_type: VariantImpactTypes | None = None
    is_default: bool = False
    status: OptionStatuses | None = None
    position: int = 0

    def payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)


class OptionVisibility(ApiModel):
    id: int
    status: VisibilityStatuses


class VariantVisibility(ApiModel):
    id: int
    status: VisibilityStatuses
