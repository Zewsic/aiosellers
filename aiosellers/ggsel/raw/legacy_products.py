from __future__ import annotations

from typing import Any

from .base import RawBase


class RawLegacyProducts(RawBase):
    """V1 products: shop list, product info, seller goods, bulk prices, search."""

    async def list(self, *, params: dict[str, Any], locale: str | None = None) -> dict:
        return await self._v1("GET", "/api_sellers/api/products/list", params=params, locale=locale)

    async def info(self, product_id: int, *, locale: str | None = None) -> dict:
        return await self._v1(
            "GET", f"/api_sellers/api/products/{int(product_id)}/data", locale=locale
        )

    async def seller_goods(self, body: dict[str, Any], *, locale: str | None = None) -> dict:
        return await self._v1(
            "POST", "/api_sellers/api/seller-goods", json_body=body, locale=locale
        )

    async def update_prices(self, rows: list[dict[str, Any]], *, locale: str | None = None) -> dict:
        return await self._v1(
            "POST", "/api_sellers/api/product/edit/prices", json_body=rows, locale=locale
        )

    async def task_status(self, task_id: str, *, locale: str | None = None) -> dict:
        return await self._v1(
            "GET",
            "/api_sellers/api/product/edit/UpdateProductsTaskStatus",
            params={"taskId": task_id},
            locale=locale,
        )

    async def search(self, *, params: dict[str, Any], locale: str | None = None) -> Any:
        return await self._v1(
            "POST", "/api_sellers/xml/shop_search.asp", params=params, locale=locale
        )
