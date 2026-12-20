from __future__ import annotations

from typing import Any
from urllib.parse import quote

from .base import RawBase


class RawOrders(RawBase):
    async def list(self, body: dict) -> dict:
        return await self._seller("POST", "/v1/orders/list", json_body=body, bucket="orders.list")

    async def get(self, order_id: str) -> dict:
        return await self._seller("GET", f"/v1/orders/{quote(str(order_id), safe='')}")

    async def mark_seller_completed(self, order_id: str) -> Any:
        return await self._seller(
            "POST",
            "/v1/orders/mark-seller-completed",
            json_body={"orderId": order_id},
            bucket="orders.mark",
        )

    async def refund(self, order_id: str) -> Any:
        return await self._seller(
            "POST",
            "/v1/orders/refund",
            json_body={"orderId": order_id},
            bucket="orders.refund",
        )
