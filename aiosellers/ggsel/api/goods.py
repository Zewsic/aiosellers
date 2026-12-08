from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..schemas import (
    LegacyGoods,
    LegacyGoodsPage,
    LegacyProduct,
    LegacySellerGoods,
    LegacyTask,
    PriceEdit,
    SearchResult,
)

if TYPE_CHECKING:
    from ..ggsel import GGSel


class GoodsAPI:
    """V1 products: shop list, product card, seller goods, bulk prices, search."""

    def __init__(self, client: GGSel) -> None:
        self._client = client

    def _require(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw.goods

    async def list(
        self,
        *,
        ids: str | None = None,
        page: int = 1,
        count: int = 10,
        locale: str | None = None,
    ) -> LegacyGoodsPage:
        payload = await self._require().list(
            params={"ids": ids, "page": page, "count": count}, locale=locale
        )
        return LegacyGoodsPage.model_validate(payload)

    async def info(self, product_id: int, *, locale: str | None = None) -> LegacyProduct | None:
        payload = await self._require().info(product_id, locale=locale)
        product = payload.get("product") if isinstance(payload, dict) else None
        return None if product is None else LegacyProduct.model_validate(product)

    async def seller_goods(
        self,
        *,
        seller_id: int | None = None,
        order_col: str | None = None,
        order_dir: str | None = None,
        rows: int = 100,
        page: int = 1,
        currency: str | None = None,
        lang: str | None = None,
        show_hidden: bool = False,
        owner_id: int | None = None,
        locale: str | None = None,
    ) -> LegacySellerGoods:
        body: dict[str, Any] = {
            "rows": rows,
            "page": page,
            "show_hidden": int(bool(show_hidden)),
        }
        if seller_id is not None:
            body["id_seller"] = int(seller_id)
        if order_col:
            body["order_col"] = order_col
        if order_dir:
            body["order_dir"] = order_dir
        if currency:
            body["currency"] = currency
        if owner_id is not None:
            body["owner_id"] = int(owner_id)
        body["lang"] = lang or self._client.transport.config.lang
        payload = await self._require().seller_goods(body, locale=locale)
        return LegacySellerGoods.model_validate(payload)

    async def iter_seller_goods(self, *, rows: int = 100, **filters):
        page = 1
        while True:
            chunk = await self.seller_goods(page=page, rows=rows, **filters)
            for row in chunk.rows:
                yield row
            pages = chunk.pages or page
            if page >= pages:
                return
            page += 1

    async def update_prices(
        self, rows: list[PriceEdit | dict[str, Any]], *, locale: str | None = None
    ) -> str | None:
        """Bulk price update; returns the async task id."""
        body = [item.payload() if isinstance(item, PriceEdit) else dict(item) for item in rows]
        payload = await self._require().update_prices(body, locale=locale)
        task_id = payload.get("taskId") if isinstance(payload, dict) else None
        return None if task_id is None else str(task_id)

    async def task_status(self, task_id: str, *, locale: str | None = None) -> LegacyTask:
        payload = await self._require().task_status(task_id, locale=locale)
        return LegacyTask.from_payload(payload or {})

    async def search(
        self, *, query: dict[str, Any] | None = None, locale: str | None = None
    ) -> SearchResult:
        """Shop search; the endpoint takes its filters as query parameters."""
        payload = await self._require().search(params=query or {}, locale=locale)
        return SearchResult.model_validate(payload or {})


__all__ = ["GoodsAPI", "LegacyGoods"]
