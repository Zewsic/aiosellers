"""Client configuration for GGSel."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass
class GGSelClientConfig:
    """Configuration for the GGSel seller API.

    Attributes:
        api_key: Seller API key from the seller admin page. V2 sends it in the
            `Authorization` header; V1 signs a login request with it.
            Falls back to the GGSEL_API_KEY environment variable.
        seller_id: Seller ID. Only V1 needs it (login and `seller-goods`).
            Falls back to the GGSEL_SELLER_ID environment variable.
        locale: Answer language, `ru` or `en`.
        request_timeout: Request timeout in seconds.
        base_url: GGSel origin, with or without a trailing slash.
        max_retries: Extra attempts for network errors, 429 and 5xx.
    """

    api_key: str | None = None
    seller_id: int | None = None
    locale: Literal["ru", "en"] = "ru"
    request_timeout: float = 15.0
    base_url: str = "https://seller.ggsel.com/"
    max_retries: int = 2
