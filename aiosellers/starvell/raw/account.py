from __future__ import annotations

from typing import Any

from .base import RawBase


class RawAccount(RawBase):
    async def me(self) -> dict:
        return await self._seller("GET", "/v1/me")

    async def profile(self) -> dict:
        return await self._website("GET", "/api/profiles/me")

    async def balance(self) -> dict:
        return await self._seller("GET", "/v1/balance")

    async def exchange_rate_usdt_rub(self) -> dict:
        return await self._seller("GET", "/v1/exchange-rates/usdt-rub-payout")

    async def exchange_rate_usdt_ltc(self) -> dict:
        return await self._seller("GET", "/v1/exchange-rates/usdt-ltc-payout")


class RawCatalog(RawBase):
    async def catalog(self) -> dict:
        return await self._website("POST", "/api/games/catalog", json_body={})

    async def offers_get(self, public_id: str) -> Any:
        return await self._website("GET", f"/api/offers/{_quote(public_id)}")


def _quote(value: str) -> str:
    from urllib.parse import quote

    return quote(str(value), safe="")
