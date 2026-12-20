from __future__ import annotations

from typing import Any
from urllib.parse import quote

from ..core.files import UploadFile
from .base import RawBase


def _q(value: str) -> str:
    return quote(str(value), safe="")


class RawChats(RawBase):
    async def list(self, body: dict) -> dict:
        return await self._seller("POST", "/v1/chats/list", json_body=body, bucket="chats.list")

    async def get(self, chat_id: str) -> Any:
        return await self._website("GET", f"/api/chats/{_q(chat_id)}", bucket="chats.get")

    async def messages(self, body: dict) -> dict:
        return await self._seller(
            "POST", "/v1/messages/list", json_body=body, bucket="messages.list"
        )

    async def send(self, body: dict) -> dict:
        return await self._seller(
            "POST", "/v1/messages/send", json_body=body, bucket="messages.send"
        )

    async def send_image(
        self,
        chat_id: str,
        upload: UploadFile,
        *,
        reply_to_message_id: str | None = None,
    ) -> dict:
        params = {"chatId": chat_id, "replyToMessageId": reply_to_message_id}
        return await self._seller(
            "POST",
            "/v1/messages/send-with-image",
            params=params,
            files={"file": upload.field()},
            bucket="messages.image",
        )

    async def read(self, chat_id: str) -> Any:
        return await self._seller("POST", "/v1/chats/read", json_body={"chatId": chat_id})

    async def send_typing(self, chat_id: str, is_typing: bool) -> Any:
        return await self._seller(
            "POST",
            "/v1/chats/send-typing",
            json_body={"chatId": chat_id, "isTyping": is_typing},
        )

    async def viewed_offer(self, buyer_public_id: str) -> dict:
        return await self._seller(
            "POST",
            "/v1/chats/viewed-offer",
            json_body={"buyerPublicId": buyer_public_id},
        )
