"""Resolved runtime configuration for Starvell."""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_SELLER_BASE_URL = "https://api-seller.starvell.com"
DEFAULT_WEBSITE_BASE_URL = "https://starvell.com"
DEFAULT_SOCKET_URL = "https://starvell.com:8443"
DEFAULT_USER_AGENT = "aiosellers/starvell"


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip()
    return text or None


@dataclass(frozen=True)
class StarvellConfig:
    """Normalized configuration shared by the transport and listener."""

    session: str | None
    api_key: str | None
    user_agent: str
    request_timeout: float
    proxy: str | None
    poll_interval: float
    seller_base_url: str = DEFAULT_SELLER_BASE_URL
    website_base_url: str = DEFAULT_WEBSITE_BASE_URL
    socket_url: str = DEFAULT_SOCKET_URL

    @property
    def cookie_header(self) -> str:
        """The only Cookie sent to starvell.com."""
        if self.session is None:
            raise ValueError("session is not configured")
        return f"session={self.session}"

    @classmethod
    def from_client(cls, config) -> StarvellConfig:
        return cls(
            session=_clean(config.session),
            api_key=_clean(config.api_key),
            user_agent=_clean(config.user_agent) or DEFAULT_USER_AGENT,
            request_timeout=float(config.request_timeout),
            proxy=_clean(config.proxy),
            poll_interval=float(config.poll_interval),
        )
