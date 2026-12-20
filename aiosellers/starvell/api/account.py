from __future__ import annotations

from typing import TYPE_CHECKING

from ..schemas import AccountMe, Balance, ExchangeRate, Profile
from ._common import validate_response

if TYPE_CHECKING:
    from ..starvell import Starvell


class AccountAPI:
    """Seller account, website profile and balances."""

    def __init__(self, client: Starvell) -> None:
        self._client = client

    def _raw(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw

    async def me(self) -> AccountMe:
        """Seller API ``GET /v1/me``."""
        payload = await self._raw().account.me()
        result = validate_response(AccountMe, payload, "account.me")
        self._client._me_public_id = result.public_id
        return result

    async def profile(self) -> Profile:
        """Website ``GET /api/profiles/me`` with user and website balance."""
        payload = await self._raw().account.profile()
        result = validate_response(Profile, payload, "account.profile")
        if result.user.public_id:
            self._client._me_public_id = result.user.public_id
        return result

    async def balance(self) -> Balance:
        """Seller API balance. Every amount is integer kopecks."""
        payload = await self._raw().account.balance()
        return validate_response(Balance, payload, "account.balance")


class ExchangeRatesAPI:
    """USDT payout rates."""

    def __init__(self, client: Starvell) -> None:
        self._client = client

    def _raw(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw

    async def usdt_rub_payout(self) -> ExchangeRate:
        payload = await self._raw().account.exchange_rate_usdt_rub()
        return validate_response(ExchangeRate, payload, "exchange_rates.usdt_rub_payout")

    async def usdt_ltc_payout(self) -> ExchangeRate:
        payload = await self._raw().account.exchange_rate_usdt_ltc()
        return validate_response(ExchangeRate, payload, "exchange_rates.usdt_ltc_payout")


class CategoriesAPI:
    """Website games/categories catalogue used to inventory own offers."""

    def __init__(self, client: Starvell) -> None:
        self._client = client

    def _raw(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw

    async def catalog(self):
        from ..schemas import Catalog

        payload = await self._raw().catalog.catalog()
        return validate_response(Catalog, payload, "categories.catalog")
