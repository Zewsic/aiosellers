"""Transport boundaries, current API routes, errors and money units."""

from __future__ import annotations

import json
import unittest
from decimal import Decimal
from urllib.parse import parse_qs, urlparse

from aiosellers.starvell import Starvell, StarvellClientConfig
from aiosellers.starvell.exceptions import (
    AccountBannedError,
    ApiKeyRequiredError,
    ApiValidationError,
    ConflictError,
    IpNotAllowedError,
    NotFoundError,
    RateLimitedError,
    ServerError,
    SessionRequiredError,
    UnauthorizedError,
)


class Response:
    def __init__(self, status: int, body: object = None, headers: dict | None = None) -> None:
        self.status_code = status
        self._body = body
        self.text = "" if body is None else json.dumps(body)
        self.headers = headers or {}

    def json(self):
        return self._body


class HTTP:
    def __init__(self) -> None:
        self.routes: dict[tuple[str, str, str], object] = {}
        self.calls: list[dict] = []

    def route(self, method: str, netloc: str, path: str, payload, status: int = 200) -> None:
        self.routes[(method.upper(), netloc, path)] = (
            payload if isinstance(payload, Response) else Response(status, payload)
        )

    def handler(self, method: str, netloc: str, path: str, fn) -> None:
        self.routes[(method.upper(), netloc, path)] = fn

    async def request(
        self, method, url, *, headers=None, json=None, data=None, files=None, **kwargs
    ):
        parsed = urlparse(url)
        query = {key: values[-1] for key, values in parse_qs(parsed.query).items()}
        call = {
            "method": method.upper(),
            "netloc": parsed.netloc,
            "path": parsed.path,
            "query": query,
            "headers": dict(headers or {}),
            "json": json,
            "files": files,
        }
        self.calls.append(call)
        route = self.routes.get((method.upper(), parsed.netloc, parsed.path))
        if callable(route):
            result = route(call)
            return result if isinstance(result, Response) else Response(200, result)
        if route is not None:
            return route
        return Response(200, {})


class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.http = HTTP()
        self.client = Starvell(StarvellClientConfig(api_key="stv_test", session="cookie-test"))
        await self.client.start(http=self.http)
        self.addAsyncCleanup(self.client.close)

    def last(self) -> dict:
        return self.http.calls[-1]

    async def test_seller_key_only_on_seller_origin(self):
        self.http.route(
            "GET", "api-seller.starvell.com", "/v1/me", {"publicId": "me", "username": "s"}
        )
        self.http.route(
            "POST",
            "api-seller.starvell.com",
            "/v1/chats/list",
            {"data": [], "hasMore": False},
        )
        await self.client.account.me()
        await self.client.chats.list()
        for call in self.http.calls:
            self.assertEqual(call["netloc"], "api-seller.starvell.com")
            self.assertEqual(call["headers"].get("X-Api-Key"), "stv_test")
            self.assertNotIn("Cookie", call["headers"])

    async def test_website_session_only_on_website_origin(self):
        self.http.route("GET", "starvell.com", "/api/profiles/me", {"user": {"publicId": "me"}})
        self.http.route("GET", "starvell.com", "/api/chats/c1", {"id": "c1", "participants": []})
        self.http.route("POST", "starvell.com", "/api/games/catalog", {"games": []})
        self.http.route(
            "GET", "starvell.com", "/api/offers/offer-1", {"publicId": "offer-1", "price": "10"}
        )
        await self.client.account.profile()
        await self.client.chats.get("c1")
        await self.client.categories.catalog()
        await self.client.offers.get("offer-1")
        for call in self.http.calls:
            self.assertEqual(call["netloc"], "starvell.com")
            self.assertEqual(call["headers"].get("Cookie"), "session=cookie-test")
            self.assertNotIn("X-Api-Key", call["headers"])

    async def test_empty_success_answers_are_none(self):
        self.http.route("POST", "api-seller.starvell.com", "/v1/chats/read", None)
        self.http.route("POST", "api-seller.starvell.com", "/v1/chats/send-typing", None)
        self.http.route("POST", "api-seller.starvell.com", "/v1/orders/mark-seller-completed", None)
        self.http.route("POST", "api-seller.starvell.com", "/v1/orders/refund", None)
        self.http.route("POST", "api-seller.starvell.com", "/v1/review-responses/delete", None)
        self.http.route("POST", "starvell.com", "/api/offers/offer-1/delete", None)
        self.http.route(
            "POST", "starvell.com", "/api/offers/offer-1/post-payment-media/delete", None
        )
        self.http.route("POST", "api-seller.starvell.com", "/v1/offers/partial-update", None)
        self.assertIsNone(await self.client.chats.read("c1"))
        self.assertIsNone(await self.client.chats.send_typing("c1"))
        self.assertIsNone(await self.client.orders.mark_seller_completed("o1"))
        self.assertIsNone(await self.client.orders.refund("o1"))
        self.assertIsNone(await self.client.reviews.responses.delete("r1"))
        self.assertIsNone(await self.client.offers.delete("offer-1"))
        self.assertIsNone(await self.client.offers.delete_post_payment_media("offer-1"))
        self.assertIsNone(await self.client.offers.partial_update("offer-1", {"isActive": False}))

    async def test_error_mapping_preserves_code_status_and_extra_fields(self):
        cases = [
            (401, "INVALID_API_KEY", UnauthorizedError),
            (403, "ACCOUNT_IS_BANNED", AccountBannedError),
            (400, "VALIDATION_FAILED", ApiValidationError),
            (404, "ORDER_NOT_FOUND", NotFoundError),
            (409, "ORDER_NOT_REFUNDABLE", ConflictError),
            (500, "INTERNAL_ERROR", ServerError),
        ]
        for status, code, expected in cases:
            self.http.route(
                "GET",
                "api-seller.starvell.com",
                "/v1/me",
                {"error": {"code": code, "message": "nope", "errorId": "err-1"}},
                status,
            )
            with self.assertRaises(expected) as caught:
                await self.client.account.me()
            self.assertEqual(caught.exception.status_code, status)
            self.assertEqual(caught.exception.code, code)
            self.assertEqual(caught.exception.error_id, "err-1")

    async def test_ip_allowlist_403_has_its_own_error(self):
        self.http.route(
            "GET",
            "api-seller.starvell.com",
            "/v1/me",
            {"error": {"code": "API_KEY_IP_NOT_ALLOWED", "message": "ip"}},
            403,
        )
        with self.assertRaises(IpNotAllowedError) as caught:
            await self.client.account.me()
        self.assertEqual(caught.exception.code, "API_KEY_IP_NOT_ALLOWED")

    async def test_rate_limit_preserves_retry_after(self):
        self.http.route(
            "GET",
            "api-seller.starvell.com",
            "/v1/me",
            {"error": {"code": "RATE_LIMITED", "message": "slow", "retryAfter": 7}},
            429,
        )
        with self.assertRaises(RateLimitedError) as caught:
            await self.client.account.me()
        self.assertEqual(caught.exception.retry_after, 7)
        self.assertEqual(caught.exception.code, "RATE_LIMITED")

    async def test_balance_and_order_money_are_kopecks_offer_price_is_decimal(self):
        self.http.route(
            "GET",
            "api-seller.starvell.com",
            "/v1/balance",
            {"rubBalance": 150000, "heldRubBalance": 30000, "withdrawableRubBalance": 120000},
        )
        self.http.route(
            "POST",
            "api-seller.starvell.com",
            "/v1/orders/list",
            {
                "data": [
                    {
                        "id": "o1",
                        "shortId": "482QZ2SV",
                        "status": "CREATED",
                        "basePrice": 10000,
                        "totalPrice": 11000,
                        "quantity": 2,
                        "offerDetails": {"x": 1},
                        "orderArgs": [],
                        "buyer": {"publicId": "b1", "username": "buyer"},
                        "createdAt": "2026-12-20T10:00:00Z",
                    }
                ],
                "hasMore": False,
            },
        )
        self.http.route(
            "GET", "starvell.com", "/api/offers/offer-1", {"publicId": "offer-1", "price": "199.95"}
        )
        balance = await self.client.account.balance()
        self.assertIsInstance(balance.rub_balance, int)
        self.assertEqual(balance.held_rub_balance, 30000)
        orders = await self.client.orders.list()
        self.assertIsInstance(orders[0].total_price, int)
        self.assertEqual(orders[0].total_price, 11000)
        self.assertEqual(orders[0].quantity, 2)
        offer = await self.client.offers.get("offer-1")
        self.assertEqual(offer.price, Decimal("199.95"))

    async def test_false_and_zero_survive_offer_updates_and_create(self):
        self.http.route("POST", "api-seller.starvell.com", "/v1/offers/partial-update", None)
        self.http.route("POST", "api-seller.starvell.com", "/v1/offers/update", None)
        self.http.route("POST", "starvell.com", "/api/offers/create", {"publicId": "new-1"})
        await self.client.offers.partial_update(
            "offer-1", {"isActive": False, "price": "0", "availability": 0}
        )
        self.assertEqual(
            self.last()["json"],
            {"isActive": False, "price": "0", "availability": 0, "offerId": "offer-1"},
        )
        await self.client.offers.update(
            "offer-1",
            {
                "price": "10",
                "isActive": False,
                "availability": 0,
                "numericAttributes": [{"id": "a", "numericValue": 0}],
            },
        )
        self.assertFalse(self.last()["json"]["isActive"])
        self.assertEqual(self.last()["json"]["availability"], 0)
        self.assertEqual(self.last()["json"]["numericAttributes"], [{"id": "a", "numericValue": 0}])
        public_id = await self.client.offers.create(
            {"price": "0", "isActive": False, "availability": 0}
        )
        self.assertEqual(public_id, "new-1")
        self.assertFalse(self.last()["json"]["isActive"])

    async def test_update_rejects_mismatched_offer_id(self):
        with self.assertRaises(ValueError):
            await self.client.offers.partial_update("offer-1", {"offerId": "other"})
        self.assertEqual(self.http.calls, [])

    async def test_mutually_exclusive_cursors_are_rejected_before_network(self):
        with self.assertRaises(ValueError):
            await self.client.chats.messages.list("c1", before_id="a", after_id="b")
        self.assertEqual(self.http.calls, [])

    async def test_messages_iter_walks_all_pages(self):
        def messages(call):
            body = call["json"]
            if body.get("beforeId") is None:
                return {
                    "data": [
                        {"id": f"m{number:03d}", "type": "DEFAULT", "content": "x"}
                        for number in range(60, 10, -1)
                    ],
                    "hasMoreBefore": True,
                    "hasMoreAfter": False,
                }
            self.assertEqual(body["beforeId"], "m011")
            return {
                "data": [
                    {"id": f"m{number:03d}", "type": "DEFAULT", "content": "old"}
                    for number in range(10, 0, -1)
                ],
                "hasMoreBefore": False,
                "hasMoreAfter": False,
            }

        self.http.handler("POST", "api-seller.starvell.com", "/v1/messages/list", messages)
        collected = [message async for message in self.client.chats.messages.iter("c1")]
        self.assertEqual(len(collected), 60)
        self.assertEqual(collected[0].id, "m060")
        self.assertEqual(collected[-1].id, "m001")
        self.assertEqual(len(self.http.calls), 2)

    async def test_order_detail_preserves_null_buyer_and_unknown_enum(self):
        self.http.route(
            "GET",
            "api-seller.starvell.com",
            "/v1/orders/o1",
            {
                "id": "o1",
                "status": "SOMETHING_NEW",
                "basePrice": 1,
                "totalPrice": 2,
                "quantity": 1,
                "refundType": "PARTIAL",
                "offerPublicId": None,
                "offerDetails": None,
                "orderArgs": [],
                "deliveredGoods": [],
                "buyer": None,
                "createdAt": "2026-12-20T10:00:00Z",
                "paidAt": None,
                "sellerCompletedAt": "2026-12-20T11:00:00Z",
                "completedAt": None,
                "refundedAt": None,
                "dispute": None,
                "refundRequest": None,
            },
        )
        order = await self.client.orders.get("o1")
        self.assertEqual(order.status, "SOMETHING_NEW")
        self.assertIsNone(order.buyer)
        self.assertEqual(order.refund_type, "PARTIAL")
        self.assertFalse(order.is_paid)
        self.assertTrue(order.is_seller_completed)
        self.assertFalse(order.is_buyer_completed)

    async def test_review_by_order_missing_review_is_none_but_missing_order_raises(self):
        self.http.route(
            "GET",
            "api-seller.starvell.com",
            "/v1/reviews/by-order/o1",
            {"error": {"code": "REVIEW_NOT_FOUND", "message": "none"}},
            404,
        )
        self.assertIsNone(await self.client.reviews.by_order("o1"))
        self.http.route(
            "GET",
            "api-seller.starvell.com",
            "/v1/reviews/by-order/o2",
            {"error": {"code": "ORDER_NOT_FOUND", "message": "none"}},
            404,
        )
        with self.assertRaises(NotFoundError):
            await self.client.reviews.by_order("o2")

    async def test_profile_normalizes_website_holded_balance(self):
        self.http.route(
            "GET",
            "starvell.com",
            "/api/profiles/me",
            {
                "user": {
                    "id": 1,
                    "publicId": "me",
                    "username": "seller",
                    "email": "seller@example.com",
                    "rating": 4.9,
                },
                "balance": {
                    "rubBalance": 100,
                    "holdedRubBalance": 20,
                    "withdrawableRubBalance": 50,
                },
                "isImitated": False,
            },
        )
        profile = await self.client.account.profile()
        self.assertEqual(profile.user.public_id, "me")
        self.assertEqual(profile.user.email, "seller@example.com")
        self.assertEqual(profile.balance.holded_rub_balance, 20)
        self.assertFalse(profile.is_imitated)

    async def test_bump_has_local_four_hour_cooldown(self):
        self.http.route("POST", "api-seller.starvell.com", "/v1/offers/bump", None)
        await self.client.offers.bump(7, [1, 2])
        with self.assertRaises(RateLimitedError) as caught:
            await self.client.offers.bump(7, [1, 2])
        self.assertEqual(caught.exception.code, "OFFERS_BUMP_COOLDOWN")
        self.assertGreater(caught.exception.retry_after, 0)
        self.assertEqual(len(self.http.calls), 1)

    async def test_mutations_are_not_retried(self):
        self.http.route(
            "POST",
            "api-seller.starvell.com",
            "/v1/orders/refund",
            {"error": {"code": "INTERNAL_ERROR", "message": "boom"}},
            500,
        )
        with self.assertRaises(ServerError):
            await self.client.orders.refund("o1")
        self.assertEqual(len(self.http.calls), 1)

    async def test_offer_media_endpoints_and_fields(self):
        self.http.route("POST", "starvell.com", "/api/offers/offer-1/images/upload", None)
        self.http.route("POST", "starvell.com", "/api/offers/offer-1/images/delete", None)
        self.http.route(
            "POST", "starvell.com", "/api/offers/offer-1/post-payment-media/upload", None
        )
        png = b"\x89PNG\r\n\x1a\n" + b"0" * 8
        await self.client.offers.upload_images("offer-1", [("a.png", png), ("b.png", png)])
        uploads = [call for call in self.http.calls if call["path"].endswith("/images/upload")]
        self.assertEqual(len(uploads), 2)
        self.assertEqual(uploads[0]["files"]["images"][0], "a.png")
        self.assertEqual(uploads[1]["files"]["images"][0], "b.png")
        self.assertEqual(uploads[0]["files"]["images"][2], "image/png")
        await self.client.offers.delete_images("offer-1", ["img-1", "img-2"])
        self.assertEqual(self.last()["json"], {"imagesToDelete": ["img-1", "img-2"]})
        await self.client.offers.upload_post_payment_media("offer-1", png)
        self.assertEqual(self.last()["path"], "/api/offers/offer-1/post-payment-media/upload")
        self.assertEqual(self.last()["files"]["file"][0], "file.png")

    async def test_order_mutations_use_body_order_id(self):
        self.http.route("POST", "api-seller.starvell.com", "/v1/orders/mark-seller-completed", None)
        self.http.route("POST", "api-seller.starvell.com", "/v1/orders/refund", None)
        await self.client.orders.mark_seller_completed("o1")
        self.assertEqual(self.last()["path"], "/v1/orders/mark-seller-completed")
        self.assertEqual(self.last()["json"], {"orderId": "o1"})
        await self.client.orders.refund("o1")
        self.assertEqual(self.last()["json"], {"orderId": "o1"})

    async def test_missing_credentials_are_checked_per_boundary(self):
        client = Starvell(StarvellClientConfig(session="only-session"))
        http = HTTP()
        await client.start(http=http)
        self.addAsyncCleanup(client.close)
        with self.assertRaises(ApiKeyRequiredError):
            await client.account.balance()
        self.assertEqual(http.calls, [])

        client = Starvell(StarvellClientConfig(api_key="stv_only"))
        http = HTTP()
        await client.start(http=http)
        self.addAsyncCleanup(client.close)
        with self.assertRaises(SessionRequiredError):
            await client.offers.get("offer-1")
        self.assertEqual(http.calls, [])

    async def test_exchange_rates_return_decimal(self):
        self.http.route(
            "GET",
            "api-seller.starvell.com",
            "/v1/exchange-rates/usdt-rub-payout",
            {"course": 92.55},
        )
        rate = await self.client.exchange_rates.usdt_rub_payout()
        self.assertEqual(rate.course, Decimal("92.55"))

    async def test_chats_viewed_offer_unwraps_and_can_be_null(self):
        offer = {
            "publicId": "offer-1",
            "type": "LOT",
            "game": "Roblox",
            "category": "Items",
            "subCategory": None,
            "briefDescription": "Sword",
            "availability": 3,
        }
        self.http.route(
            "POST", "api-seller.starvell.com", "/v1/chats/viewed-offer", {"offer": offer}
        )
        viewed = await self.client.chats.viewed_offer("b1")
        self.assertEqual(viewed.public_id, "offer-1")
        self.assertEqual(self.last()["json"], {"buyerPublicId": "b1"})
        self.http.route(
            "POST", "api-seller.starvell.com", "/v1/chats/viewed-offer", {"offer": None}
        )
        self.assertIsNone(await self.client.chats.viewed_offer("b1"))

    async def test_account_me_sets_public_me_id(self):
        self.http.route(
            "GET",
            "api-seller.starvell.com",
            "/v1/me",
            {"publicId": "0193a5f2-7c1e-7d4b-9a3f-2e6b8c1d4f70", "username": "s"},
        )
        await self.client.account.me()
        self.assertEqual(self.client.me_id, "0193a5f2-7c1e-7d4b-9a3f-2e6b8c1d4f70")

    async def test_offers_iter_my_paginates_with_category_and_query(self):
        def list_my(call):
            offset = call["json"]["offset"]
            if offset == 0:
                return [
                    {"publicId": "o1", "price": "10"},
                    {"publicId": "o2", "price": "20"},
                ]
            return [{"publicId": "o3", "price": "30"}]

        self.http.handler("POST", "starvell.com", "/api/offers/list-my", list_my)
        rows = [offer async for offer in self.client.offers.iter_my(7, limit=2, query="sword")]
        self.assertEqual([row.public_id for row in rows], ["o1", "o2", "o3"])
        self.assertEqual(
            self.http.calls[0]["json"], {"categoryId": 7, "limit": 2, "offset": 0, "query": "sword"}
        )
        self.assertEqual(
            self.http.calls[1]["json"], {"categoryId": 7, "limit": 2, "offset": 2, "query": "sword"}
        )

    async def test_catalog_is_typed(self):
        self.http.route(
            "POST",
            "starvell.com",
            "/api/games/catalog",
            {
                "games": [
                    {
                        "id": 1,
                        "name": "Roblox",
                        "slug": "roblox",
                        "categories": [{"id": 2, "name": "Items", "slug": "items"}],
                    }
                ]
            },
        )
        catalog = await self.client.categories.catalog()
        self.assertEqual(catalog.games[0].categories[0].id, 2)

    async def test_chat_send_and_image_receipts(self):
        receipt = {"id": "m1", "chatId": "c1", "createdAt": "2026-12-20T10:00:00Z"}
        self.http.route("POST", "api-seller.starvell.com", "/v1/messages/send", receipt)
        self.http.route("POST", "api-seller.starvell.com", "/v1/messages/send-with-image", receipt)
        result = await self.client.chats.send_message(
            "c1", text="hello", buttons=[{"text": "Go", "url": "https://x"}]
        )
        self.assertEqual(result.id, "m1")
        self.assertEqual(self.last()["json"]["content"], "hello")
        self.assertEqual(self.last()["json"]["buttons"], [{"text": "Go", "url": "https://x"}])
        jpeg = b"\xff\xd8\xff" + b"0" * 8
        image = await self.client.chats.send_image("c1", jpeg)
        self.assertEqual(image.chat_id, "c1")
        self.assertEqual(self.last()["query"], {"chatId": "c1"})
        self.assertEqual(self.last()["files"]["file"][0], "file.jpg")


if __name__ == "__main__":
    unittest.main()
