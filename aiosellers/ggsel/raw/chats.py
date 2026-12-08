from __future__ import annotations

from typing import Any

from .base import RawBase


class RawChats(RawBase):
    """V1 debates: chat list, messages, sending."""

    async def list(self, *, params: dict[str, Any], locale: str | None = None) -> dict:
        return await self._v1(
            "GET", "/api_sellers/api/debates/v2/chats", params=params, locale=locale
        )

    async def messages(self, *, params: dict[str, Any], locale: str | None = None) -> Any:
        return await self._v1("GET", "/api_sellers/api/debates/v2", params=params, locale=locale)

    async def send(
        self,
        chat_id: int,
        *,
        message: str | None = None,
        image: str | None = None,
        locale: str | None = None,
    ) -> dict:
        body: dict[str, Any] = {}
        if message is not None:
            body["message"] = message
        if image is not None:
            body["image"] = image
        return await self._v1(
            "POST",
            "/api_sellers/api/debates/v2",
            params={"id_i": int(chat_id)},
            json_body=body,
            locale=locale,
        )
