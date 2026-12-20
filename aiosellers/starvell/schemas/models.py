from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ApiModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")


# --- account ---------------------------------------------------------------


class AccountMe(ApiModel):
    public_id: str = Field(alias="publicId")
    username: str = ""


class WebsiteUser(ApiModel):
    id: int | None = None
    public_id: str | None = Field(default=None, alias="publicId")
    username: str | None = None
    email: str | None = None
    rating: float | None = None
    is_seller: bool | None = Field(default=None, alias="isSeller")
    is_banned: bool | None = Field(default=None, alias="isBanned")
    roles: list[str] = Field(default_factory=list)


class WebsiteBalance(ApiModel):
    """Balance as sent by starvell.com (note ``holdedRubBalance``)."""

    rub_balance: int = Field(default=0, alias="rubBalance")
    holded_rub_balance: int = Field(default=0, alias="holdedRubBalance")
    withdrawable_rub_balance: int = Field(default=0, alias="withdrawableRubBalance")


class Profile(ApiModel):
    user: WebsiteUser
    balance: WebsiteBalance | None = None
    is_imitated: bool = Field(default=False, alias="isImitated")


class Balance(ApiModel):
    """Seller API ``/v1/balance``; amounts are integer kopecks."""

    rub_balance: int = Field(default=0, alias="rubBalance")
    held_rub_balance: int = Field(default=0, alias="heldRubBalance")
    withdrawable_rub_balance: int = Field(default=0, alias="withdrawableRubBalance")


# --- categories ------------------------------------------------------------


class CatalogCategory(ApiModel):
    id: int
    name: str = ""
    slug: str = ""


class CatalogGame(ApiModel):
    id: int
    name: str = ""
    slug: str = ""
    categories: list[CatalogCategory] = Field(default_factory=list)


class Catalog(ApiModel):
    games: list[CatalogGame] = Field(default_factory=list)


# --- chats -----------------------------------------------------------------


class ChatParticipant(ApiModel):
    public_id: str = Field(default="", alias="publicId")
    username: str = ""
    is_operator: bool = Field(default=False, alias="isOperator")


class ChatLastMessage(ApiModel):
    id: str
    type: str = "DEFAULT"
    content: str | None = None
    author_public_id: str | None = Field(default=None, alias="authorPublicId")
    created_at: datetime | None = Field(default=None, alias="createdAt")


class Chat(ApiModel):
    id: str
    participants: list[ChatParticipant] = Field(default_factory=list)
    last_message: ChatLastMessage | None = Field(default=None, alias="lastMessage")
    unread_message_count: int = Field(default=0, alias="unreadMessageCount")
    has_active_refund_request: bool = Field(default=False, alias="hasActiveRefundRequest")


class ChatPage(ApiModel):
    data: list[Chat] = Field(default_factory=list)
    has_more: bool = Field(default=False, alias="hasMore")


class MessageButton(ApiModel):
    text: str = ""
    url: str = ""


class Attachment(ApiModel):
    url: str
    width: int | None = None
    height: int | None = None


class MessageOrder(ApiModel):
    id: str
    short_id: str | None = Field(default=None, alias="shortId")
    status: str = ""
    base_price: int = Field(default=0, alias="basePrice")
    offer_public_id: str | None = Field(default=None, alias="offerPublicId")


class ChatMessage(ApiModel):
    id: str
    type: str = "DEFAULT"
    content: str | None = None
    author_public_id: str | None = Field(default=None, alias="authorPublicId")
    images: list[Attachment] = Field(default_factory=list)
    videos: list[Attachment] = Field(default_factory=list)
    metadata: Any = None
    reply_to_message_id: str | None = Field(default=None, alias="replyToMessageId")
    buttons: list[MessageButton] = Field(default_factory=list)
    order: MessageOrder | None = None
    created_at: datetime | None = Field(default=None, alias="createdAt")

    @property
    def has_attachments(self) -> bool:
        return bool(self.images or self.videos)


class MessagePage(ApiModel):
    data: list[ChatMessage] = Field(default_factory=list)
    has_more_before: bool = Field(default=False, alias="hasMoreBefore")
    has_more_after: bool = Field(default=False, alias="hasMoreAfter")

    def __iter__(self):
        return iter(self.data)

    def __len__(self) -> int:
        return len(self.data)

    def __getitem__(self, index):
        return self.data[index]


class MessageReceipt(ApiModel):
    id: str
    chat_id: str = Field(alias="chatId")
    created_at: datetime | None = Field(default=None, alias="createdAt")


class ViewedOffer(ApiModel):
    public_id: str = Field(alias="publicId")
    type: str = ""
    game: str = ""
    category: str = ""
    sub_category: str | None = Field(default=None, alias="subCategory")
    brief_description: str | None = Field(default=None, alias="briefDescription")
    availability: int | None = None
    attributes_view: list[Any] = Field(default_factory=list, alias="attributesView")


class ViewedOfferResult(ApiModel):
    offer: ViewedOffer | None = None


# --- orders ----------------------------------------------------------------


class OrderArg(ApiModel):
    id: str
    name_ru: str = Field(default="", alias="nameRu")
    value: str = ""
    is_sensitive: bool = Field(default=False, alias="isSensitive")


class OrderBuyer(ApiModel):
    public_id: str = Field(default="", alias="publicId")
    username: str = ""


class OrderSummary(ApiModel):
    id: str
    short_id: str | None = Field(default=None, alias="shortId")
    status: str = ""
    base_price: int = Field(default=0, alias="basePrice")
    total_price: int = Field(default=0, alias="totalPrice")
    quantity: int = 1
    offer_details: Any = Field(default=None, alias="offerDetails")
    order_args: list[OrderArg] = Field(default_factory=list, alias="orderArgs")
    buyer: OrderBuyer | None = None
    created_at: datetime | None = Field(default=None, alias="createdAt")


class OrderDispute(ApiModel):
    id: str
    status: str = ""


class OrderRefundRequest(ApiModel):
    id: str
    status: str = ""
    created_at: datetime | None = Field(default=None, alias="createdAt")


class OrderDetail(OrderSummary):
    refund_type: str | None = Field(default=None, alias="refundType")
    offer_public_id: str | None = Field(default=None, alias="offerPublicId")
    delivered_goods: list[str] = Field(default_factory=list, alias="deliveredGoods")
    paid_at: datetime | None = Field(default=None, alias="paidAt")
    seller_completed_at: datetime | None = Field(default=None, alias="sellerCompletedAt")
    completed_at: datetime | None = Field(default=None, alias="completedAt")
    refunded_at: datetime | None = Field(default=None, alias="refundedAt")
    dispute: OrderDispute | None = None
    refund_request: OrderRefundRequest | None = Field(default=None, alias="refundRequest")

    @property
    def is_paid(self) -> bool:
        """A paid order waiting for the seller. Unpaid states never count."""
        return self.status == "CREATED" and self.paid_at is not None

    @property
    def is_seller_completed(self) -> bool:
        return self.seller_completed_at is not None

    @property
    def is_buyer_completed(self) -> bool:
        return self.status == "COMPLETED"

    @property
    def is_refunded(self) -> bool:
        return self.status == "REFUND" or self.refunded_at is not None


class OrderPage(ApiModel):
    data: list[OrderSummary] = Field(default_factory=list)
    has_more: bool = Field(default=False, alias="hasMore")


# --- reviews ---------------------------------------------------------------


class ReviewAuthor(ApiModel):
    public_id: str = Field(default="", alias="publicId")
    username: str = ""


class ReviewResponse(ApiModel):
    id: str
    review_id: str | None = Field(default=None, alias="reviewId")
    content: str = ""
    created_at: datetime | None = Field(default=None, alias="createdAt")
    updated_at: datetime | None = Field(default=None, alias="updatedAt")


class Review(ApiModel):
    id: str
    rating: int = 0
    content: str = ""
    author: ReviewAuthor | None = None
    order_id: str | None = Field(default=None, alias="orderId")
    order_short_id: str | None = Field(default=None, alias="orderShortId")
    response: ReviewResponse | None = None
    created_at: datetime | None = Field(default=None, alias="createdAt")


class ReviewDetail(Review):
    is_hidden: bool = Field(default=False, alias="isHidden")


class ReviewPage(ApiModel):
    data: list[Review] = Field(default_factory=list)
    has_more: bool = Field(default=False, alias="hasMore")


# --- offers (website) ------------------------------------------------------


class OfferDescription(ApiModel):
    brief_description: str | None = Field(default=None, alias="briefDescription")
    description: str | None = None


class OfferDescriptions(ApiModel):
    rus: OfferDescription | None = None
    eng: OfferDescription | None = None


class WebsiteOffer(ApiModel):
    public_id: str = Field(alias="publicId")
    type: str | None = None
    price: Decimal | None = None
    availability: int | None = None
    is_active: bool | None = Field(default=None, alias="isActive")
    game: str | None = None
    category: str | None = None
    sub_category: Any = Field(default=None, alias="subCategory")
    descriptions: OfferDescriptions | None = None
    images: list[Any] = Field(default_factory=list)
    post_payment_media: Any = Field(default=None, alias="postPaymentMedia")
    attributes: list[Any] = Field(default_factory=list)
    numeric_attributes: list[Any] = Field(default_factory=list, alias="numericAttributes")
    instant_delivery: bool | None = Field(default=None, alias="instantDelivery")
    auto_delivery: bool | None = Field(default=None, alias="autoDelivery")
    delivery_time: Any = Field(default=None, alias="deliveryTime")
    goods: Any = None


class OfferCreateResult(ApiModel):
    public_id: str = Field(alias="publicId")


# --- exchange rates --------------------------------------------------------


class ExchangeRate(ApiModel):
    course: Decimal
