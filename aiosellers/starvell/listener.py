"""Socket.IO listener with REST reconciliation for Starvell."""

from __future__ import annotations

import asyncio
import logging
import time
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from pydantic import ValidationError

from .core.config import StarvellConfig
from .core.exceptions import (
    ApiKeyRequiredError,
    SessionRequiredError,
    StarvellError,
    UnauthorizedError,
)
from .events import (
    BalanceUpdatedEvent,
    NewMessageEvent,
    NewOrderEvent,
    NewReviewEvent,
    OrderClosedEvent,
    OrderDisputeUpdatedEvent,
    OrderRefundedEvent,
    OrderRefundRequestUpdatedEvent,
    OrderSellerCompletedEvent,
    OrderStatusChangedEvent,
    ReviewChangedEvent,
    ReviewDeletedEvent,
    StarvellEvent,
    ViewedOfferEvent,
)
from .schemas import (
    Chat,
    ChatMessage,
    OrderDetail,
    Review,
    ViewedOffer,
    WebsiteBalance,
)

if TYPE_CHECKING:
    from ..starvell import Starvell

logger = logging.getLogger("aiosellers.starvell.listener")

NAMESPACES = ("/chats", "/user-notifications", "/orders", "/viewed-offers")
FULL_RECONCILE_SECONDS = 60.0
OPEN_ORDER_STATUSES = {"PRE_CREATED", "CREATED"}
_CRITICAL_ERRORS = (UnauthorizedError, ApiKeyRequiredError, SessionRequiredError)


@dataclass(slots=True)
class _OrderState:
    status: str | None
    paid_at: datetime | None
    seller_completed_at: datetime | None
    completed_at: datetime | None
    refunded_at: datetime | None
    refund_type: str | None
    dispute: tuple[str, str] | None
    refund_request: tuple[str, str] | None


@dataclass(slots=True)
class _ReviewState:
    rating: int
    content: str
    order_id: str | None
    response_id: str | None
    response_content: str | None

    @classmethod
    def from_review(cls, review: Review) -> _ReviewState:
        return cls(
            rating=review.rating,
            content=review.content,
            order_id=review.order_id,
            response_id=review.response.id if review.response else None,
            response_content=review.response.content if review.response else None,
        )


def _order_state(order: OrderDetail) -> _OrderState:
    return _OrderState(
        status=order.status,
        paid_at=order.paid_at,
        seller_completed_at=order.seller_completed_at,
        completed_at=order.completed_at,
        refunded_at=order.refunded_at,
        refund_type=order.refund_type,
        dispute=(order.dispute.id, order.dispute.status) if order.dispute else None,
        refund_request=(order.refund_request.id, order.refund_request.status)
        if order.refund_request
        else None,
    )


def _message_sort_key(message: ChatMessage) -> tuple[float, str]:
    created = message.created_at
    if created is None:
        return (0.0, message.id)
    stamp = created.timestamp() if created.tzinfo else created.replace(tzinfo=UTC).timestamp()
    return (stamp, message.id)


class EventListener:
    """Push events from Socket.IO, reconciled through the REST API."""

    def __init__(self, client: Starvell) -> None:
        self.client = client
        self._socket: Any = None
        self._connected = False
        self._queue: asyncio.Queue[dict[str, Any]] | None = None
        self._pending_signals: list[dict[str, Any]] = []
        self._reconnect_pending = False
        self._baseline_done = False
        self._messages = True
        self._orders = True
        self._reviews = True
        self._me_public_id: str | None = None
        self._chat_cache: dict[str, Chat] = {}
        self._chat_last: dict[str, str] = {}
        self._seen_messages: dict[str, set[str]] = {}
        self._seen_order: dict[str, deque[str]] = {}
        self._order_states: dict[str, _OrderState] = {}
        self._order_chat: dict[str, str] = {}
        self._tracked_orders: set[str] = set()
        self._review_states: dict[str, _ReviewState] = {}
        self._deleted_reviews: set[str] = set()
        self._last_rest_balance: tuple[int, int, int] | None = None
        self._last_socket_balance: tuple[int, int, int] | None = None
        self._last_viewed: dict[str, tuple[Any, Any, Any]] = {}
        client._listener = self

    # -- socket plumbing -------------------------------------------------

    def _signal(self, kind: str, data: Any = None) -> None:
        if kind == "reconnect":
            if self._reconnect_pending:
                return
            self._reconnect_pending = True
        signal = {"kind": kind, "data": data}
        if self._queue is not None:
            self._queue.put_nowait(signal)
        else:
            self._pending_signals.append(signal)
            if len(self._pending_signals) > 500:
                self._pending_signals.pop(0)

    def _on_message_created(self, data: Any) -> None:
        self._signal("message", data)

    def _on_sale_update(self, data: Any) -> None:
        self._signal("sale_update", data)

    def _on_balance_updated(self, data: Any) -> None:
        self._signal("balance", data)

    def _on_order_refunded_global(self, data: Any) -> None:
        self._signal("order_refunded_global", data)

    def _on_order_updated(self, data: Any) -> None:
        self._signal("order_updated", data)

    def _on_order_refunded(self, data: Any) -> None:
        self._signal("order_refunded", data)

    def _on_order_dispute_updated(self, data: Any) -> None:
        self._signal("order_dispute_updated", data)

    def _on_order_refund_request_updated(self, data: Any) -> None:
        self._signal("order_refund_request_updated", data)

    def _on_review_updated(self, data: Any) -> None:
        self._signal("review_updated", data)

    def _on_viewed_offer(self, data: Any) -> None:
        self._signal("viewed_offer", data)

    def _make_connect_handler(self, namespace: str):
        def handler(*_args: Any) -> None:
            self._connected = True
            if namespace == "/orders":
                self._resubscribe_orders()
            self._signal("reconnect")

        return handler

    def _make_disconnect_handler(self, _namespace: str):
        def handler(*_args: Any) -> None:
            self._connected = False

        return handler

    def _register_handlers(self, socket: Any) -> None:
        for namespace in NAMESPACES:
            socket.on("connect", self._make_connect_handler(namespace), namespace=namespace)
            socket.on("disconnect", self._make_disconnect_handler(namespace), namespace=namespace)
        socket.on("message_created", self._on_message_created, namespace="/chats")
        socket.on("review_updated", self._on_review_updated, namespace="/chats")
        socket.on("sale_update", self._on_sale_update, namespace="/user-notifications")
        socket.on("balance_updated", self._on_balance_updated, namespace="/user-notifications")
        socket.on(
            "order_refunded_global",
            self._on_order_refunded_global,
            namespace="/user-notifications",
        )
        socket.on("order_updated", self._on_order_updated, namespace="/orders")
        socket.on("order_refunded", self._on_order_refunded, namespace="/orders")
        socket.on("order_dispute_updated", self._on_order_dispute_updated, namespace="/orders")
        socket.on(
            "order_refund_request_updated",
            self._on_order_refund_request_updated,
            namespace="/orders",
        )
        socket.on("viewed_offer", self._on_viewed_offer, namespace="/viewed-offers")

    @property
    def config(self) -> StarvellConfig:
        transport = self.client._transport
        if transport is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return transport.config

    async def _connect(self) -> None:
        config = self.config
        if not config.session:
            raise SessionRequiredError("Starvell listener requires session")
        if not config.api_key:
            raise ApiKeyRequiredError("Starvell listener requires api_key")
        factory = self.client._socket_factory
        if factory is None:
            import socketio

            self._socket = socketio.AsyncClient(
                reconnection=True, logger=False, engineio_logger=False
            )
        else:
            self._socket = factory()
        self._register_handlers(self._socket)
        await self._socket.connect(
            config.socket_url,
            headers={"Cookie": config.cookie_header},
            namespaces=list(NAMESPACES),
            transports=["websocket"],
            socketio_path="socket.io",
        )

    async def _disconnect(self) -> None:
        socket = self._socket
        self._socket = None
        self._connected = False
        if socket is None:
            return
        try:
            await socket.disconnect()
        except Exception:  # noqa: BLE001 - shutdown must not mask listener errors
            logger.debug("Starvell socket disconnect failed", exc_info=True)

    def _resubscribe_orders(self) -> None:
        for order_id in sorted(self._tracked_orders):
            self._subscribe_order(order_id)

    def _subscribe_order(self, order_id: str) -> None:
        socket = self._socket
        if socket is None:
            return
        try:
            socket.emit("order_subscribe", {"orderId": order_id}, namespace="/orders")
        except Exception:  # noqa: BLE001 - a subscription retry happens on reconnect
            logger.debug("Starvell order subscribe failed", exc_info=True)

    # -- public iterator -------------------------------------------------

    async def listen(
        self,
        *,
        messages: bool = True,
        orders: bool = True,
        reviews: bool = True,
        interval: float | None = None,
    ):
        if self.client._transport is None or self.client._raw is None:
            raise RuntimeError("Client is not started. Call start() or start_polling() first.")
        wait = self.client._config.poll_interval if interval is None else interval
        self._messages = messages
        self._orders = orders
        self._reviews = reviews
        await self._connect()
        try:
            while not self._baseline_done:
                try:
                    await self._baseline(messages=messages, orders=orders, reviews=reviews)
                except _CRITICAL_ERRORS:
                    raise
                except StarvellError as exc:
                    logger.warning("Starvell baseline failed: %s", exc)
                    await asyncio.sleep(wait)
            self._queue = asyncio.Queue()
            for pending in self._pending_signals:
                self._queue.put_nowait(pending)
            self._pending_signals.clear()
            next_full = time.monotonic() + FULL_RECONCILE_SECONDS
            while True:
                batch = await self._next_batch(wait)
                events: list[StarvellEvent] = []
                if batch:
                    events.extend(await self._process_batch(batch))
                now = time.monotonic()
                if now >= next_full:
                    events.extend(
                        await self._reconcile(
                            messages=messages,
                            orders=orders,
                            reviews=reviews,
                            full=True,
                        )
                    )
                    next_full = now + FULL_RECONCILE_SECONDS
                elif not batch and not self._connected:
                    events.extend(
                        await self._reconcile(
                            messages=messages,
                            orders=orders,
                            reviews=reviews,
                            full=False,
                        )
                    )
                for event in events:
                    yield event
        finally:
            await self._disconnect()

    async def _next_batch(self, wait: float) -> list[dict[str, Any]]:
        assert self._queue is not None
        try:
            first = await asyncio.wait_for(self._queue.get(), timeout=wait)
        except TimeoutError:
            return []
        batch = [first]
        while True:
            try:
                batch.append(self._queue.get_nowait())
            except asyncio.QueueEmpty:
                break
        return batch

    async def _process_batch(self, batch: list[dict[str, Any]]) -> list[StarvellEvent]:
        events: list[StarvellEvent] = []
        chat_ids: list[str] = []
        seen_chats: set[str] = set()
        reconnect = False
        for signal in batch:
            kind = signal.get("kind")
            data = signal.get("data")
            if kind == "message":
                if not self._messages:
                    continue
                chat_id = data.get("chatId") if isinstance(data, dict) else None
                if isinstance(chat_id, str) and chat_id not in seen_chats:
                    seen_chats.add(chat_id)
                    chat_ids.append(chat_id)
                continue
            if kind == "reconnect":
                reconnect = True
                continue
            events.extend(await self._handle_signal(kind, data))
        for chat_id in chat_ids:
            events.extend(
                await self._guard(self._drain_chat(chat_id, self._chat_last.get(chat_id)))
            )
        if reconnect:
            self._reconnect_pending = False
            events.extend(
                await self._guard(
                    self._reconcile(
                        messages=self._messages,
                        orders=self._orders,
                        reviews=self._reviews,
                        full=True,
                    )
                )
            )
        return _dedup_events(events)

    async def _handle_signal(self, kind: Any, data: Any) -> list[StarvellEvent]:
        if kind == "sale_update" and isinstance(data, dict):
            order_id = data.get("orderId")
            if isinstance(order_id, str):
                return await self._guard(self._refresh_order(order_id))
            return []
        if kind in {"order_updated", "order_refunded", "order_refunded_global"}:
            if isinstance(data, dict) and isinstance(data.get("orderId"), str):
                return await self._guard(self._refresh_order(data["orderId"]))
            return []
        if kind in {"order_dispute_updated", "order_refund_request_updated"}:
            return await self._guarded_order_signal(kind, data)
        if kind == "balance" and isinstance(data, dict):
            return await self._guard(self._socket_balance(data))
        if kind == "viewed_offer" and isinstance(data, dict):
            return self._socket_viewed_offer(data)
        if kind == "review_updated" and isinstance(data, dict):
            return await self._guarded_review_updated(data)
        if kind == "message" and isinstance(data, dict) and self._messages:
            chat_id = data.get("chatId")
            if isinstance(chat_id, str):
                return await self._guard(self._drain_chat(chat_id, self._chat_last.get(chat_id)))
        return []

    async def _guarded_order_signal(self, kind: str, data: Any) -> list[StarvellEvent]:
        if not isinstance(data, dict) or not isinstance(data.get("orderId"), str):
            return []
        order_id = data["orderId"]
        try:
            return await self._refresh_order(order_id)
        except _CRITICAL_ERRORS:
            raise
        except StarvellError as exc:
            logger.warning("Starvell %s refresh failed: %s", kind, exc)
        status = data.get("status")
        if kind == "order_dispute_updated" and isinstance(status, str):
            return [
                OrderDisputeUpdatedEvent(
                    client=self.client,
                    order_id=order_id,
                    status=status,
                    order_short_id=_opt_str(data.get("orderShortId")),
                    chat_id=self._order_chat.get(order_id),
                )
            ]
        if kind == "order_refund_request_updated" and isinstance(status, str):
            return [
                OrderRefundRequestUpdatedEvent(
                    client=self.client,
                    order_id=order_id,
                    status=status,
                    refund_request_id=_opt_str(data.get("refundRequestId")),
                    order_short_id=_opt_str(data.get("orderShortId")),
                    chat_id=self._order_chat.get(order_id),
                )
            ]
        return []

    async def _guarded_review_updated(self, data: Any) -> list[StarvellEvent]:
        review_id = data.get("reviewId")
        if not isinstance(review_id, str):
            return []
        chat_id = _opt_str(data.get("chatId"))
        review_payload = data.get("review")
        if review_payload is None:
            return self._delete_review(review_id, chat_id=chat_id)
        try:
            snapshot = Review.model_validate({**review_payload, "id": review_id})
        except ValidationError:
            logger.warning("Starvell review_updated payload is invalid")
            return []
        state = self._review_states.get(review_id)
        if state is not None and snapshot.order_id is None:
            snapshot = snapshot.model_copy(update={"order_id": state.order_id})
        if state is not None and state.order_id:
            try:
                return await self._refresh_review_for_order(
                    state.order_id, chat_id=chat_id, review_id=review_id
                )
            except _CRITICAL_ERRORS:
                raise
            except StarvellError as exc:
                logger.warning("Starvell review reconciliation failed: %s", exc)
        if state is None:
            self._review_states[review_id] = _ReviewState.from_review(snapshot)
            self._deleted_reviews.discard(review_id)
            return [
                ReviewChangedEvent(
                    client=self.client,
                    review=snapshot,
                    review_id=review_id,
                    chat_id=chat_id,
                )
            ]
        return self._apply_review(snapshot, chat_id=chat_id)

    # -- baseline and reconciliation ------------------------------------

    async def _baseline(self, *, messages: bool, orders: bool, reviews: bool) -> None:
        me = await self.client.account.me()
        self._me_public_id = me.public_id
        self.client._me_public_id = me.public_id
        if messages:
            await self._reconcile_chats(full=True, emit=False)
        if orders:
            await self._reconcile_orders(full=True, emit=False)
        if reviews:
            await self._reconcile_reviews(full=True, emit=False)
        await self._reconcile_balance(emit=False)
        self._baseline_done = True

    async def _reconcile(
        self, *, messages: bool, orders: bool, reviews: bool, full: bool
    ) -> list[StarvellEvent]:
        events: list[StarvellEvent] = []
        if messages:
            events.extend(await self._guard(self._reconcile_chats(full=full, emit=True)))
        if orders:
            events.extend(await self._guard(self._reconcile_orders(full=full, emit=True)))
        if reviews:
            events.extend(await self._guard(self._reconcile_reviews(full=full, emit=True)))
        events.extend(await self._guard(self._reconcile_balance(emit=True)))
        return events

    async def _reconcile_chats(self, *, full: bool, emit: bool) -> list[StarvellEvent]:
        events: list[StarvellEvent] = []
        chats: list[Chat] = []
        if full:
            async for chat in self.client.chats.iter(limit=50):
                chats.append(chat)
        else:
            chats = await self.client.chats.list(limit=50)
        for chat in chats:
            self._chat_cache[chat.id] = chat
            last = chat.last_message.id if chat.last_message is not None else None
            previous = self._chat_last.get(chat.id)
            if not emit:
                if last is not None:
                    self._chat_last[chat.id] = last
                continue
            if last is None:
                continue
            if previous is None:
                events.extend(await self._drain_chat(chat.id, None))
            elif previous != last:
                events.extend(await self._drain_chat(chat.id, previous))
        return events

    async def _drain_chat(self, chat_id: str, after_id: str | None) -> list[StarvellEvent]:
        events: list[StarvellEvent] = []
        collected: list[ChatMessage] = []
        newest: str | None = None
        if after_id is None:
            page = await self.client.chats.messages.list(chat_id, limit=50)
            collected.extend(page.data)
            if page.data:
                newest = page.data[0].id
        else:
            cursor = after_id
            newest = after_id
            while True:
                page = await self.client.chats.messages.list(chat_id, limit=50, after_id=cursor)
                if not page.data:
                    break
                collected.extend(page.data)
                next_cursor = page.data[0].id
                if next_cursor == cursor:
                    break
                newest = next_cursor
                cursor = next_cursor
                if not page.has_more_after:
                    break
        if newest is not None:
            self._chat_last[chat_id] = newest
        for message in sorted(collected, key=_message_sort_key):
            if self._seen_message(chat_id, message.id):
                continue
            is_own = (
                self._me_public_id is not None and message.author_public_id == self._me_public_id
            )
            events.append(
                NewMessageEvent(
                    client=self.client,
                    chat_id=chat_id,
                    message=message,
                    is_own=is_own,
                )
            )
            events.extend(await self._chat_notification_events(chat_id, message))
        return events

    def _seen_message(self, chat_id: str, message_id: str) -> bool:
        seen = self._seen_messages.get(chat_id)
        if seen is None:
            seen = set()
            self._seen_messages[chat_id] = seen
            self._seen_order[chat_id] = deque(maxlen=500)
        if message_id in seen:
            return True
        order = self._seen_order[chat_id]
        if len(order) == order.maxlen:
            seen.discard(order.popleft())
        order.append(message_id)
        seen.add(message_id)
        return False

    async def _chat_notification_events(
        self, chat_id: str, message: ChatMessage
    ) -> list[StarvellEvent]:
        metadata = message.metadata
        if not isinstance(metadata, dict):
            return []
        notification = metadata.get("notificationType")
        if not isinstance(notification, str):
            return []
        order_id = metadata.get("orderId")
        if not isinstance(order_id, str) and message.order is not None:
            order_id = message.order.id
        if notification == "REVIEW_CREATED":
            review_id = metadata.get("reviewId")
            if isinstance(order_id, str):
                return await self._guard(
                    self._refresh_review_for_order(
                        order_id,
                        chat_id=chat_id,
                        review_id=review_id if isinstance(review_id, str) else None,
                    )
                )
            return []
        if notification.startswith("ORDER_") and isinstance(order_id, str):
            return await self._guard(self._refresh_order(order_id, chat_id=chat_id))
        return []

    async def _reconcile_orders(self, *, full: bool, emit: bool) -> list[StarvellEvent]:
        events: list[StarvellEvent] = []
        summaries: dict[str, Any] = {}
        for order in await self.client.orders.list(limit=150):
            summaries[order.id] = order
        if full:
            async for order in self.client.orders.iter(limit=150, status="CREATED"):
                summaries[order.id] = order
        else:
            for order in await self.client.orders.list(limit=150, status="CREATED"):
                summaries[order.id] = order
        for order_id in summaries:
            try:
                events.extend(await self._refresh_order(order_id, emit=emit))
            except _CRITICAL_ERRORS:
                raise
            except StarvellError as exc:
                logger.warning("Starvell order %s refresh failed: %s", order_id, exc)
        return events

    async def _refresh_order(
        self, order_id: str, *, chat_id: str | None = None, emit: bool = True
    ) -> list[StarvellEvent]:
        detail = await self.client.orders.get(order_id)
        if chat_id is not None:
            self._order_chat[order_id] = chat_id
        if detail.status in OPEN_ORDER_STATUSES:
            if order_id not in self._tracked_orders:
                self._tracked_orders.add(order_id)
                self._subscribe_order(order_id)
        else:
            self._tracked_orders.discard(order_id)
        return self._apply_order(detail, emit=emit)

    def _apply_order(self, order: OrderDetail, *, emit: bool = True) -> list[StarvellEvent]:
        chat_id = self._order_chat.get(order.id)
        state = self._order_states.get(order.id)
        if state is None:
            self._order_states[order.id] = _order_state(order)
            if not emit:
                return []
            events: list[StarvellEvent] = []
            if order.paid_at is not None and order.status in {"CREATED", "COMPLETED", "REFUND"}:
                events.append(NewOrderEvent(client=self.client, order=order, chat_id=chat_id))
            if order.seller_completed_at is not None:
                events.append(
                    OrderSellerCompletedEvent(client=self.client, order=order, chat_id=chat_id)
                )
            if order.status == "COMPLETED":
                events.append(OrderClosedEvent(client=self.client, order=order, chat_id=chat_id))
            if order.is_refunded:
                events.append(OrderRefundedEvent(client=self.client, order=order, chat_id=chat_id))
            if order.dispute is not None:
                events.append(
                    OrderDisputeUpdatedEvent(
                        client=self.client,
                        order_id=order.id,
                        status=order.dispute.status,
                        order_short_id=order.short_id,
                        chat_id=chat_id,
                    )
                )
            if order.refund_request is not None:
                events.append(
                    OrderRefundRequestUpdatedEvent(
                        client=self.client,
                        order_id=order.id,
                        status=order.refund_request.status,
                        refund_request_id=order.refund_request.id,
                        order_short_id=order.short_id,
                        chat_id=chat_id,
                    )
                )
            return events

        previous_status = state.status
        events = []
        if previous_status != order.status:
            events.append(
                OrderStatusChangedEvent(
                    client=self.client,
                    order=order,
                    previous_status=previous_status,
                    chat_id=chat_id,
                )
            )
        if (
            order.status == "CREATED"
            and order.paid_at is not None
            and state.paid_at is None
            and previous_status not in {"COMPLETED", "REFUND"}
        ):
            events.append(NewOrderEvent(client=self.client, order=order, chat_id=chat_id))
        if (
            order.seller_completed_at is not None
            and order.seller_completed_at != state.seller_completed_at
        ):
            events.append(
                OrderSellerCompletedEvent(client=self.client, order=order, chat_id=chat_id)
            )
        closed_emitted = False
        if order.status == "COMPLETED" and previous_status != "COMPLETED":
            events.append(OrderClosedEvent(client=self.client, order=order, chat_id=chat_id))
            closed_emitted = True
        if (
            not closed_emitted
            and order.completed_at is not None
            and order.completed_at != state.completed_at
        ):
            events.append(OrderClosedEvent(client=self.client, order=order, chat_id=chat_id))
        if order.is_refunded and (
            previous_status != "REFUND"
            or order.refunded_at != state.refunded_at
            or order.refund_type != state.refund_type
        ):
            if previous_status != "REFUND":
                events.append(OrderRefundedEvent(client=self.client, order=order, chat_id=chat_id))
            elif order.refunded_at != state.refunded_at or order.refund_type != state.refund_type:
                events.append(OrderRefundedEvent(client=self.client, order=order, chat_id=chat_id))
        dispute = (order.dispute.id, order.dispute.status) if order.dispute else None
        if dispute is not None and dispute != state.dispute:
            events.append(
                OrderDisputeUpdatedEvent(
                    client=self.client,
                    order_id=order.id,
                    status=order.dispute.status if order.dispute else "",
                    order_short_id=order.short_id,
                    chat_id=chat_id,
                )
            )
        refund_request = (
            (order.refund_request.id, order.refund_request.status) if order.refund_request else None
        )
        if refund_request is not None and refund_request != state.refund_request:
            events.append(
                OrderRefundRequestUpdatedEvent(
                    client=self.client,
                    order_id=order.id,
                    status=order.refund_request.status if order.refund_request else "",
                    refund_request_id=order.refund_request.id if order.refund_request else None,
                    order_short_id=order.short_id,
                    chat_id=chat_id,
                )
            )
        self._order_states[order.id] = _order_state(order)
        return events

    async def _reconcile_reviews(self, *, full: bool, emit: bool) -> list[StarvellEvent]:
        events: list[StarvellEvent] = []
        rows: list[Review] = []
        if full:
            async for review in self.client.reviews.iter(limit=30):
                rows.append(review)
        else:
            rows = await self.client.reviews.list(limit=30)
        seen_ids: set[str] = set()
        for review in rows:
            seen_ids.add(review.id)
            self._deleted_reviews.discard(review.id)
            events.extend(self._apply_review(review, emit=emit))
        if full and emit:
            for review_id in list(self._review_states):
                if review_id not in seen_ids:
                    events.extend(self._delete_review(review_id))
        return events

    def _apply_review(
        self, review: Review, *, emit: bool = True, chat_id: str | None = None
    ) -> list[StarvellEvent]:
        state = self._review_states.get(review.id)
        if state is None:
            self._review_states[review.id] = _ReviewState.from_review(review)
            self._deleted_reviews.discard(review.id)
            if not emit:
                return []
            return [NewReviewEvent(client=self.client, review=review, chat_id=chat_id)]
        new_state = _ReviewState.from_review(review)
        if new_state != state:
            self._review_states[review.id] = new_state
            if not emit:
                return []
            return [
                ReviewChangedEvent(
                    client=self.client,
                    review=review,
                    review_id=review.id,
                    chat_id=chat_id,
                )
            ]
        return []

    def _delete_review(self, review_id: str, *, chat_id: str | None = None) -> list[StarvellEvent]:
        self._review_states.pop(review_id, None)
        if review_id in self._deleted_reviews:
            return []
        self._deleted_reviews.add(review_id)
        return [ReviewDeletedEvent(client=self.client, review_id=review_id, chat_id=chat_id)]

    async def _refresh_review_for_order(
        self,
        order_id: str,
        *,
        chat_id: str | None = None,
        review_id: str | None = None,
    ) -> list[StarvellEvent]:
        review = await self.client.reviews.by_order(order_id)
        if review is None:
            if review_id is not None:
                return self._delete_review(review_id, chat_id=chat_id)
            return []
        return self._apply_review(review, chat_id=chat_id)

    # -- balance and viewed offers --------------------------------------

    async def _reconcile_balance(self, *, emit: bool) -> list[StarvellEvent]:
        balance = await self.client.account.balance()
        key = (
            balance.rub_balance,
            balance.held_rub_balance,
            balance.withdrawable_rub_balance,
        )
        changed = self._last_rest_balance is not None and key != self._last_rest_balance
        self._last_rest_balance = key
        if emit and changed:
            return [BalanceUpdatedEvent(client=self.client, balance=balance, source="rest")]
        return []

    async def _socket_balance(self, data: dict[str, Any]) -> list[StarvellEvent]:
        balance = WebsiteBalance.model_validate(data)
        key = (
            balance.rub_balance,
            balance.holded_rub_balance,
            balance.withdrawable_rub_balance,
        )
        changed = key != self._last_socket_balance
        self._last_socket_balance = key
        if changed:
            return [BalanceUpdatedEvent(client=self.client, balance=balance, source="socket")]
        return []

    def _socket_viewed_offer(self, data: dict[str, Any]) -> list[StarvellEvent]:
        buyer = data.get("buyerPublicId") or data.get("buyerId")
        if buyer is None:
            return []
        buyer_id = str(buyer)
        payload = data.get("offer")
        offer: ViewedOffer | None = None
        if isinstance(payload, dict):
            try:
                offer = ViewedOffer.model_validate(payload)
            except ValidationError:
                logger.warning("Starvell viewed_offer payload is invalid")
                return []
        key = (
            offer.public_id if offer else None,
            offer.availability if offer else None,
            offer.brief_description if offer else None,
        )
        if self._last_viewed.get(buyer_id) == key:
            return []
        self._last_viewed[buyer_id] = key
        return [ViewedOfferEvent(client=self.client, buyer_public_id=buyer_id, offer=offer)]

    # -- errors ---------------------------------------------------------

    async def _guard(self, coro) -> list[StarvellEvent]:
        try:
            return await coro
        except _CRITICAL_ERRORS:
            raise
        except StarvellError as exc:
            logger.warning("Starvell reconciliation failed: %s", exc)
            return []


def _opt_str(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def _dedup_events(events: list[StarvellEvent]) -> list[StarvellEvent]:
    """Drop exact duplicates created by overlapping signal paths."""
    seen: set[tuple[Any, ...]] = set()
    result: list[StarvellEvent] = []
    for event in events:
        if isinstance(event, NewMessageEvent):
            key = ("msg", event.chat_id, event.message.id)
        elif isinstance(event, ReviewDeletedEvent):
            key = ("review_deleted", event.review_id)
        elif hasattr(event, "order") and event.order is not None:
            key = (
                type(event).__name__,
                event.order.id,
                event.order.status,
                event.order.seller_completed_at,
                event.order.completed_at,
                event.order.refunded_at,
            )
        elif isinstance(event, ReviewChangedEvent):
            key = (
                "review_changed",
                event.review_id,
                event.review.rating if event.review else None,
                event.review.content if event.review else None,
                event.review.response.id if event.review and event.review.response else None,
                event.review.response.content if event.review and event.review.response else None,
            )
        elif isinstance(event, NewReviewEvent):
            key = ("review_new", event.review.id)
        elif isinstance(event, BalanceUpdatedEvent):
            key = (
                "balance",
                event.source,
                event.balance.rub_balance,
                getattr(event.balance, "held_rub_balance", None),
                getattr(event.balance, "holded_rub_balance", None),
                event.balance.withdrawable_rub_balance,
            )
        elif isinstance(event, ViewedOfferEvent):
            key = (
                "viewed",
                event.buyer_public_id,
                event.offer.public_id if event.offer else None,
                event.offer.availability if event.offer else None,
                event.offer.brief_description if event.offer else None,
            )
        else:
            key = (
                type(event).__name__,
                getattr(event, "order_id", None),
                getattr(event, "status", None),
            )
        if key in seen:
            continue
        seen.add(key)
        result.append(event)
    return result
