# All-In-One Sellers API

[![Python](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/release/python-3120/)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](https://www.apache.org/licenses/LICENSE-2.0)

Asynchronous Python wrapper for working with digital trading platforms. Implemented modules: **PlayerOK**, **FunPay**, **GGSel** and **Starvell**.

![Python](logo.png)


---

## Installation

```bash
pip install aiosellers
```

or via uv:

```bash
uv add aiosellers
```

**Requirements:** Python 3.12+

---

## Configuration

Token can be passed to the constructor or via environment variable:

```bash
export PLAYEROK_ACCESS_TOKEN="your_token_here"
export FUNPAY_GOLDEN_KEY="your_golden_key"
export GGSEL_API_KEY="your_seller_api_key"
export GGSEL_SELLER_ID="123456"
```

GGSel issues the api key on the seller admin page (`API` section). `seller_id` is only needed for V1 calls: the client signs a login request with the same key and caches the token.

---

## Quick Start: PlayerOK

```python
import asyncio
from aiosellers.playerok import Playerok

async def main():
    async with Playerok() as client:
        me = await client.account.me()
        profile = await client.account.profile()
        print(f"{me.username} | {me.email}")
        print(f"Rating: {profile.rating} ({profile.reviews_count} reviews)")
        print(f"Available: {profile.balance.available}")
        print(f"Pending: {profile.balance.pending_income}")

asyncio.run(main())
```

## Quick Start: FunPay

```python
import asyncio
from aiosellers.funpay import FunPay

async def main():
    async with FunPay() as client:
        me = await client.account.profile()
        balance = await client.finance.balance()
        print(f"{me.username} id={me.id}")
        print(f"RUB {balance.rub} | USD {balance.usd} | EUR {balance.eur}")

asyncio.run(main())
```

## Quick Start: GGSel

```python
import asyncio
from aiosellers.ggsel import GGSel
from aiosellers.ggsel.schemas import OfferBody

async def main():
    async with GGSel() as client:
        balance = await client.account.balance()
        print(f"free: {balance.amount_t_free} WMT")

        page = await client.offers.list(limit=10)
        for offer in page.data:
            print(offer.id, offer.status, offer.title_ru, offer.price)

        async for offer in client.offers.iter(status="active"):
            print("active", offer.id)

        created = await client.offers.create(
            OfferBody(title_ru="1000 гемов", price=199.0, category_id=1337)
        )
        await client.products.create(created.id, ["CODE-1", "CODE-2"])

asyncio.run(main())
```

## Quick Start: Starvell

Starvell has two credentials: the Seller API key (`stv_...`) and the website
`session` cookie. Seller methods accept only the key; website methods
(profile, chat lookup, offer inventory/uploads, catalogue) accept only the
cookie. The listener needs both.

```python
import asyncio
from aiosellers.starvell import Starvell, StarvellClientConfig

async def main():
    config = StarvellClientConfig(api_key="stv_...", session="session-cookie-value")
    async with Starvell(config) as client:
        me = await client.account.me()
        profile = await client.account.profile()
        balance = await client.account.balance()
        print(me.public_id, profile.user.username, balance.rub_balance)

        async for order in client.orders.iter(status="CREATED"):
            print(order.id, order.short_id, order.total_price)

        @client.on_new_order
        async def on_order(event):
            print("new order", event.order.id)

        await client.start_polling()

asyncio.run(main())
```

Website session methods require the cookie value only, not the full `Cookie`
header. The listener connects to Socket.IO and reconciles missed messages,
sales, reviews and balance through REST after reconnecting.

---

## Examples

Runnable samples are in [`examples/`](examples/).

| Script | What it does |
|:-------|:-------------|
| [`playerok_account.py`](examples/playerok_account.py) | Profile and balance |
| [`playerok_chats.py`](examples/playerok_chats.py) | Unread chats and latest messages |
| [`playerok_deals.py`](examples/playerok_deals.py) | Paid and sent deals |
| [`playerok_market.py`](examples/playerok_market.py) | Search items and average price |
| [`playerok_bot.py`](examples/playerok_bot.py) | Commands and deal events |
| [`transactions.py`](examples/transactions.py) | Pending transactions and cards |
| [`funpay_account.py`](examples/funpay_account.py) | Profile, balance, transactions |
| [`funpay_orders.py`](examples/funpay_orders.py) | Sales and an order card |
| [`funpay_chats.py`](examples/funpay_chats.py) | Chats and message history |
| [`funpay_lots.py`](examples/funpay_lots.py) | Your lots |
| [`funpay_bot.py`](examples/funpay_bot.py) | New order and a chat reply |
| [`funpay_reviews.py`](examples/funpay_reviews.py) | Reply to a new review |
| [`funpay_backtest.py`](examples/funpay_backtest.py) | Replay saved chat history |
| [`ggsel_offers.py`](examples/ggsel_offers.py) | Active offers with price and stock |
| [`ggsel_publish.py`](examples/ggsel_publish.py) | Create an offer, fill stock, pause it |
| [`ggsel_orders.py`](examples/ggsel_orders.py) | Last sales, invoice card, unique code |
| [`ggsel_chats.py`](examples/ggsel_chats.py) | Unread chats, history, a reply |
| [`ggsel_goods.py`](examples/ggsel_goods.py) | V1 goods list, product card, bulk price |
| [`ggsel_advertising.py`](examples/ggsel_advertising.py) | Bid cost, current bids, a new bid |

```bash
uv run python examples/playerok_account.py
uv run python examples/funpay_account.py
uv run python examples/ggsel_offers.py
```

---

## Development Status: PlayerOK

| Module                 | Raw API | High-level |
|:-----------------------|:-------:|:----------:|
| **Account**            |    ✅    |     ✅      |
| **Games / Categories** |    ✅    |     ✅      |
| **Items**              |    ✅    |     ✅      |
| **Deals**              |    ✅    |     ✅      |
| **Chats**              |    ✅    |     ✅      |
| **Transactions**       |    ✅    |     ✅      |
| **Event Feed**         |    ✅    |     ✅      |

---

## Development Status: GGSel

Two API versions live behind one client. V2 covers the catalogue; V1 keeps
the account, orders, chats, reviews and the legacy goods endpoints.

| Area | Endpoints | Client |
|:-----|:---------:|:-------|
| **Offers** (`v2/offers`) | list, get, create, patch, batch activate/pause/delete | `client.offers` |
| **Products** (`v2/offers/{id}/products`, `.../splitted_products`) | list, create, archive, splitted stock | `client.products` |
| **Options** (`v2/offers/{id}/options`) | list, view, create many, archive, visibility, variants | `client.options` |
| **Categories** (`v2/categories`, `api/categories`) | list, search, V1 tree | `client.categories` |
| **Advertising** (`v2/advertising`) | bid costs, bids, bid templates | `client.advertising` |
| **Async jobs** (`v2/async_job_results`) | get, wait, follow a batch answer | `client.jobs` |
| **Account** (`api/sellers/account`) | login, balance, receipts | `client.account` |
| **Orders** (`api/seller-last-sales`, `api/purchase/info`, `api/purchases/unique-code`) | last sales, invoice, unique code | `client.orders` |
| **Chats** (`api/debates/v2`) | chats, history, send text or image | `client.chats` |
| **Reviews** (`api/reviews`) | list, totals | `client.reviews` |
| **Goods** (`api/products`, `api/seller-goods`, `api/product/edit`) | list, card, seller goods, bulk prices, search | `client.goods` |

Every list answer is a `Page` with `data` and `pagination`; `has_next_page`
drives the `iter*` helpers. Batch calls return a `job_id`; `client.jobs.wait`
polls it to `completed` or `failed`.

Errors: `UnauthorizedError` (401/403), `RateLimitedError` (429, retried),
`ApiError` with `code`/`entity` (V2 `errors` list), `RequestFailedError`
(V1 `retval`/`retdesc` and transport failures).

---

## Acknowledgments

Based on ideas from [PlayerokAPI](https://github.com/alleexxeeyy/PlayerokAPI/), [FunPayAPI](https://github.com/LIMBODS/FunPayAPI), [FunPayCardinal](https://github.com/sidor0912/FunPayCardinal), and [fpx](https://github.com/funpayx/fpx).

---

<p align="center">
  <i>Built by developers for developers.</i>
</p>
