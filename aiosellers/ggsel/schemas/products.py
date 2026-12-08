from __future__ import annotations

from .basic import ApiModel
from .enums import ProductStatuses


class Product(ApiModel):
    """Stock row of an offer or of a variant (splitted products)."""

    id: int | None = None
    value: str | None = None
    status: ProductStatuses | None = None
    created_at: str | None = None


class ProductBody(ApiModel):
    value: str

    def payload(self) -> dict[str, str]:
        return {"value": self.value}
