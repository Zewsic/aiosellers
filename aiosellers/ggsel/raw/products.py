from __future__ import annotations

from typing import Any

from .base import RawBase


class RawProducts(RawBase):
    """Stock of an offer and stock of a variant (`splitted_products`)."""

    async def list(
        self, offer_id: int, *, params: dict[str, Any], locale: str | None = None
    ) -> dict:
        return await self._v2(
            "GET", f"/api_sellers/v2/offers/{int(offer_id)}/products", params=params, locale=locale
        )

    async def create(
        self, offer_id: int, products: list[str], *, locale: str | None = None
    ) -> dict:
        return await self._v2(
            "POST",
            f"/api_sellers/v2/offers/{int(offer_id)}/products",
            json_body={"products": [{"value": value} for value in products]},
            locale=locale,
        )

    async def archive(
        self,
        offer_id: int,
        *,
        product_ids: list[int] | None = None,
        delete_all: bool = False,
        locale: str | None = None,
    ) -> dict:
        return await self._v2(
            "DELETE",
            f"/api_sellers/v2/offers/{int(offer_id)}/products",
            json_body=_archive_body(product_ids, delete_all),
            locale=locale,
        )

    async def list_splitted(
        self,
        offer_id: int,
        variant_id: int,
        *,
        params: dict[str, Any],
        locale: str | None = None,
    ) -> dict:
        return await self._v2(
            "GET",
            f"/api_sellers/v2/offers/{int(offer_id)}/variants/{int(variant_id)}/splitted_products",
            params=params,
            locale=locale,
        )

    async def create_splitted(
        self,
        offer_id: int,
        variant_id: int,
        products: list[str],
        *,
        locale: str | None = None,
    ) -> dict:
        return await self._v2(
            "POST",
            f"/api_sellers/v2/offers/{int(offer_id)}/variants/{int(variant_id)}/splitted_products",
            json_body={"products": [{"value": value} for value in products]},
            locale=locale,
        )

    async def archive_splitted(
        self,
        offer_id: int,
        variant_id: int,
        *,
        product_ids: list[int] | None = None,
        delete_all: bool = False,
        locale: str | None = None,
    ) -> dict:
        return await self._v2(
            "DELETE",
            f"/api_sellers/v2/offers/{int(offer_id)}/variants/{int(variant_id)}/splitted_products",
            json_body=_archive_body(product_ids, delete_all),
            locale=locale,
        )


def _archive_body(product_ids: list[int] | None, delete_all: bool) -> dict[str, Any]:
    body: dict[str, Any] = {"delete_all": "true" if delete_all else "false"}
    if product_ids is not None:
        body["product_ids"] = [int(item) for item in product_ids]
    return body
