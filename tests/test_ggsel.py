import asyncio
import unittest

from aiosellers.ggsel import GGSel, GGSelClientConfig
from aiosellers.ggsel.schemas import (
    BidCalculationPeriod,
    BidCalculationSource,
    BidItem,
    BidOffer,
    OfferBody,
    OptionBody,
    OptionVisibility,
    PriceEdit,
    PriceVariantEdit,
    VariantBody,
    VariantVisibility,
)

from .test_ggsel_transport import _HTTP

API_KEY = "secret-key"
SELLER_ID = 42


def _client(routes: dict | None = None) -> tuple[GGSel, _HTTP]:
    http = _HTTP(routes)
    client = GGSel(GGSelClientConfig(api_key=API_KEY, seller_id=SELLER_ID))
    asyncio.run(client.start(http=http))
    return client, http


def _run(client: GGSel, awaitable):
    del client
    return asyncio.run(awaitable)


class OffersTests(unittest.TestCase):
    def test_list_filters_and_pagination(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/v2/offers"): {
                    "data": [{"id": 5, "status": "active", "price": 100.0}],
                    "pagination": {"page": 1, "limit": 100, "has_next_page": True},
                }
            }
        )
        page = _run(client, client.offers.list(page=1, search="gems", status="active"))
        self.assertEqual(page.data[0].id, 5)
        self.assertTrue(page.has_next_page)
        self.assertEqual(http.last()["query"]["search"], "gems")
        self.assertEqual(http.last()["query"]["status"], "active")

    def test_iter_walks_every_page(self) -> None:
        http = _HTTP()
        http.route(
            "GET",
            "/api_sellers/v2/offers",
            {"data": [{"id": 1}], "pagination": {"has_next_page": True}},
        )
        client = GGSel(GGSelClientConfig(api_key=API_KEY))
        asyncio.run(client.start(http=http))

        async def collect():
            rows = []
            async for row in client.offers.iter(limit=1):
                rows.append(row.id)
                if len(rows) == 3:
                    break
            return rows

        self.assertEqual(asyncio.run(collect()), [1, 1, 1])
        self.assertEqual([call["query"]["page"] for call in http.calls], ["1", "2", "3"])

    def test_get_create_update(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/v2/offers/9"): {"data": {"id": 9, "title_ru": "Гемы"}},
                ("POST", "/api_sellers/v2/offers"): {"data": {"id": 10}},
                ("PATCH", "/api_sellers/v2/offers/10"): {"data": {"id": 10, "price": 50.0}},
            }
        )
        offer = _run(client, client.offers.get(9))
        self.assertEqual(offer.title_ru, "Гемы")
        created = _run(
            client,
            client.offers.create(OfferBody(title_ru="Гемы", price=50, category_id=3)),
        )
        self.assertEqual(created.id, 10)
        self.assertEqual(
            http.calls[-1]["json"], {"title_ru": "Гемы", "price": 50, "category_id": 3}
        )
        updated = _run(client, client.offers.update(10, {"price": 50}))
        self.assertEqual(updated.price, 50.0)

    def test_batch_actions(self) -> None:
        client, http = _client(
            {
                ("POST", "/api_sellers/v2/offers/batch_activate"): {
                    "success": True,
                    "job_id": "j-1",
                },
                ("POST", "/api_sellers/v2/offers/batch_pause"): {"success": True, "job_id": "j-2"},
                ("POST", "/api_sellers/v2/offers/batch_delete"): {"success": True, "job_id": "j-3"},
            }
        )
        self.assertEqual(_run(client, client.offers.activate([1, 2])).job_id, "j-1")
        self.assertEqual(_run(client, client.offers.pause([3])).job_id, "j-2")
        self.assertEqual(_run(client, client.offers.delete([4])).job_id, "j-3")
        self.assertEqual(http.calls[-1]["json"], {"offer_ids": [4]})


class ProductsTests(unittest.TestCase):
    def test_stock_list_create_archive(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/v2/offers/1/products"): {
                    "data": [{"id": 2, "value": "code", "status": "in_stock"}]
                },
                ("POST", "/api_sellers/v2/offers/1/products"): {"success": True},
                ("DELETE", "/api_sellers/v2/offers/1/products"): {
                    "success": True,
                    "job_id": "j-9",
                },
            }
        )
        page = _run(client, client.products.list(1, status="sold"))
        self.assertEqual(page.data[0].value, "code")
        self.assertEqual(http.last()["query"]["status"], "sold")
        _run(client, client.products.create(1, ["a", "b"]))
        self.assertEqual(http.last()["json"], {"products": [{"value": "a"}, {"value": "b"}]})
        job = _run(client, client.products.archive(1, product_ids=[2]))
        self.assertEqual(job.job_id, "j-9")
        self.assertEqual(http.last()["json"], {"delete_all": "false", "product_ids": [2]})

    def test_splitted_stock(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/v2/offers/1/variants/7/splitted_products"): {
                    "data": [{"id": 3, "value": "x"}]
                },
                ("POST", "/api_sellers/v2/offers/1/variants/7/splitted_products"): {
                    "success": True
                },
                ("DELETE", "/api_sellers/v2/offers/1/variants/7/splitted_products"): {
                    "success": True,
                    "job_id": "j-10",
                },
            }
        )
        page = _run(client, client.products.list_splitted(1, 7))
        self.assertEqual(page.data[0].id, 3)
        _run(client, client.products.create_splitted(1, 7, ["x"]))
        self.assertEqual(http.last()["json"], {"products": [{"value": "x"}]})
        job = _run(client, client.products.archive_splitted(1, 7, delete_all=True))
        self.assertEqual(job.job_id, "j-10")
        self.assertEqual(http.last()["json"], {"delete_all": "true"})


class OptionsTests(unittest.TestCase):
    def test_list_get_create_archive(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/v2/offers/1/options"): {
                    "data": [{"id": 4, "type": "radio_button", "title_ru": "Регион"}]
                },
                ("GET", "/api_sellers/v2/offers/1/options/4"): {
                    "data": {"id": 4, "variants": [{"id": 8, "price": 10.0}]}
                },
                ("POST", "/api_sellers/v2/offers/1/options"): {"data": [{"id": 5}]},
                ("DELETE", "/api_sellers/v2/offers/1/options"): {"success": True, "job_id": "j-4"},
            }
        )
        page = _run(client, client.options.list(1))
        self.assertEqual(page.data[0].title_ru, "Регион")
        option = _run(client, client.options.get(1, 4))
        self.assertEqual(option.variants[0].price, 10.0)
        created = _run(
            client,
            client.options.create_many(
                1, [OptionBody(type="text", title_ru="Ник", is_required=True)]
            ),
        )
        self.assertEqual(created[0].id, 5)
        self.assertEqual(http.calls[-1]["json"]["options"][0]["title_ru"], "Ник")
        job = _run(client, client.options.archive(1, option_ids=[4]))
        self.assertEqual(job.job_id, "j-4")
        self.assertEqual(http.last()["json"], {"delete_all": "false", "option_ids": [4]})

    def test_visibility_and_variants(self) -> None:
        client, http = _client(
            {
                ("PATCH", "/api_sellers/v2/offers/1/options/batch_visibility"): {
                    "data": [{"id": 4, "status": "hidden"}]
                },
                ("POST", "/api_sellers/v2/offers/1/options/4/variants"): {
                    "data": [{"id": 8, "price": 12.0}]
                },
                ("DELETE", "/api_sellers/v2/offers/1/options/4/variants"): {
                    "success": True,
                    "job_id": "j-5",
                },
                (
                    "PATCH",
                    "/api_sellers/v2/offers/1/options/4/variants/batch_visibility",
                ): {"data": [{"id": 8, "status": "active"}]},
            }
        )
        rows = _run(
            client,
            client.options.set_visibility(1, [OptionVisibility(id=4, status="hidden")]),
        )
        self.assertEqual(rows[0].status, "hidden")
        variants = _run(
            client,
            client.options.upsert_variants(1, 4, [VariantBody(title_ru="EU", price=12.0)]),
        )
        self.assertEqual(variants[0].price, 12.0)
        job = _run(client, client.options.archive_variants(1, 4, variant_ids=[8]))
        self.assertEqual(job.job_id, "j-5")
        self.assertEqual(http.calls[-1]["json"], {"delete_all": "false", "option_variant_ids": [8]})
        rows = _run(
            client,
            client.options.set_variant_visibility(1, 4, [VariantVisibility(id=8, status="active")]),
        )
        self.assertEqual(rows[0].id, 8)


class CategoriesTests(unittest.TestCase):
    def test_v2_list_and_search(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/v2/categories"): {"data": [{"id": 1, "title": "Игры"}]},
                ("GET", "/api_sellers/v2/categories/search"): {"data": [{"id": 2}]},
            }
        )
        page = _run(client, client.categories.list(parent_id=3))
        self.assertEqual(page.data[0].title, "Игры")
        self.assertEqual(http.last()["query"]["parent_id"], "3")
        found = _run(client, client.categories.search("gems"))
        self.assertEqual(found.data[0].id, 2)
        self.assertEqual(http.last()["query"]["q"], "gems")

    def test_v1_tree(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/api/categories"): {
                    "retval": 0,
                    "category": [{"id": 1, "name": "Игры", "sub": [{"id": 2, "name": "Steam"}]}],
                }
            }
        )
        rows = _run(client, client.categories.legacy())
        self.assertEqual(rows[0].sub[0].name, "Steam")
        self.assertEqual(http.last()["query"]["count"], "10")


class AdvertisingTests(unittest.TestCase):
    def test_bid_costs(self) -> None:
        client, http = _client(
            {
                ("POST", "/api_sellers/v2/advertising/bid_cost_calculations"): {
                    "data": {
                        "currency": "RUB",
                        "daily_total": "100",
                        "period_total": "700",
                        "days": 7,
                    }
                }
            }
        )
        cost = _run(
            client,
            client.advertising.calculate_costs(
                source=BidCalculationSource(type="products", items=[BidOffer(offer_id=5)]),
                date_from="2026-01-01",
                date_to="2026-01-07",
                daily_total=100.0,
            ),
        )
        self.assertEqual(cost.days, 7)
        self.assertEqual(http.last()["json"]["source"]["items"], [{"offer_id": 5}])

    def test_bids_and_creation(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/v2/advertising/bids"): {
                    "data": [
                        {
                            "offer_id": 5,
                            "sum": 10.0,
                            "date": "2026-01-01",
                            "is_own": True,
                            "seller": {"id": 1, "name": "me"},
                        }
                    ],
                    "pagination": {"page": 1},
                },
                ("POST", "/api_sellers/v2/advertising/bids"): {"success": True},
            }
        )
        page = _run(client, client.advertising.bids(category_id=3))
        self.assertTrue(page.data[0].is_own)
        self.assertEqual(page.data[0].seller.name, "me")
        ok = _run(
            client,
            client.advertising.create_bids(
                offer_ids=[5],
                sum=10.0,
                period=BidCalculationPeriod(date_from="2026-01-01", date_to="2026-01-07"),
            ),
        )
        self.assertTrue(ok)
        self.assertEqual(http.last()["json"]["sum"], 10.0)

    def test_templates_lifecycle(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/v2/advertising/templates"): {
                    "data": [{"id": 1, "name": "top", "status": "active", "items_count": 2}]
                },
                ("POST", "/api_sellers/v2/advertising/templates"): {
                    "data": {"id": 2, "name": "new", "status": "active", "items_count": 1}
                },
                ("GET", "/api_sellers/v2/advertising/templates/2"): {
                    "data": {
                        "id": 2,
                        "name": "new",
                        "status": "active",
                        "items_count": 1,
                        "items": [{"offer_id": 5, "bid": 9.0}],
                    }
                },
                ("PATCH", "/api_sellers/v2/advertising/templates/2"): {
                    "data": {"id": 2, "name": "renamed", "status": "active", "items_count": 1}
                },
                ("DELETE", "/api_sellers/v2/advertising/templates"): {"success": True},
                ("GET", "/api_sellers/v2/advertising/templates/2/items"): {
                    "data": [
                        {
                            "offer_id": 5,
                            "offer_title": "Гемы",
                            "offer_status": "active",
                            "bid": "9",
                            "kind": "saved",
                        }
                    ]
                },
                ("POST", "/api_sellers/v2/advertising/templates/2/items"): {
                    "data": {"added_offer_ids": [5], "skipped": []}
                },
                ("PUT", "/api_sellers/v2/advertising/templates/2/items"): {
                    "data": {"updated_offer_ids": [5], "errors_by_offer": []}
                },
                ("DELETE", "/api_sellers/v2/advertising/templates/2/items"): {
                    "data": {"removed_offer_ids": [5]}
                },
            }
        )
        page = _run(client, client.advertising.templates())
        self.assertEqual(page.data[0].items_count, 2)
        created = _run(
            client,
            client.advertising.create_template(name="new", items=[BidItem(offer_id=5, bid=9.0)]),
        )
        self.assertEqual(created.id, 2)
        detail = _run(client, client.advertising.template(2))
        self.assertEqual(detail.items[0].bid, 9.0)
        renamed = _run(client, client.advertising.rename_template(2, "renamed"))
        self.assertEqual(renamed.name, "renamed")
        self.assertTrue(_run(client, client.advertising.delete_templates([2])))
        items = _run(client, client.advertising.template_items(2, kind="saved"))
        self.assertEqual(items.data[0].offer_title, "Гемы")
        added = _run(client, client.advertising.add_template_offers(2, [5]))
        self.assertEqual(added.added_offer_ids, [5])
        updated = _run(
            client, client.advertising.update_template_bids(2, [BidItem(offer_id=5, bid=11.0)])
        )
        self.assertEqual(updated.updated_offer_ids, [5])
        self.assertEqual(http.last()["json"], {"items": [{"offer_id": 5, "bid": 11.0}]})
        removed = _run(client, client.advertising.remove_template_offers(2, [5]))
        self.assertEqual(removed.removed_offer_ids, [5])


class JobsTests(unittest.TestCase):
    def test_wait_polls_until_the_job_leaves_pending(self) -> None:
        from .test_ggsel_transport import _Response

        http = _HTTP()
        client = GGSel(GGSelClientConfig(api_key=API_KEY))
        asyncio.run(client.start(http=http))
        statuses = ["pending", "completed"]
        seen: list[str] = []

        async def request(method, url, **kwargs):
            del method, url, kwargs
            status = statuses[len(seen)]
            seen.append(status)
            return _Response(
                200,
                {"data": {"job_id": "j-1", "status": status, "results": {"done": 1}}},
            )

        http.request = request
        job = asyncio.run(client.jobs.wait("j-1", interval=0.0, timeout=5))
        self.assertEqual(job.status, "completed")
        self.assertEqual(job.results, {"done": 1})
        self.assertEqual(seen, ["pending", "completed"])

    def test_result_follows_job_id(self) -> None:
        client, _http = _client(
            {
                ("GET", "/api_sellers/v2/async_job_results/j-2"): {
                    "data": {"job_id": "j-2", "status": "failed", "results": {}}
                }
            }
        )
        job = _run(client, client.jobs.result({"success": True, "job_id": "j-2"}))
        self.assertEqual(job.status, "failed")


class AccountTests(unittest.TestCase):
    def test_balance_and_receipts(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/api/sellers/account/balance/info"): {
                    "retval": 0,
                    "content": {"amount_t_free": 100.0, "amount_t_lock": 5.0},
                },
                ("GET", "/api_sellers/api/sellers/account/receipts"): {
                    "retval": 0,
                    "content": {
                        "page": 1,
                        "count": 100,
                        "has_next_page": False,
                        "items": [
                            {
                                "account_operation_id": 1,
                                "operation": {"id": 2, "price": 10.0, "currency": "WMT"},
                                "product": {"id": 3, "name": [{"locale": "ru", "value": "Гемы"}]},
                            }
                        ],
                    },
                },
            }
        )
        balance = _run(client, client.account.balance())
        self.assertEqual(balance.amount_t_free, 100.0)
        receipts = _run(client, client.account.receipts(page=1, count=100))
        self.assertEqual(receipts.items[0].product.name[0].value, "Гемы")
        self.assertEqual(http.last()["query"]["token"], "v1-token")

    def test_login_reports_the_cached_token(self) -> None:
        client, http = _client()
        token = _run(client, client.login())
        self.assertEqual(token.token, "v1-token")
        self.assertEqual(token.seller_id, SELLER_ID)
        self.assertTrue(token.valid_thru.startswith("2999-"))
        self.assertEqual(http.calls[0]["path"], "/api_sellers/api/apilogin")


class OrdersTests(unittest.TestCase):
    def test_last_sales_info_and_unique_code(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/api/seller-last-sales"): {
                    "retval": 0,
                    "sales": [
                        {
                            "invoice_id": 11,
                            "date": "2026-01-01",
                            "product": {"id": 3, "name": "Гемы", "price_rub": 100.0},
                        }
                    ],
                },
                ("GET", "/api_sellers/api/purchase/info/11"): {
                    "retval": 0,
                    "content": {
                        "content_id": 11,
                        "invoice_state": 4,
                        "feedback": {"feedback": "ok", "feedback_type": "positive"},
                        "buyer_info": {"email": "a@b.c"},
                    },
                },
                ("GET", "/api_sellers/api/purchases/unique-code/CODE-1"): {
                    "retval": 0,
                    "inv": 11,
                    "id_goods": 3,
                    "unique_code_state": {"state": 1},
                },
            }
        )
        sales = _run(client, client.orders.last_sales(top=5))
        self.assertEqual(sales[0].product.name, "Гемы")
        invoice = _run(client, client.orders.info(11))
        self.assertEqual(invoice.invoice_state, 4)
        self.assertEqual(invoice.feedback.feedback_type, "positive")
        code = _run(client, client.orders.unique_code("CODE-1"))
        self.assertEqual(code.unique_code_state.state, 1)
        self.assertEqual(http.last()["query"]["token"], "v1-token")


class ChatsTests(unittest.TestCase):
    def test_list_messages_send(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/api/debates/v2/chats"): {
                    "retval": 0,
                    "cnt_pages": 1,
                    "items": [{"id_i": 5, "email": "a@b.c", "cnt_new": 2}],
                },
                ("GET", "/api_sellers/api/debates/v2"): [
                    {"id": 1, "message": "hi", "buyer": 1, "seller": 0}
                ],
                ("POST", "/api_sellers/api/debates/v2"): {"retval": 0},
            }
        )
        chats = _run(client, client.chats.list(filter_new=1))
        self.assertEqual(chats[0].cnt_new, 2)
        messages = _run(client, client.chats.messages(5, count=10))
        self.assertTrue(messages[0].from_buyer)
        self.assertEqual(http.last()["query"]["id_i"], "5")
        _run(client, client.chats.send(5, message="готово"))
        self.assertEqual(http.last()["query"]["id_i"], "5")
        self.assertEqual(http.last()["json"], {"message": "готово"})


class ReviewsTests(unittest.TestCase):
    def test_list_and_totals(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/api/reviews"): {
                    "retval": 0,
                    "totalPages": 2,
                    "totalItems": 20,
                    "totalGood": 18,
                    "totalBad": 2,
                    "reviews": [{"id": 1, "info": "быстро", "type": "good"}],
                }
            }
        )
        rows = _run(client, client.reviews.list(type="good"))
        self.assertEqual(rows[0].info, "быстро")
        self.assertEqual(http.last()["query"]["type"], "good")
        totals = _run(client, client.reviews.totals())
        self.assertEqual(totals["total_good"], 18)


class GoodsTests(unittest.TestCase):
    def test_list_info_seller_goods(self) -> None:
        client, http = _client(
            {
                ("GET", "/api_sellers/api/products/list"): {
                    "retval": 0,
                    "rows": [{"id_goods": 1, "name_goods": "Гемы", "price": "100"}],
                    "has_next_page": False,
                },
                ("GET", "/api_sellers/api/products/1/data"): {
                    "retval": 0,
                    "product": {
                        "id": 1,
                        "name": "Гемы",
                        "options": [{"name": 2, "label": "Регион"}],
                    },
                },
                ("POST", "/api_sellers/api/seller-goods"): {
                    "retval": 0,
                    "pages": 1,
                    "rows": [{"id_goods": 1}],
                },
            }
        )
        page = _run(client, client.goods.list(ids="1,2", count=2))
        self.assertEqual(page.rows[0].name_goods, "Гемы")
        self.assertEqual(http.last()["query"]["ids"], "1,2")
        product = _run(client, client.goods.info(1))
        self.assertEqual(product.options[0].label, "Регион")
        goods = _run(client, client.goods.seller_goods(currency="RUB", show_hidden=True))
        self.assertEqual(goods.rows[0].id_goods, 1)
        self.assertEqual(http.last()["json"]["show_hidden"], 1)

    def test_bulk_prices_and_task(self) -> None:
        client, http = _client(
            {
                ("POST", "/api_sellers/api/product/edit/prices"): {"taskId": "t-1"},
                ("GET", "/api_sellers/api/product/edit/UpdateProductsTaskStatus"): {
                    "TaskId": "t-1",
                    "Status": 2,
                    "SuccessCount": 1,
                    "ErrorCount": 0,
                    "TotalCount": 1,
                    "ErrorsDescriptions": [],
                },
            }
        )
        task_id = _run(
            client,
            client.goods.update_prices(
                [
                    PriceEdit(
                        product_id=1,
                        variants=[PriceVariantEdit(variant_id=2, rate=5, type="percentplus")],
                    )
                ]
            ),
        )
        self.assertEqual(task_id, "t-1")
        self.assertEqual(
            http.last()["json"],
            [{"product_id": 1, "variants": [{"variant_id": 2, "rate": 5, "type": "percentplus"}]}],
        )
        task = _run(client, client.goods.task_status("t-1"))
        self.assertEqual(task.status, 2)
        self.assertEqual(task.success_count, 1)
        self.assertEqual(http.last()["query"]["taskId"], "t-1")

    def test_search(self) -> None:
        client, http = _client(
            {
                ("POST", "/api_sellers/xml/shop_search.asp"): {
                    "retval": 0,
                    "pages": {"name": 1, "rows": 10},
                    "products": [{"id": 1, "name": "Гемы", "price": 100.0}],
                }
            }
        )
        result = _run(client, client.goods.search(query={"search": "gems"}))
        self.assertEqual(result.products[0].name, "Гемы")
        self.assertEqual(http.last()["query"]["search"], "gems")


if __name__ == "__main__":
    unittest.main()
