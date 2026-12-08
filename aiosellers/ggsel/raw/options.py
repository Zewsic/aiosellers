from __future__ import annotations

from typing import Any

from .base import RawBase


class RawOptions(RawBase):
    """Options and variants of an offer."""

    def _base(self, offer_id: int) -> str:
        return f"/api_sellers/v2/offers/{int(offer_id)}/options"

    async def list(self, offer_id: int, *, locale: str | None = None) -> dict:
        return await self._v2("GET", self._base(offer_id), locale=locale)

    async def get(self, offer_id: int, option_id: int, *, locale: str | None = None) -> dict:
        return await self._v2("GET", f"{self._base(offer_id)}/{int(option_id)}", locale=locale)

    async def create_many(
        self, offer_id: int, options: list[dict[str, Any]], *, locale: str | None = None
    ) -> dict:
        return await self._v2(
            "POST", self._base(offer_id), json_body={"options": options}, locale=locale
        )

    async def archive(
        self,
        offer_id: int,
        *,
        option_ids: list[int] | None = None,
        delete_all: bool = False,
        locale: str | None = None,
    ) -> dict:
        return await self._v2(
            "DELETE",
            self._base(offer_id),
            json_body=_archive_body(option_ids, delete_all),
            locale=locale,
        )

    async def set_visibility(
        self, offer_id: int, options: list[dict[str, Any]], *, locale: str | None = None
    ) -> dict:
        return await self._v2(
            "PATCH",
            f"{self._base(offer_id)}/batch_visibility",
            json_body={"options": options},
            locale=locale,
        )

    async def upsert_variants(
        self,
        offer_id: int,
        option_id: int,
        variants: list[dict[str, Any]],
        *,
        locale: str | None = None,
    ) -> dict:
        return await self._v2(
            "POST",
            f"{self._base(offer_id)}/{int(option_id)}/variants",
            json_body={"variants": variants},
            locale=locale,
        )

    async def archive_variants(
        self,
        offer_id: int,
        option_id: int,
        *,
        variant_ids: list[int] | None = None,
        delete_all: bool = False,
        locale: str | None = None,
    ) -> dict:
        return await self._v2(
            "DELETE",
            f"{self._base(offer_id)}/{int(option_id)}/variants",
            json_body=_archive_body(variant_ids, delete_all, key="option_variant_ids"),
            locale=locale,
        )

    async def set_variant_visibility(
        self,
        offer_id: int,
        option_id: int,
        variants: list[dict[str, Any]],
        *,
        locale: str | None = None,
    ) -> dict:
        return await self._v2(
            "PATCH",
            f"{self._base(offer_id)}/{int(option_id)}/variants/batch_visibility",
            json_body={"variants": variants},
            locale=locale,
        )


def _archive_body(
    ids: list[int] | None, delete_all: bool, *, key: str = "option_ids"
) -> dict[str, Any]:
    body: dict[str, Any] = {"delete_all": "true" if delete_all else "false"}
    if ids is not None:
        body[key] = [int(item) for item in ids]
    return body
