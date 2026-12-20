"""Starvell enum values.

Wire enums are kept as strings on models so unknown values survive round trips;
these constants are for convenient comparisons.
"""

from __future__ import annotations

from enum import StrEnum


class OrderStatus(StrEnum):
    PRE_CREATED = "PRE_CREATED"
    CREATED = "CREATED"
    COMPLETED = "COMPLETED"
    REFUND = "REFUND"
    FAILED = "FAILED"


class OrderRefundType(StrEnum):
    FULL = "FULL"
    PARTIAL = "PARTIAL"
    COMPENSATION = "COMPENSATION"


class DisputeStatus(StrEnum):
    OPENED = "OPENED"
    CLOSED = "CLOSED"


class RefundRequestStatus(StrEnum):
    PENDING = "PENDING"
    SUPPORT_CONNECTED = "SUPPORT_CONNECTED"
    CANCELLED = "CANCELLED"
    REFUNDED = "REFUNDED"
    CLOSED_BY_CONFIRMATION = "CLOSED_BY_CONFIRMATION"


class MessageType(StrEnum):
    DEFAULT = "DEFAULT"
    NOTIFICATION = "NOTIFICATION"
    ORDER_FEEDBACK = "ORDER_FEEDBACK"


class OfferType(StrEnum):
    GAME_CURRENCY = "GAME_CURRENCY"
    LOT = "LOT"


class OfferDeliveryUnit(StrEnum):
    MINUTES = "MINUTES"
    HOURS = "HOURS"
    DAYS = "DAYS"


class OrderNotificationType(StrEnum):
    ORDER_PAYMENT = "ORDER_PAYMENT"
    ORDER_SELLER_COMPLETED = "ORDER_SELLER_COMPLETED"
    ORDER_COMPLETED = "ORDER_COMPLETED"
    ORDER_REOPENED = "ORDER_REOPENED"
    ORDER_REFUND = "ORDER_REFUND"
    ORDER_REFUND_REQUESTED = "ORDER_REFUND_REQUESTED"
    ORDER_REFUND_SUPPORT_CONNECTED = "ORDER_REFUND_SUPPORT_CONNECTED"
    ORDER_DISPUTE_OPENED = "ORDER_DISPUTE_OPENED"
    ORDER_DISPUTE_CLOSED = "ORDER_DISPUTE_CLOSED"
    REVIEW_CREATED = "REVIEW_CREATED"


class EventTypes(StrEnum):
    NEW_MESSAGE = "new_message"
    NEW_ORDER = "new_order"
    ORDER_STATUS_CHANGED = "order_status_changed"
    ORDER_SELLER_COMPLETED = "order_seller_completed"
    ORDER_CLOSED = "order_closed"
    ORDER_REFUNDED = "order_refunded"
    ORDER_DISPUTE_UPDATED = "order_dispute_updated"
    ORDER_REFUND_REQUEST_UPDATED = "order_refund_request_updated"
    NEW_REVIEW = "new_review"
    REVIEW_CHANGED = "review_changed"
    REVIEW_DELETED = "review_deleted"
    BALANCE_UPDATED = "balance_updated"
    VIEWED_OFFER = "viewed_offer"
