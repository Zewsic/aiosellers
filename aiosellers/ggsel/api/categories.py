from __future__ import annotations

from typing import TYPE_CHECKING

from ..schemas import Category, LegacyCategory, Page

if TYPE_CHECKING:
    from ..ggsel import GGSel


class CategoriesAPI:
    """V2 categories plus the V1 tree."""

    def __init__(self, client: GGSel) -> None:
        self._client = client

    def _require(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw.categories

    async def list(
        self,
        *,
        parent_id: int | None = None,
        page: int | None = None,
        limit: int | None = None,
        locale: str | None = None,
    ) -> Page[Category]:
        payload = await self._require().list(
            params={"parent_id": parent_id, "page": page, "limit": limit}, locale=locale
        )
        return Page[Category].model_validate(payload)

    async def search(
        self,
        q: str,
        *,
        page: int | None = None,
        limit: int | None = None,
        locale: str | None = None,
    ) -> Page[Category]:
        payload = await self._require().search(
            params={"q": q, "page": page, "limit": limit}, locale=locale
        )
        return Page[Category].model_validate(payload)

    async def legacy(
        self,
        *,
        page: int = 1,
        count: int = 10,
        category_id: str | None = None,
        locale: str | None = None,
    ) -> list[LegacyCategory]:
        """V1 category tree; `count` and `page` are required by that endpoint."""
        payload = await self._require().legacy(
            params={"page": page, "count": count, "category_id": category_id}, locale=locale
        )
        return [LegacyCategory.model_validate(item) for item in payload.get("category") or []]
