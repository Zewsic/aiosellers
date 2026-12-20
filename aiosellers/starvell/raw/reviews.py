from __future__ import annotations

from typing import Any
from urllib.parse import quote

from .base import RawBase


class RawReviews(RawBase):
    async def list(self, body: dict) -> dict:
        return await self._seller("POST", "/v1/reviews/list", json_body=body, bucket="reviews.list")

    async def by_order(self, order_id: str) -> dict:
        return await self._seller("GET", f"/v1/reviews/by-order/{quote(str(order_id), safe='')}")

    async def create_response(self, review_id: str, content: str) -> dict:
        return await self._seller(
            "POST",
            "/v1/review-responses/create",
            json_body={"reviewId": review_id, "content": content},
            bucket="reviews.response",
        )

    async def update_response(self, response_id: str, content: str) -> dict:
        return await self._seller(
            "POST",
            "/v1/review-responses/update",
            json_body={"reviewResponseId": response_id, "content": content},
            bucket="reviews.response",
        )

    async def delete_response(self, response_id: str) -> Any:
        return await self._seller(
            "POST",
            "/v1/review-responses/delete",
            json_body={"reviewResponseId": response_id},
            bucket="reviews.response",
        )
