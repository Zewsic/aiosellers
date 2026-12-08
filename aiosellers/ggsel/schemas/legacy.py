"""V1 seller API objects: balance, receipts, orders, chats, reviews, goods."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from .basic import ApiModel
from .enums import FeedbackTypes


class LoginToken(ApiModel):
    """`POST /api_sellers/api/apilogin`."""

    retval: int | None = None
    desc: str | None = None
    token: str | None = None
    seller_id: int | None = None
    valid_thru: str | None = None


class Balance(ApiModel):
    """WMT amounts of the seller account."""

    amount_t_lock: float | None = None
    amount_t_free: float | None = None
    amount_t_plus: float | None = None


class ReceiptOperation(ApiModel):
    id: int | None = None
    type: str | None = None
    datetime: str | None = None
    percent: int | None = None
    price: float | None = None
    currency: str | None = None
    on_account: float | None = None


class ReceiptProductName(ApiModel):
    locale: str | None = None
    value: str | None = None


class ReceiptProduct(ApiModel):
    id: int | None = None
    name: list[ReceiptProductName] = Field(default_factory=list)
    deleted: bool | None = None


class Receipt(ApiModel):
    account_operation_id: int | None = None
    operation: ReceiptOperation | None = None
    owner_id: int | None = None
    product: ReceiptProduct | None = None
    code_check_datetime: str | None = None
    date_free: str | None = None
    free_description: str | None = None
    response: str | None = None


class ReceiptsPage(ApiModel):
    page: int | None = None
    count: int | None = None
    has_next_page: bool | None = None
    has_previous_page: bool | None = None
    total_count: int | None = None
    total_pages: int | None = None
    items: list[Receipt] = Field(default_factory=list)


class SaleProduct(ApiModel):
    id: int | None = None
    name: str | None = None
    price_rub: float | None = None
    price_usd: float | None = None
    price_eur: float | None = None
    price_uah: float | None = None


class Sale(ApiModel):
    invoice_id: int | None = None
    date: str | None = None
    product: SaleProduct | None = None


class Feedback(ApiModel):
    deleted: bool | None = None
    feedback: str | None = None
    feedback_type: FeedbackTypes | None = None
    comment: str | None = None


class UniqueCodeState(ApiModel):
    state: int | None = None
    date_check: str | None = None
    date_delivery: str | None = None
    date_confirmed: str | None = None
    date_refuted: str | None = None


class InvoiceOption(ApiModel):
    id: int | None = None
    name: str | None = None
    user_data: str | None = None
    user_data_id: int | None = None


class BuyerInfo(ApiModel):
    payment_method: str | None = None
    account: str | None = None
    email: str | None = None
    phone: str | None = None
    skype: str | None = None
    whatsapp: str | None = None
    ip_address: str | None = None
    payment_aggregator: str | None = None


class Invoice(ApiModel):
    """`GET /api/purchase/info/{invoice_id}` content."""

    item_id: int | None = None
    content_id: int | None = None
    cart_uid: str | None = None
    name: str | None = None
    amount: float | None = None
    currency_type: str | None = None
    invoice_state: int | None = None
    purchase_date: str | None = None
    date_pay: str | None = None
    agent_id: int | None = None
    agent_percent: float | None = None
    agent_fee: float | None = None
    query_string: str | None = None
    unit_goods: str | None = None
    cnt_goods: str | None = None
    promo_code: str | None = None
    bonus_code: str | None = None
    feedback: Feedback | None = None
    unique_code_state: UniqueCodeState | None = None
    options: list[InvoiceOption] = Field(default_factory=list)
    buyer_info: BuyerInfo | None = None
    owner: int | None = None
    day_lock: int = 0
    lock_state: str | None = None
    profit: float | None = None
    external_order_id: str | None = None


class UniqueCodeOption(ApiModel):
    id: int | None = None
    name: str | None = None
    value: str | None = None
    variant_id: int | None = None


class UniqueCodeCheck(ApiModel):
    """`GET /api/purchases/unique-code/{unique_code}`."""

    retval: int | None = None
    retdesc: str | None = None
    inv: int | None = None
    id_goods: int | None = None
    amount: float | None = None
    type_curr: str | None = None
    amount_usd: float | None = None
    profit: float | None = None
    date_pay: str | None = None
    email: str | None = None
    name_invoice: str | None = None
    lang: str | None = None
    agent_id: int | None = None
    agent_percent: str | None = None
    query_string: str | None = None
    unit_goods: str | None = None
    cnt_goods: str | None = None
    promo_code: str | None = None
    bonus_code: str | None = None
    cart_uid: str | None = None
    unique_code_state: UniqueCodeState | None = None
    options: list[UniqueCodeOption] = Field(default_factory=list)


class Chat(ApiModel):
    id_i: int | None = None
    email: str | None = None
    product: int | None = None
    last_message: str | None = None
    cnt_msg: int | None = None
    cnt_new: int | None = None


class ChatMessage(ApiModel):
    id: int | None = None
    message: str | None = None
    buyer: int | None = None
    seller: int | None = None
    deleted: int | None = None
    date_written: str | None = None
    date_seen: str | None = None
    is_file: int | None = None
    filename: str | None = None
    url: str | None = None
    is_img: int | None = None
    preview: str | None = None

    @property
    def from_buyer(self) -> bool:
        return bool(self.buyer)


class Review(ApiModel):
    id: int | None = None
    info: str | None = None
    good: int | None = None
    type: str | None = None
    date: str | None = None
    invoice_id: float | None = None
    name: str | None = None
    comment: str | None = None
    owner_id: int | None = None


class SaleInfo(ApiModel):
    common_base_price: float | None = None
    common_price_usd: float | None = None
    common_price_eur: float | None = None
    common_price_rur: float | None = None
    sale_end: str | None = None
    sale_percent: str | None = None


class LegacyGoods(ApiModel):
    """One row of V1 goods lists."""

    id_goods: int | None = None
    name_goods: str | None = None
    info_goods: str | None = None
    price: str | None = None
    currency: str | None = None
    add_info: str | None = None
    cnt_sell: int | None = None
    cnt_return: int | None = None
    cnt_goodresponses: int | None = None
    cnt_badresponses: int | None = None
    price_usd: float | None = None
    price_eur: float | None = None
    price_uah: float | None = None
    price_rur: float | None = None
    in_stock: int | None = None
    num_in_stock: int | None = None
    visible: int | None = None
    commiss_agent: str | None = None
    has_discount: bool | None = None
    num_options: int | None = None
    sale_info: SaleInfo | None = None


class LegacyGoodsPage(ApiModel):
    page: int | None = None
    count: int | None = None
    has_next_page: bool | None = None
    has_previous_page: bool | None = None
    total_count: int | None = None
    total_pages: int | None = None
    rows: list[LegacyGoods] = Field(default_factory=list)


class LegacySellerGoods(LegacyGoodsPage):
    id_seller: int | None = None
    name_seller: str | None = None
    cnt_goods: int | None = None
    pages: int | None = None
    order_col: str | None = None
    order_dir: str | None = None


class PriceBucket(ApiModel):
    RUB: float | None = None
    USD: float | None = None
    EUR: float | None = None


class LegacyPrices(ApiModel):
    initial: PriceBucket | None = None
    default: PriceBucket | None = None


class PaymentLimit(ApiModel):
    min: float | None = None
    max: float | None = None


class PaymentCurrency(ApiModel):
    currency: str | None = None
    code: str | None = None
    price: float | None = None
    limit: PaymentLimit | None = None


class PaymentMethod(ApiModel):
    name: str | None = None
    currencies: list[PaymentCurrency] = Field(default_factory=list)


class PricesUnit(ApiModel):
    unit_name: str | None = None
    unit_amount: float | None = None
    unit_amount_desc: str | None = None
    unit_currency: str | None = None
    unit_cnt: float | None = None
    unit_cnt_min: float | None = None
    unit_cnt_max: float | None = None
    unit_cnt_desc: str | None = None
    unit_fixed: bool | None = None
    unit_only_int: bool | None = None


class PreviewFile(ApiModel):
    url: str | None = None
    width: int | None = None
    height: int | None = None


class Breadcrumb(ApiModel):
    id: int | None = None
    name: str | None = None


class LegacyOptionVariant(ApiModel):
    value: int | None = None
    text: str | None = None
    default: int | None = None
    modify: str | None = None
    modify_type: str | None = None
    modify_value: str | None = None
    modify_value_default: str | None = None
    num_in_stock: int | None = None
    visible: int | None = None


class LegacyOption(ApiModel):
    name: int | None = None
    label: str | None = None
    type: str | None = None
    separate_content: int | None = None
    required: int | None = None
    modifier_visible: int | None = None
    hidden: int | None = None
    variants: list[LegacyOptionVariant] = Field(default_factory=list)


class LegacyStatistics(ApiModel):
    sales: int | None = None
    refunds: int | None = None
    good_reviews: int | None = None
    bad_reviews: int | None = None


class LegacySeller(ApiModel):
    id: int | None = None
    name: str | None = None


class LegacyProduct(ApiModel):
    """`GET /api/products/{product_id}/data`."""

    id: int | None = None
    id_prev: int | None = None
    id_next: int | None = None
    name: str | None = None
    price: float | None = None
    currency: str | None = None
    url: str | None = None
    info: str | None = None
    add_info: str | None = None
    release_date: str | None = None
    agency_fee: str | None = None
    agency_sum: str | None = None
    agency_id: int | None = None
    collection: str | None = None
    propertygood: int | None = None
    is_available: int | None = None
    show_rest: int | None = None
    num_in_stock: int | None = None
    num_in_lock: int | None = None
    prices: LegacyPrices | None = None
    payment_methods: list[PaymentMethod] = Field(default_factory=list)
    prices_unit: PricesUnit | None = None
    unique_code_verification: dict[str, Any] | None = None
    preview_imgs: list[PreviewFile] = Field(default_factory=list)
    preview_videos: list[PreviewFile] | None = None
    type: str | None = None
    text: str | None = None
    file: str | None = None
    category_id: int | None = None
    breadcrumbs: list[Breadcrumb] = Field(default_factory=list)
    discounts: list[Any] | None = None
    units: list[Any] | None = None
    present: dict[str, Any] | None = None
    gift_commiss: str | None = None
    options: list[LegacyOption] = Field(default_factory=list)
    options_check: int | None = None
    statistics: LegacyStatistics | None = None
    seller: LegacySeller | None = None
    sale_info: SaleInfo | None = None


class SearchSnippet(ApiModel):
    info: str | None = None
    name: str | None = None


class SearchProduct(ApiModel):
    id: int | None = None
    name: str | None = None
    price: float | None = None
    snippets: SearchSnippet | None = None
    sale_info: SaleInfo | None = None


class SearchPages(ApiModel):
    name: int | None = None
    rows: int | None = None


class SearchResult(ApiModel):
    retval: int | None = None
    retdesc: str | None = None
    pages: SearchPages | None = None
    products: list[SearchProduct] = Field(default_factory=list)


class PriceVariantEdit(ApiModel):
    variant_id: int
    rate: float
    type: str

    def payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)


class PriceEdit(ApiModel):
    """One row of `POST /api/product/edit/prices`."""

    product_id: int
    price: float | None = None
    variants: list[PriceVariantEdit] | None = None

    def payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)
