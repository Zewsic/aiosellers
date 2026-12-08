"""V1 orders: last sales, one invoice, unique code check.

V1 needs seller_id next to the api key: GGSEL_SELLER_ID or the constructor.

uv run python examples/ggsel_orders.py
"""

import asyncio

from aiosellers.ggsel import GGSel


async def main() -> None:
    async with GGSel() as client:
        for sale in await client.orders.last_sales(top=10):
            product = sale.product
            print(
                sale.invoice_id,
                sale.date,
                product.name if product else "",
                product.price_rub if product else "",
            )

        invoice_id = int(input("invoice id: "))
        invoice = await client.orders.info(invoice_id)
        if invoice is None:
            print("no such invoice")
            return
        print(invoice.name, invoice.invoice_state, invoice.profit, invoice.buyer_info.email)
        for option in invoice.options:
            print("  option", option.name, option.user_data)


if __name__ == "__main__":
    asyncio.run(main())
