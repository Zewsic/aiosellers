from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..schemas import (
    Option,
    OptionBody,
    OptionData,
    OptionSummary,
    OptionVisibility,
    Page,
    SuccessJob,
    VariantBody,
    VariantSummary,
    VariantVisibility,
)

if TYPE_CHECKING:
    from ..ggsel import GGSel


class OptionsAPI:
    """Options and variants of an offer."""

    def __init__(self, client: GGSel) -> None:
        self._client = client

    def _require(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw.options

    async def list(self, offer_id: int, *, locale: str | None = None) -> Page[OptionSummary]:
        payload = await self._require().list(offer_id, locale=locale)
        return Page[OptionSummary].model_validate(payload)

    async def get(
        self, offer_id: int, option_id: int, *, locale: str | None = None
    ) -> Option | None:
        payload = await self._require().get(offer_id, option_id, locale=locale)
        return OptionData.model_validate(payload).data

    async def create_many(
        self,
        offer_id: int,
        options: list[OptionBody | dict[str, Any]],
        *,
        locale: str | None = None,
    ) -> list[OptionSummary]:
        body = [item.payload() if isinstance(item, OptionBody) else dict(item) for item in options]
        payload = await self._require().create_many(offer_id, body, locale=locale)
        return Page[OptionSummary].model_validate(payload).data

    async def archive(
        self,
        offer_id: int,
        *,
        option_ids: list[int] | None = None,
        delete_all: bool = False,
        locale: str | None = None,
    ) -> SuccessJob:
        payload = await self._require().archive(
            offer_id, option_ids=option_ids, delete_all=delete_all, locale=locale
        )
        return SuccessJob.model_validate(payload)

    async def set_visibility(
        self, offer_id: int, options: list[OptionVisibility], *, locale: str | None = None
    ) -> list[OptionSummary]:
        body = [item.model_dump(mode="json") for item in options]
        payload = await self._require().set_visibility(offer_id, body, locale=locale)
        return Page[OptionSummary].model_validate(payload).data

    async def upsert_variants(
        self,
        offer_id: int,
        option_id: int,
        variants: list[VariantBody | dict[str, Any]],
        *,
        locale: str | None = None,
    ) -> list[VariantSummary]:
        body = [
            item.payload() if isinstance(item, VariantBody) else dict(item) for item in variants
        ]
        payload = await self._require().upsert_variants(offer_id, option_id, body, locale=locale)
        return Page[VariantSummary].model_validate(payload).data

    async def archive_variants(
        self,
        offer_id: int,
        option_id: int,
        *,
        variant_ids: list[int] | None = None,
        delete_all: bool = False,
        locale: str | None = None,
    ) -> SuccessJob:
        payload = await self._require().archive_variants(
            offer_id, option_id, variant_ids=variant_ids, delete_all=delete_all, locale=locale
        )
        return SuccessJob.model_validate(payload)

    async def set_variant_visibility(
        self,
        offer_id: int,
        option_id: int,
        variants: list[VariantVisibility],
        *,
        locale: str | None = None,
    ) -> list[VariantSummary]:
        body = [item.model_dump(mode="json") for item in variants]
        payload = await self._require().set_variant_visibility(
            offer_id, option_id, body, locale=locale
        )
        return Page[VariantSummary].model_validate(payload).data
