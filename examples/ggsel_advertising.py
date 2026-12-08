"""Advertising bids: what a placement costs and how to buy it.

uv run python examples/ggsel_advertising.py
"""

import asyncio

from aiosellers.ggsel import GGSel
from aiosellers.ggsel.schemas import BidCalculationPeriod


async def main() -> None:
    async with GGSel() as client:
        offer_ids = [offer.id async for offer in client.offers.iter(status="active")]
        if not offer_ids:
            print("no active offers")
            return

        cost = await client.advertising.calculate_costs(
            source=client.advertising.product_source(offer_ids[:5]),
            date_from="2026-01-01",
            date_to="2026-01-07",
            daily_total=50.0,
        )
        print(cost.currency, cost.days, cost.daily_total, cost.period_total)

        bids = await client.advertising.bids(page=1, limit=20)
        for bid in bids.data:
            print(bid.offer_id, bid.sum, bid.date, bid.is_own)

        created = await client.advertising.create_bids(
            offer_ids=offer_ids[:1],
            sum=50.0,
            period=BidCalculationPeriod(date_from="2026-01-01", date_to="2026-01-07"),
        )
        print("created", created)


if __name__ == "__main__":
    asyncio.run(main())
