from __future__ import annotations

from enum import StrEnum


class OfferStatuses(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    ARCHIVED = "archived"


class OfferListStatuses(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    DRAFT = "draft"


class OfferSorts(StrEnum):
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"
    SALES_COUNT_ASC = "sales_count_asc"
    SALES_COUNT_DESC = "sales_count_desc"
    PRODUCTS_COUNT_ASC = "products_count_asc"
    PRODUCTS_COUNT_DESC = "products_count_desc"


class DeliveryTypes(StrEnum):
    AUTO = "auto"
    MANUAL = "manual"


class OptionTypes(StrEnum):
    TEXT = "text"
    MULTILINE_TEXT = "multiline_text"
    CHECK_BOX = "check_box"
    RADIO_BUTTON = "radio_button"


class OptionStatuses(StrEnum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    HIDDEN = "hidden"


class VisibilityStatuses(StrEnum):
    ACTIVE = "active"
    HIDDEN = "hidden"


class VariantDiscountTypes(StrEnum):
    FIXED = "fixed"
    PERCENT = "percent"


class VariantImpactTypes(StrEnum):
    INCREASE = "increase"
    DECREASE = "decrease"


class ProductStatuses(StrEnum):
    IN_STOCK = "in_stock"
    SOLD = "sold"
    ARCHIVED = "archived"


class ProductFilters(StrEnum):
    IN_STOCK = "in_stock"
    SOLD = "sold"


class NotificationTypes(StrEnum):
    EMAIL = "email"
    URL = "url"


class HttpMethods(StrEnum):
    GET = "GET"
    POST = "POST"


class JobStatuses(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class BidSources(StrEnum):
    PRODUCTS = "products"
    TEMPLATE_SUMMPAY = "template_summpay"


class Locales(StrEnum):
    RU = "ru"
    EN = "en"


class V1Locales(StrEnum):
    RU = "ru-RU"
    EN = "en-US"


class ReviewTypes(StrEnum):
    GOOD = "good"
    BAD = "bad"
    ALL = "all"


class ReceiptTypes(StrEnum):
    AGENT_ACCRUALS = "agent_accurals"
    PRODUCT_SALES = "product_sales"
    ADD_FUNDS = "add_funds"
    EXCHANGE_RESPONSE = "exchange_response"
    EXCHANGE_REQUEST = "exchange_request"
    REFUND = "refund"
    ADV_GOODS = "adv_goods"
    EXTERNAL_COMMISSIONS = "external_commissions"
    HARD_DISK_RENT = "hard_disk_rent"
    EXTRA_PARTNER_SPACE = "extra_partner_space"
    GIFT_CERTIFICATES = "gift_certificates"
    TRANSFER_TO_WALLET = "transfer_to_wallet"


class ReceiptCodeFilters(StrEnum):
    ONLY_WAITING_CODE_CHECK = "only_waiting_code_check"
    HIDE_WAITING_CODE_CHECK = "hide_waiting_code_check"


class PriceModifyTypes(StrEnum):
    PERCENT_PLUS = "percentplus"
    PERCENT_MINUS = "percentminus"
    PRICE_MINUS = "priceminus"
    PRICE_PLUS = "priceplus"


class LegacyCurrencies(StrEnum):
    USD = "USD"
    EUR = "EUR"
    RUB = "RUB"


class InvoiceStates(StrEnum):
    CREATED = "1"
    CANCELLED = "2"
    PAID = "3"
    COMPLETED = "4"
    REFUNDED = "5"


class FeedbackTypes(StrEnum):
    POSITIVE = "positive"
    NEGATIVE = "negative"


class LegacyTaskStatuses(StrEnum):
    PENDING = "1"
    DONE = "2"
    FAILED = "3"
