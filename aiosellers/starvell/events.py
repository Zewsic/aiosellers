"""Starvell listener event types."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .schemas import (
    Balance,
    ChatMessage,
    EventTypes,
    OrderDetail,
    Review,
    ViewedOffer,
    WebsiteBalance,
)

if TYPE_CHECKING:
    from .starvell import Starvell


@dataclass(slots=True)
class NewMessageEvent:
    client: Starvell
    chat_id: str
    message: ChatMessage
    is_own: bool = False
    type: EventTypes = EventTypes.NEW_MESSAGE


@dataclass(slots=True)
class NewOrderEvent:
    client: Starvell
    order: OrderDetail
    chat_id: str | None = None
    type: EventTypes = EventTypes.NEW_ORDER


@dataclass(slots=True)
class OrderStatusChangedEvent:
    client: Starvell
    order: OrderDetail
    previous_status: str | None = None
    chat_id: str | None = None
    type: EventTypes = EventTypes.ORDER_STATUS_CHANGED


@dataclass(slots=True)
class OrderSellerCompletedEvent:
    client: Starvell
    order: OrderDetail
    chat_id: str | None = None
    type: EventTypes = EventTypes.ORDER_SELLER_COMPLETED


@dataclass(slots=True)
class OrderClosedEvent:
    client: Starvell
    order: OrderDetail
    chat_id: str | None = None
    type: EventTypes = EventTypes.ORDER_CLOSED


@dataclass(slots=True)
class OrderRefundedEvent:
    client: Starvell
    order: OrderDetail
    chat_id: str | None = None
    type: EventTypes = EventTypes.ORDER_REFUNDED


@dataclass(slots=True)
class OrderDisputeUpdatedEvent:
    client: Starvell
    order_id: str
    status: str
    order_short_id: str | None = None
    chat_id: str | None = None
    type: EventTypes = EventTypes.ORDER_DISPUTE_UPDATED


@dataclass(slots=True)
class OrderRefundRequestUpdatedEvent:
    client: Starvell
    order_id: str
    status: str
    refund_request_id: str | None = None
    order_short_id: str | None = None
    chat_id: str | None = None
    type: EventTypes = EventTypes.ORDER_REFUND_REQUEST_UPDATED


@dataclass(slots=True)
class NewReviewEvent:
    client: Starvell
    review: Review
    chat_id: str | None = None
    type: EventTypes = EventTypes.NEW_REVIEW


@dataclass(slots=True)
class ReviewChangedEvent:
    client: Starvell
    review: Review | None
    review_id: str
    chat_id: str | None = None
    type: EventTypes = EventTypes.REVIEW_CHANGED


@dataclass(slots=True)
class ReviewDeletedEvent:
    client: Starvell
    review_id: str
    chat_id: str | None = None
    type: EventTypes = EventTypes.REVIEW_DELETED


@dataclass(slots=True)
class BalanceUpdatedEvent:
    client: Starvell
    balance: Balance | WebsiteBalance
    source: str = "socket"
    type: EventTypes = EventTypes.BALANCE_UPDATED


@dataclass(slots=True)
class ViewedOfferEvent:
    client: Starvell
    buyer_public_id: str
    offer: ViewedOffer | None
    type: EventTypes = EventTypes.VIEWED_OFFER


StarvellEvent = (
    NewMessageEvent
    | NewOrderEvent
    | OrderStatusChangedEvent
    | OrderSellerCompletedEvent
    | OrderClosedEvent
    | OrderRefundedEvent
    | OrderDisputeUpdatedEvent
    | OrderRefundRequestUpdatedEvent
    | NewReviewEvent
    | ReviewChangedEvent
    | ReviewDeletedEvent
    | BalanceUpdatedEvent
    | ViewedOfferEvent
)

__all__ = [
    "BalanceUpdatedEvent",
    "NewMessageEvent",
    "NewOrderEvent",
    "NewReviewEvent",
    "OrderClosedEvent",
    "OrderDisputeUpdatedEvent",
    "OrderRefundRequestUpdatedEvent",
    "OrderRefundedEvent",
    "OrderSellerCompletedEvent",
    "OrderStatusChangedEvent",
    "ReviewChangedEvent",
    "ReviewDeletedEvent",
    "StarvellEvent",
    "ViewedOfferEvent",
]
