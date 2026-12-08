from __future__ import annotations

from .basic import ApiModel


class Category(ApiModel):
    id: int | None = None
    title: str | None = None
    content_type: str | None = None
    fee: float | None = None
    payment_fee: float | None = None
    tree: str | None = None
    has_children: bool | None = None


class LegacyCategory(ApiModel):
    """V1 category row from `GET /api/categories`."""

    id: int | None = None
    name: str | None = None
    sub: list[LegacyCategory] | None = None
    cnt: int | None = None
