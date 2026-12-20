from __future__ import annotations

from typing import TYPE_CHECKING

from ..schemas import OrderDetail, OrderPage, OrderSummary
from ._common import compact, validate_response

if TYPE_CHECKING:
    from ..starvell import Starvell


class OrdersAPI:
    """Seller API sales."""

    def __init__(self, client: Starvell) -> None:
        self._client = client

    def _raw(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw

    async def _page(
        self,
        *,
        limit: int = 150,
        offset: int = 0,
        status: str | None = None,
        short_id: str | None = None,
        username: str | None = None,
        game_id: int | None = None,
        category_id: int | None = None,
        is_seller_completed: bool | None = None,
    ) -> OrderPage:
        body = compact(
            limit=limit,
            offset=offset,
            status=status,
            shortId=short_id,
            username=username,
            gameId=game_id,
            categoryId=category_id,
            isSellerCompleted=is_seller_completed,
        )
        payload = await self._raw().orders.list(body)
        return validate_response(OrderPage, payload, "orders.list")

    async def list(
        self,
        *,
        limit: int = 150,
        offset: int = 0,
        status: str | None = None,
        short_id: str | None = None,
        username: str | None = None,
        game_id: int | None = None,
        category_id: int | None = None,
        is_seller_completed: bool | None = None,
    ) -> list[OrderSummary]:
        page = await self._page(
            limit=limit,
            offset=offset,
            status=status,
            short_id=short_id,
            username=username,
            game_id=game_id,
            category_id=category_id,
            is_seller_completed=is_seller_completed,
        )
        return page.data

    async def iter(self, *, limit: int = 150, **filters):
        offset = 0
        while True:
            page = await self._page(limit=limit, offset=offset, **filters)
            for order in page.data:
                yield order
            if not page.has_more or not page.data:
                return
            offset += len(page.data)
            if offset > 10000:
                return

    async def get(self, order_id: str) -> OrderDetail:
        payload = await self._raw().orders.get(order_id)
        return validate_response(OrderDetail, payload, "orders.get")

    async def mark_seller_completed(self, order_id: str) -> None:
        await self._raw().orders.mark_seller_completed(order_id)

    async def refund(self, order_id: str) -> None:
        await self._raw().orders.refund(order_id)
