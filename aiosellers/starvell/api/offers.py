from __future__ import annotations

import math
import time
from typing import TYPE_CHECKING, Any

from ..core.exceptions import RateLimitedError, RequestFailedError
from ..core.files import normalize_images, normalize_media
from ..schemas import OfferCreateResult, WebsiteOffer
from ._common import body_dict, compact, with_offer_id

if TYPE_CHECKING:
    from ..starvell import Starvell

BUMP_COOLDOWN_SECONDS = 4 * 60 * 60


class OffersAPI:
    """Website offer inventory plus Seller API offer mutations."""

    def __init__(self, client: Starvell) -> None:
        self._client = client

    def _raw(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw

    async def get(self, public_id: str) -> WebsiteOffer:
        payload = await self._raw().offers.get(public_id)
        return self._offer(payload)

    async def list_my(
        self,
        category_id: int | str,
        *,
        limit: int = 50,
        offset: int = 0,
        query: str | None = None,
    ) -> list[WebsiteOffer]:
        body = compact(
            categoryId=category_id,
            limit=limit,
            offset=offset,
            query=query,
        )
        payload = await self._raw().offers.list_my(body)
        return self._offer_rows(payload)

    async def iter_my(
        self,
        category_id: int | str,
        *,
        limit: int = 50,
        query: str | None = None,
    ):
        offset = 0
        while True:
            rows = await self.list_my(category_id, limit=limit, offset=offset, query=query)
            for offer in rows:
                yield offer
            if not rows or len(rows) < limit:
                return
            offset += len(rows)

    async def create(self, body: Any) -> str:
        payload = await self._raw().offers.create(body_dict(body))
        result = _extract_created(payload)
        if result is None:
            raise RequestFailedError("offer create response has no publicId", body=payload)
        return result

    async def update(self, public_id: str, body: Any) -> None:
        await self._raw().offers.update(with_offer_id(body, public_id))

    async def partial_update(self, public_id: str, body: Any) -> None:
        await self._raw().offers.partial_update(with_offer_id(body, public_id))

    async def delete(self, public_id: str) -> None:
        await self._raw().offers.delete(public_id)

    async def bump(self, game_id: int, category_ids: list[int]) -> None:
        allowed_at = self._client._bump_allowed_at.get(game_id)
        now = time.monotonic()
        if allowed_at is not None and now < allowed_at:
            retry_after = max(1, math.ceil(allowed_at - now))
            raise RateLimitedError(
                "offer bump cooldown",
                code="OFFERS_BUMP_COOLDOWN",
                retry_after=retry_after,
            )
        try:
            await self._raw().offers.bump(game_id, category_ids)
        except RateLimitedError as exc:
            if exc.code == "OFFERS_BUMP_COOLDOWN" and exc.retry_after:
                self._client._bump_allowed_at[game_id] = time.monotonic() + exc.retry_after
            raise
        self._client._bump_allowed_at[game_id] = time.monotonic() + BUMP_COOLDOWN_SECONDS

    async def upload_images(self, public_id: str, images: Any) -> None:
        uploads = normalize_images(images)
        for upload in uploads:
            await self._raw().offers.upload_image(public_id, upload)

    async def delete_images(self, public_id: str, image_ids: list[str | int]) -> None:
        if not image_ids:
            return
        await self._raw().offers.delete_images(public_id, image_ids)

    async def upload_post_payment_media(self, public_id: str, file: Any) -> None:
        upload = normalize_media(file)
        await self._raw().offers.upload_post_payment_media(public_id, upload)

    async def delete_post_payment_media(self, public_id: str) -> None:
        await self._raw().offers.delete_post_payment_media(public_id)

    def _offer(self, payload: Any) -> WebsiteOffer:
        if isinstance(payload, dict) and "publicId" not in payload:
            for key in ("offer", "data"):
                nested = payload.get(key)
                if isinstance(nested, dict):
                    payload = nested
                    break
        if not isinstance(payload, dict):
            raise RequestFailedError("unexpected offer response", body=payload)
        return WebsiteOffer.model_validate(payload)

    def _offer_rows(self, payload: Any) -> list[WebsiteOffer]:
        if isinstance(payload, list):
            rows = payload
        elif isinstance(payload, dict):
            rows = payload.get("offers") or payload.get("data")
        else:
            rows = None
        if not isinstance(rows, list):
            raise RequestFailedError("unexpected offers list response", body=payload)
        return [WebsiteOffer.model_validate(row) for row in rows if isinstance(row, dict)]


def _extract_created(payload: Any) -> str | None:
    if not isinstance(payload, dict):
        return None
    if payload.get("publicId") is not None:
        result = OfferCreateResult.model_validate(payload)
        return result.public_id
    for key in ("offer", "data"):
        nested = payload.get(key)
        if isinstance(nested, dict) and nested.get("publicId") is not None:
            return str(nested["publicId"])
    return None
