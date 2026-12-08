from __future__ import annotations

from typing import TYPE_CHECKING, AsyncIterator

from ..schemas import Page, Product, SuccessJob

if TYPE_CHECKING:
    from ..ggsel import GGSel


class ProductsAPI:
    """Stock rows of an offer and of a variant."""

    def __init__(self, client: GGSel) -> None:
        self._client = client

    def _require(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw.products

    async def list(
        self,
        offer_id: int,
        *,
        page: int | None = None,
        limit: int | None = None,
        status: str = "in_stock",
        sort_column: str | None = None,
        sort_direction: str | None = None,
        locale: str | None = None,
    ) -> Page[Product]:
        payload = await self._require().list(
            offer_id,
            params={
                "page": page,
                "limit": limit,
                "status": status,
                "sort_column": sort_column,
                "sort_direction": sort_direction,
            },
            locale=locale,
        )
        return Page[Product].model_validate(payload)

    async def iter(
        self, offer_id: int, *, limit: int = 100, status: str = "in_stock"
    ) -> AsyncIterator[Product]:
        page = 1
        while True:
            chunk = await self.list(offer_id, page=page, limit=limit, status=status)
            for row in chunk.data:
                yield row
            if not chunk.has_next_page:
                return
            page += 1

    async def create(self, offer_id: int, products: list[str]) -> dict:
        return await self._require().create(offer_id, products)

    async def archive(
        self,
        offer_id: int,
        *,
        product_ids: list[int] | None = None,
        delete_all: bool = False,
    ) -> SuccessJob:
        payload = await self._require().archive(
            offer_id, product_ids=product_ids, delete_all=delete_all
        )
        return SuccessJob.model_validate(payload)

    async def list_splitted(
        self,
        offer_id: int,
        variant_id: int,
        *,
        page: int | None = None,
        limit: int | None = None,
        status: str = "in_stock",
        sort_column: str | None = None,
        sort_direction: str | None = None,
        locale: str | None = None,
    ) -> Page[Product]:
        payload = await self._require().list_splitted(
            offer_id,
            variant_id,
            params={
                "page": page,
                "limit": limit,
                "status": status,
                "sort_column": sort_column,
                "sort_direction": sort_direction,
            },
            locale=locale,
        )
        return Page[Product].model_validate(payload)

    async def create_splitted(self, offer_id: int, variant_id: int, products: list[str]) -> dict:
        return await self._require().create_splitted(offer_id, variant_id, products)

    async def archive_splitted(
        self,
        offer_id: int,
        variant_id: int,
        *,
        product_ids: list[int] | None = None,
        delete_all: bool = False,
    ) -> SuccessJob:
        payload = await self._require().archive_splitted(
            offer_id, variant_id, product_ids=product_ids, delete_all=delete_all
        )
        return SuccessJob.model_validate(payload)
