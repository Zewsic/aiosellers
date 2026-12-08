from __future__ import annotations

import logging

from .api import (
    AccountAPI,
    AdvertisingAPI,
    CategoriesAPI,
    ChatsAPI,
    GoodsAPI,
    JobsAPI,
    OffersAPI,
    OptionsAPI,
    OrdersAPI,
    ProductsAPI,
    ReviewsAPI,
)
from .client_config import GGSelClientConfig
from .raw import RawAPI
from .transport import GGSelTransport

logger = logging.getLogger("aiosellers.ggsel")


class GGSel:
    """High-level GGSel seller client.

    V2 (offers, products, options, categories, advertising, jobs) authenticates
    with the api key in the `Authorization` header. V1 (account, orders, chats,
    reviews, goods) takes a seller token, which this client signs and caches
    from the same api key and `seller_id`.
    """

    def __init__(self, config: GGSelClientConfig | str | None = None) -> None:
        """Initialize the client.

        Args:
            config: `GGSelClientConfig`, an api key string, or None to read
                `GGSEL_API_KEY` and `GGSEL_SELLER_ID` from the environment.
        """
        if isinstance(config, str):
            config = GGSelClientConfig(api_key=config)
        elif config is None:
            config = GGSelClientConfig()
        self._config = config
        self._transport: GGSelTransport | None = None
        self._raw: RawAPI | None = None
        self.offers = OffersAPI(self)
        self.products = ProductsAPI(self)
        self.options = OptionsAPI(self)
        self.categories = CategoriesAPI(self)
        self.advertising = AdvertisingAPI(self)
        self.jobs = JobsAPI(self)
        self.account = AccountAPI(self)
        self.orders = OrdersAPI(self)
        self.chats = ChatsAPI(self)
        self.reviews = ReviewsAPI(self)
        self.goods = GoodsAPI(self)

    @property
    def transport(self) -> GGSelTransport | None:
        return self._transport

    @property
    def seller_id(self) -> int | None:
        return None if self._transport is None else self._transport.seller_id

    async def __aenter__(self) -> GGSel:
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:  # noqa: ANN001
        await self.close()

    async def start(self, *, http=None) -> None:
        """Open the session. `http` replaces the tls_requests client (tests, embedders)."""
        if self._transport is not None:
            return
        self._transport = GGSelTransport(self._config, http=http)
        self._raw = RawAPI(self._transport)

    async def close(self) -> None:
        transport = self._transport
        self._transport = None
        self._raw = None
        if transport is not None:
            await transport.close()

    async def login(self, *, force: bool = False):
        """Return the V1 token, signing a fresh one when needed."""
        await self.start()
        return await self.account.login(force=force)
