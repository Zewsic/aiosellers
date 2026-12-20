"""Client configuration for Starvell."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class StarvellClientConfig:
    """Configuration for the Starvell client.

    Attributes:
        session: Website ``session`` cookie value. Required for website methods,
            chat lookups, offers catalog/inventory and the Socket.IO listener.
        api_key: Seller API key (``stv_...``). Required for Seller API methods.
        user_agent: User-Agent header. None selects the SDK default.
        request_timeout: Request timeout in seconds.
        proxy: Proxy URL passed through to tls_requests when supported.
        poll_interval: Seconds between listener idle ticks.
    """

    session: str | None = None
    api_key: str | None = None
    user_agent: str | None = None
    request_timeout: float = 10.0
    proxy: str | None = None
    poll_interval: float = 6.0
