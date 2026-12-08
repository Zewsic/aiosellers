"""List GGSel offers with their price and stock. Read-only.

uv run python examples/ggsel_offers.py
"""

import asyncio

from aiosellers.ggsel import GGSel


async def main() -> None:
    async with GGSel() as client:
        async for offer in client.offers.iter(status="active"):
            print(
                offer.id,
                offer.status,
                offer.title_ru,
                offer.price,
                offer.currency,
                offer.quantity if not offer.is_unlimited_quantity else "unlimited",
            )


if __name__ == "__main__":
    asyncio.run(main())
