from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal


@dataclass
class GGSelConfig:
    api_key: str
    seller_id: int | None
    locale: Literal["ru", "en"]
    request_timeout: float
    base_url: str
    max_retries: int

    @property
    def lang(self) -> str:
        """V1 `lang` header value."""
        return "en-US" if self.locale == "en" else "ru-RU"

    @classmethod
    def from_client(cls, config) -> GGSelConfig:
        key = (config.api_key or os.getenv("GGSEL_API_KEY") or "").strip()
        if not key:
            raise RuntimeError(
                "Please provide a ggsel api_key or fill GGSEL_API_KEY environment variable."
            )
        seller_id = config.seller_id
        if seller_id is None:
            raw = (os.getenv("GGSEL_SELLER_ID") or "").strip()
            seller_id = int(raw) if raw.isdigit() else None
        locale = config.locale if config.locale in {"ru", "en"} else "ru"
        return cls(
            api_key=key,
            seller_id=seller_id,
            locale=locale,
            request_timeout=config.request_timeout,
            base_url=(config.base_url or "https://seller.ggsel.com/").rstrip("/") + "/",
            max_retries=max(0, int(config.max_retries)),
        )
