"""Create an offer, fill its stock and pause it when it runs out.

Reads GGSEL_API_KEY from the environment. The category id must exist for the
seller account; 1337 is only a placeholder.

uv run python examples/ggsel_publish.py
"""

import asyncio

from aiosellers.ggsel import GGSel, GGSelClientConfig
from aiosellers.ggsel.schemas import OfferBody

CATEGORY_ID = 1337


async def main() -> None:
    config = GGSelClientConfig(api_key=None, locale="ru")
    async with GGSel(config) as client:
        offer = await client.offers.create(
            OfferBody(
                title_ru="1000 гемов",
                title_en="1000 gems",
                description_ru="Выдача кодом в чате.",
                price=199.0,
                category_id=CATEGORY_ID,
                delivery="manual",
                min_quantity=1,
                max_quantity=10,
            )
        )
        print("offer", offer.id, offer.status)

        await client.products.create(offer.id, ["GEM-0001", "GEM-0002"])
        stock = await client.products.list(offer.id)
        print("in stock", len(stock.data))

        job = await client.offers.pause([offer.id])
        result = await client.jobs.wait(job.job_id or "", timeout=30)
        print("paused", result.status if result else "unknown")


if __name__ == "__main__":
    asyncio.run(main())
