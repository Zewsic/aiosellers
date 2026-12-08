from __future__ import annotations

from typing import TYPE_CHECKING

from ..schemas import Chat, ChatMessage

if TYPE_CHECKING:
    from ..ggsel import GGSel


class ChatsAPI:
    """V1 debates: chat list, history, sending."""

    def __init__(self, client: GGSel) -> None:
        self._client = client

    def _require(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw.chats

    async def list(
        self,
        *,
        filter_new: int | None = None,
        email: str | None = None,
        id_ds: str | None = None,
        pagesize: int | None = None,
        page: int | None = None,
        locale: str | None = None,
    ) -> list[Chat]:
        payload = await self._require().list(
            params={
                "filter_new": filter_new,
                "email": email,
                "id_ds": id_ds,
                "pagesize": pagesize,
                "page": page,
            },
            locale=locale,
        )
        return [Chat.model_validate(item) for item in payload.get("items") or []]

    async def messages(
        self,
        chat_id: int,
        *,
        id_from: int | None = None,
        id_to: int | None = None,
        newer: int | None = None,
        count: int | None = None,
        locale: str | None = None,
    ) -> list[ChatMessage]:
        payload = await self._require().messages(
            params={
                "id_i": int(chat_id),
                "id_from": id_from,
                "id_to": id_to,
                "newer": newer,
                "count": count,
            },
            locale=locale,
        )
        rows = payload if isinstance(payload, list) else payload.get("items") or []
        return [ChatMessage.model_validate(item) for item in rows]

    async def send(
        self,
        chat_id: int,
        *,
        message: str | None = None,
        image: str | None = None,
        locale: str | None = None,
    ) -> dict:
        """Send text and/or a base64 data URI image to the buyer."""
        return await self._require().send(chat_id, message=message, image=image, locale=locale)
