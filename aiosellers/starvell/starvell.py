from __future__ import annotations

import inspect
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from .api import (
    AccountAPI,
    CategoriesAPI,
    ChatsAPI,
    ExchangeRatesAPI,
    OffersAPI,
    OrdersAPI,
    ReviewsAPI,
)
from .client_config import StarvellClientConfig
from .events import StarvellEvent
from .listener import EventListener
from .raw import RawAPI
from .schemas import EventTypes
from .transport import StarvellTransport

logger = logging.getLogger("aiosellers.starvell")

Handler = Callable[[StarvellEvent], Awaitable[None]]
Predicate = Callable[[StarvellEvent], bool]
TextFilter = str | Callable[[str | None], bool]


@dataclass(slots=True)
class _Handler:
    event_type: EventTypes
    fn: Handler
    text: TextFilter | None = None
    predicate: Predicate | None = None


class Starvell:
    """High-level Starvell client.

    Seller API calls authenticate with ``api_key``. Website calls (profile,
    chat lookup, offers inventory/catalogue, uploads) authenticate with the
    ``session`` cookie. Both credentials are required for the listener.
    """

    def __init__(self, config: StarvellClientConfig | str | None = None) -> None:
        """Initialize the client.

        Args:
            config: ``StarvellClientConfig``, a website session string, or None.
        """
        if isinstance(config, str):
            config = StarvellClientConfig(session=config)
        elif config is None:
            config = StarvellClientConfig()
        self._config = config
        self._transport: StarvellTransport | None = None
        self._raw: RawAPI | None = None
        self._listener: EventListener | None = None
        self._handlers: list[_Handler] = []
        self._socket_factory: Callable[[], Any] | None = None
        self._bump_allowed_at: dict[int, float] = {}
        self._me_public_id: str | None = None
        self.account = AccountAPI(self)
        self.chats = ChatsAPI(self)
        self.orders = OrdersAPI(self)
        self.reviews = ReviewsAPI(self)
        self.offers = OffersAPI(self)
        self.categories = CategoriesAPI(self)
        self.exchange_rates = ExchangeRatesAPI(self)

    @property
    def config(self) -> StarvellClientConfig:
        return self._config

    @property
    def transport(self) -> StarvellTransport | None:
        return self._transport

    @property
    def me_id(self) -> str | None:
        """Cached public UUID from ``/v1/me``; never a numeric website id."""
        return self._me_public_id

    async def __aenter__(self) -> Starvell:
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:  # noqa: ANN001
        await self.close()

    async def start(self, *, http=None) -> None:
        """Open the HTTP session. ``http`` replaces tls_requests (tests, embedders)."""
        if self._transport is not None:
            return
        self._transport = StarvellTransport(self._config, http=http)
        self._raw = RawAPI(self._transport)

    async def close(self) -> None:
        transport = self._transport
        self._transport = None
        self._raw = None
        listener = self._listener
        self._listener = None
        if listener is not None:
            await listener._disconnect()
        if transport is not None:
            await transport.close()

    def listen(
        self,
        *,
        messages: bool = True,
        orders: bool = True,
        reviews: bool = True,
        interval: float | None = None,
    ):
        if self._transport is None:
            raise RuntimeError("Client is not started. Call start() or start_polling() first.")
        self._listener = EventListener(self)
        return self._listener.listen(
            messages=messages, orders=orders, reviews=reviews, interval=interval
        )

    async def start_polling(
        self,
        *,
        messages: bool = True,
        orders: bool = True,
        reviews: bool = True,
    ) -> None:
        await self.start()
        try:
            async for event in self.listen(messages=messages, orders=orders, reviews=reviews):
                await self._dispatch(event)
        finally:
            await self.close()

    def on(
        self,
        event_type: EventTypes,
        fn: Handler | Predicate | None = None,
        *,
        text: TextFilter | None = None,
    ):
        return self._on(event_type, fn, text=text)

    def on_message(self, fn: Handler | Predicate | None = None, *, text: TextFilter | None = None):
        return self._on(EventTypes.NEW_MESSAGE, fn, text=text)

    def on_new_order(
        self, fn: Handler | Predicate | None = None, *, text: TextFilter | None = None
    ):
        return self._on(EventTypes.NEW_ORDER, fn, text=text)

    def on_order_status_changed(
        self, fn: Handler | Predicate | None = None, *, text: TextFilter | None = None
    ):
        return self._on(EventTypes.ORDER_STATUS_CHANGED, fn, text=text)

    def on_order_closed(
        self, fn: Handler | Predicate | None = None, *, text: TextFilter | None = None
    ):
        return self._on(EventTypes.ORDER_CLOSED, fn, text=text)

    def on_order_refunded(
        self, fn: Handler | Predicate | None = None, *, text: TextFilter | None = None
    ):
        return self._on(EventTypes.ORDER_REFUNDED, fn, text=text)

    def on_new_review(
        self, fn: Handler | Predicate | None = None, *, text: TextFilter | None = None
    ):
        return self._on(EventTypes.NEW_REVIEW, fn, text=text)

    def _on(
        self,
        event_type: EventTypes,
        fn: Handler | Predicate | None = None,
        *,
        text: TextFilter | None = None,
    ):
        def register(func: Handler, predicate: Predicate | None = None) -> Handler:
            self._handlers.append(
                _Handler(
                    event_type=event_type,
                    fn=func,
                    text=text,
                    predicate=predicate,
                )
            )
            return func

        if fn is None:
            return register
        if inspect.iscoroutinefunction(fn):
            return register(fn)
        return lambda func: register(func, predicate=fn)

    async def _dispatch(self, event: StarvellEvent) -> None:
        for handler in list(self._handlers):
            if handler.event_type != event.type:
                continue
            if handler.text is not None:
                text = _event_text(event)
                try:
                    matched = handler.text(text) if callable(handler.text) else text == handler.text
                except Exception:
                    logger.exception("Event text filter failed")
                    continue
                if not matched:
                    continue
            if handler.predicate is not None:
                try:
                    if not handler.predicate(event):
                        continue
                except Exception:
                    logger.exception("Event filter failed")
                    continue
            try:
                result = handler.fn(event)
                if inspect.isawaitable(result):
                    await result
            except Exception:
                logger.exception("Event handler failed")


def _event_text(event: Any) -> str | None:
    message = getattr(event, "message", None)
    if message is not None:
        return message.content
    review = getattr(event, "review", None)
    if review is not None:
        return review.content
    order = getattr(event, "order", None)
    if order is not None and isinstance(order.offer_details, dict):
        brief = order.offer_details.get("briefDescription")
        if isinstance(brief, str):
            return brief
    return None


__all__ = ["Starvell"]
