from __future__ import annotations

from typing import Any

from .basic import ApiModel
from .enums import DeliveryTypes, NotificationTypes, OfferStatuses


class PrePaymentSettings(ApiModel):
    is_enabled: bool = False
    url: str | None = None
    allow_payment: bool = True


class NotificationSettings(ApiModel):
    type: NotificationTypes | None = None
    url: str | None = None
    email: str | None = None
    http_method: str | None = None
    is_disabled: bool = False
    is_default: bool = True


class OfferCategory(ApiModel):
    """Category embedded into an offer."""

    id: int | None = None
    title: str | None = None
    content_type: str | None = None
    fee: float | None = None
    payment_fee: float | None = None
    tree: str | None = None
    has_children: bool | None = None


class Offer(ApiModel):
    """`GET /offers/{id}` and every create/update answer."""

    id: int | None = None
    status: OfferStatuses | None = None
    is_autoselling: bool | None = None
    delivery: DeliveryTypes | None = None
    title_ru: str | None = None
    title_en: str | None = None
    description_ru: str | None = None
    description_en: str | None = None
    instructions_ru: str | None = None
    instructions_en: str | None = None
    cover_image_ru_url: str | None = None
    cover_image_en_url: str | None = None
    category: OfferCategory | None = None
    price: float | None = None
    currency: str | None = None
    quantity: int | None = None
    is_unlimited_quantity: bool = False
    min_quantity: int | None = None
    max_quantity: int | None = None
    sold_splitted_products_count: int | None = None
    sold_products_count: int | None = None
    in_stock_products_count: int = 0
    in_stock_splitted_products_count: int = 0
    has_splitted_products: bool | None = None
    updated_at: str | None = None
    created_at: str | None = None
    post_payment_url: str | None = None
    pre_payment_settings: PrePaymentSettings | None = None
    notification_settings: NotificationSettings | None = None


class OfferSummary(ApiModel):
    """One row of `GET /offers`."""

    id: int | None = None
    status: OfferStatuses | None = None
    title_ru: str | None = None
    title_en: str | None = None
    description_ru: str | None = None
    description_en: str | None = None
    price: float | None = None
    currency: str | None = None
    is_autoselling: bool | None = None
    category: OfferCategory | None = None
    min_quantity: int | None = None
    max_quantity: int | None = None
    quantity: int | None = None
    is_unlimited_quantity: bool | None = None
    instructions_ru: str | None = None
    instructions_en: str | None = None
    post_payment_url: str | None = None
    delivery: DeliveryTypes | None = None
    cover_image_ru_url: str | None = None
    cover_image_en_url: str | None = None
    has_options: bool | None = None
    has_products: bool | None = None
    has_splitted_products: bool | None = None
    created_at: str | None = None
    updated_at: str | None = None
    pre_payment_settings: PrePaymentSettings | None = None
    notification_settings: NotificationSettings | None = None


class OfferData(ApiModel):
    """`{"data": {...}}` wrapper of a single offer."""

    data: Offer | None = None


class OfferBody(ApiModel):
    """Body of create and patch. Only the fields set here are sent."""

    title_ru: str | None = None
    title_en: str | None = None
    description_ru: str | None = None
    description_en: str | None = None
    instructions_ru: str | None = None
    instructions_en: str | None = None
    cover_image_ru: str | None = None
    cover_image_en: str | None = None
    price: float | None = None
    currency: str | None = None
    is_autoselling: bool | None = None
    category_id: int | None = None
    min_quantity: int | None = None
    max_quantity: int | None = None
    quantity: int | None = None
    is_unlimited_quantity: bool | None = None
    post_payment_url: str | None = None
    delivery: DeliveryTypes | None = None
    pre_payment_settings: PrePaymentSettings | None = None
    notification_settings: NotificationSettings | None = None

    def payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)
