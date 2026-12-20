from __future__ import annotations

from typing import TYPE_CHECKING

from ..core.exceptions import NotFoundError
from ..schemas import Review, ReviewDetail, ReviewPage, ReviewResponse
from ._common import compact, validate_response

if TYPE_CHECKING:
    from ..starvell import Starvell


class ReviewResponsesAPI:
    """Seller replies to reviews."""

    def __init__(self, reviews: ReviewsAPI) -> None:
        self._reviews = reviews
        self._client = reviews._client

    def _raw(self):
        return self._reviews._raw()

    async def create(self, review_id: str, content: str) -> ReviewResponse:
        payload = await self._raw().reviews.create_response(review_id, content)
        return validate_response(ReviewResponse, payload, "reviews.responses.create")

    async def update(self, response_id: str, content: str) -> ReviewResponse:
        payload = await self._raw().reviews.update_response(response_id, content)
        return validate_response(ReviewResponse, payload, "reviews.responses.update")

    async def delete(self, response_id: str) -> None:
        await self._raw().reviews.delete_response(response_id)


class ReviewsAPI:
    """Seller API reviews."""

    def __init__(self, client: Starvell) -> None:
        self._client = client
        self.responses = ReviewResponsesAPI(self)

    def _raw(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw

    async def _page(
        self,
        *,
        limit: int = 30,
        offset: int = 0,
        rating: int | None = None,
        rating_from: int | None = None,
        rating_to: int | None = None,
        category_id: int | None = None,
    ) -> ReviewPage:
        body = compact(
            limit=limit,
            offset=offset,
            rating=rating,
            ratingFrom=rating_from,
            ratingTo=rating_to,
            categoryId=category_id,
        )
        payload = await self._raw().reviews.list(body)
        return validate_response(ReviewPage, payload, "reviews.list")

    async def list(
        self,
        *,
        limit: int = 30,
        offset: int = 0,
        rating: int | None = None,
        rating_from: int | None = None,
        rating_to: int | None = None,
        category_id: int | None = None,
    ) -> list[Review]:
        page = await self._page(
            limit=limit,
            offset=offset,
            rating=rating,
            rating_from=rating_from,
            rating_to=rating_to,
            category_id=category_id,
        )
        return page.data

    async def iter(self, *, limit: int = 30, **filters):
        offset = 0
        while True:
            page = await self._page(limit=limit, offset=offset, **filters)
            for review in page.data:
                yield review
            if not page.has_more or not page.data:
                return
            offset += len(page.data)
            if offset > 600:
                return

    async def by_order(self, order_id: str) -> ReviewDetail | None:
        """Review for an order, or None when the buyer has not reviewed it."""
        try:
            payload = await self._raw().reviews.by_order(order_id)
        except NotFoundError as exc:
            if exc.code == "REVIEW_NOT_FOUND":
                return None
            raise
        if payload is None:
            return None
        return validate_response(ReviewDetail, payload, "reviews.by_order")
