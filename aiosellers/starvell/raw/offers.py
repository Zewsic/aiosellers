from __future__ import annotations

from typing import Any
from urllib.parse import quote

from ..core.files import UploadFile
from .base import RawBase


def _q(value: str) -> str:
    return quote(str(value), safe="")


class RawOffers(RawBase):
    async def get(self, public_id: str) -> Any:
        return await self._website("GET", f"/api/offers/{_q(public_id)}")

    async def list_my(self, body: dict) -> Any:
        return await self._website("POST", "/api/offers/list-my", json_body=body)

    async def create(self, body: dict) -> dict:
        return await self._website("POST", "/api/offers/create", json_body=body)

    async def update(self, body: dict) -> Any:
        return await self._seller(
            "POST", "/v1/offers/update", json_body=body, bucket="offers.update"
        )

    async def partial_update(self, body: dict) -> Any:
        return await self._seller(
            "POST", "/v1/offers/partial-update", json_body=body, bucket="offers.partial"
        )

    async def delete(self, public_id: str) -> Any:
        return await self._website("POST", f"/api/offers/{_q(public_id)}/delete")

    async def bump(self, game_id: int, category_ids: list[int]) -> Any:
        return await self._seller(
            "POST",
            "/v1/offers/bump",
            json_body={"gameId": game_id, "categoryIds": category_ids},
            bucket="offers.bump",
        )

    async def upload_image(self, public_id: str, upload: UploadFile) -> Any:
        # tls_requests only accepts a mapping for multipart files, so repeated
        # "images" fields are uploaded one request at a time.
        return await self._website(
            "POST",
            f"/api/offers/{_q(public_id)}/images/upload",
            files={"images": upload.field()},
        )

    async def delete_images(self, public_id: str, image_ids: list[str | int]) -> Any:
        return await self._website(
            "POST",
            f"/api/offers/{_q(public_id)}/images/delete",
            json_body={"imagesToDelete": image_ids},
        )

    async def upload_post_payment_media(self, public_id: str, upload: UploadFile) -> Any:
        return await self._website(
            "POST",
            f"/api/offers/{_q(public_id)}/post-payment-media/upload",
            files={"file": upload.field()},
        )

    async def delete_post_payment_media(self, public_id: str) -> Any:
        return await self._website("POST", f"/api/offers/{_q(public_id)}/post-payment-media/delete")
