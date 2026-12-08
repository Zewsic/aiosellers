"""V1 goods: the shop list, one product card, and a bulk price change.

uv run python examples/ggsel_goods.py
"""

import asyncio

from aiosellers.ggsel import GGSel
from aiosellers.ggsel.schemas import PriceEdit


async def main() -> None:
    async with GGSel() as client:
        page = await client.goods.list(page=1, count=5)
        for row in page.rows:
            print(row.id_goods, row.name_goods, row.price, row.currency, row.num_in_stock)

        product = await client.goods.info(page.rows[0].id_goods)
        print(product.name, product.price, product.num_in_stock, product.url)

        task_id = await client.goods.update_prices([PriceEdit(product_id=product.id, price=249.0)])
        if task_id:
            task = await client.goods.task_status(task_id)
            print("task", task.task_id, task.status, task.success_count, task.error_count)


if __name__ == "__main__":
    asyncio.run(main())
