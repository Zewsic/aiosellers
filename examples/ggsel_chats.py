"""GGSel chats: unread list, history, one reply.

uv run python examples/ggsel_chats.py
"""

import asyncio

from aiosellers.ggsel import GGSel


async def main() -> None:
    async with GGSel() as client:
        chats = await client.chats.list(filter_new=1)
        for chat in chats:
            print(chat.id_i, chat.email, chat.cnt_new, chat.last_message)

        if not chats:
            return
        chat_id = chats[0].id_i
        for message in await client.chats.messages(chat_id, count=20):
            who = "buyer" if message.from_buyer else "seller"
            print(message.id, who, message.message)

        await client.chats.send(chat_id, message="Спасибо за заказ!")
        print("sent")


if __name__ == "__main__":
    asyncio.run(main())
