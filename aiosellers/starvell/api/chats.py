from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..core.files import normalize_image
from ..schemas import (
    Chat,
    ChatMessage,
    ChatPage,
    MessagePage,
    MessageReceipt,
    ViewedOffer,
    ViewedOfferResult,
)
from ._common import compact, validate_response

if TYPE_CHECKING:
    from ..starvell import Starvell


class ChatMessagesAPI:
    """Seller API message history and sending."""

    def __init__(self, chats: ChatsAPI) -> None:
        self._chats = chats
        self._client = chats._client

    def _raw(self):
        return self._chats._raw()

    async def list(
        self,
        chat_id: str,
        *,
        limit: int = 50,
        before_id: str | None = None,
        after_id: str | None = None,
    ) -> MessagePage:
        """One page, newest first. ``before_id`` and ``after_id`` are exclusive."""
        if before_id is not None and after_id is not None:
            raise ValueError("before_id and after_id are mutually exclusive")
        body = compact(
            chatId=chat_id,
            limit=limit,
            beforeId=before_id,
            afterId=after_id,
        )
        payload = await self._raw().chats.messages(body)
        return validate_response(MessagePage, payload, "chats.messages.list")

    async def iter(
        self,
        chat_id: str,
        *,
        limit: int = 50,
        before_id: str | None = None,
    ):
        """Yield older pages via ``beforeId`` until the start of history."""
        cursor = before_id
        while True:
            page = await self.list(chat_id, limit=limit, before_id=cursor)
            for message in page.data:
                yield message
            if not page.has_more_before or not page.data:
                return
            next_cursor = page.data[-1].id
            if next_cursor == cursor:
                return
            cursor = next_cursor


class ChatsAPI:
    """Chats and messages."""

    def __init__(self, client: Starvell) -> None:
        self._client = client
        self.messages = ChatMessagesAPI(self)

    def _raw(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw

    async def list(self, *, limit: int = 50, offset: int = 0) -> list[Chat]:
        payload = await self._raw().chats.list({"limit": limit, "offset": offset})
        page = validate_response(ChatPage, payload, "chats.list")
        return page.data

    async def iter(self, *, limit: int = 50):
        offset = 0
        while True:
            payload = await self._raw().chats.list({"limit": limit, "offset": offset})
            page = validate_response(ChatPage, payload, "chats.list")
            for chat in page.data:
                yield chat
            if not page.has_more or not page.data:
                return
            offset += len(page.data)
            if offset > 1200:
                return

    async def get(self, chat_id: str) -> Chat:
        payload = await self._raw().chats.get(chat_id)
        return validate_response(Chat, payload, "chats.get")

    async def send_message(
        self,
        chat_id: str,
        *,
        text: str,
        reply_to_message_id: str | None = None,
        buttons: list[Any] | None = None,
    ) -> MessageReceipt:
        wire_buttons = None
        if buttons is not None:
            wire_buttons = [
                button.model_dump(by_alias=True, mode="json")
                if hasattr(button, "model_dump")
                else button
                for button in buttons
            ]
        body = compact(
            chatId=chat_id,
            content=text,
            replyToMessageId=reply_to_message_id,
            buttons=wire_buttons,
        )
        payload = await self._raw().chats.send(body)
        return validate_response(MessageReceipt, payload, "chats.send_message")

    async def send_image(
        self,
        chat_id: str,
        image: Any,
        *,
        reply_to_message_id: str | None = None,
    ) -> MessageReceipt:
        upload = normalize_image(image)
        payload = await self._raw().chats.send_image(
            chat_id, upload, reply_to_message_id=reply_to_message_id
        )
        return validate_response(MessageReceipt, payload, "chats.send_image")

    async def read(self, chat_id: str) -> None:
        await self._raw().chats.read(chat_id)

    async def send_typing(self, chat_id: str, *, is_typing: bool = True) -> None:
        await self._raw().chats.send_typing(chat_id, is_typing)

    async def viewed_offer(self, buyer_public_id: str) -> ViewedOffer | None:
        payload = await self._raw().chats.viewed_offer(buyer_public_id)
        result = validate_response(ViewedOfferResult, payload, "chats.viewed_offer")
        return result.offer


__all__ = ["ChatMessage", "ChatMessagesAPI", "ChatsAPI"]
