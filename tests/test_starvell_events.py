"""Event transitions, listener dedup, reconnect and attachment hydration."""

from __future__ import annotations

import json
import unittest
from urllib.parse import parse_qs, urlparse

from aiosellers.starvell import Starvell, StarvellClientConfig
from aiosellers.starvell.events import (
    NewMessageEvent,
    NewOrderEvent,
    NewReviewEvent,
    OrderClosedEvent,
    OrderRefundedEvent,
    OrderSellerCompletedEvent,
    OrderStatusChangedEvent,
    ReviewChangedEvent,
    ReviewDeletedEvent,
)
from aiosellers.starvell.listener import EventListener
from aiosellers.starvell.schemas import ChatMessage, OrderDetail, Review


class Response:
    def __init__(self, status: int, body: object = None) -> None:
        self.status_code = status
        self._body = body
        self.text = "" if body is None else json.dumps(body)
        self.headers = {}

    def json(self):
        return self._body


class HTTP:
    def __init__(self) -> None:
        self.routes: dict[tuple[str, str, str], object] = {}
        self.calls: list[dict] = []

    def route(self, method: str, netloc: str, path: str, payload) -> None:
        self.routes[(method.upper(), netloc, path)] = (
            payload if isinstance(payload, Response) else Response(200, payload)
        )

    def handler(self, method: str, netloc: str, path: str, fn) -> None:
        self.routes[(method.upper(), netloc, path)] = fn

    async def request(
        self, method, url, *, headers=None, json=None, data=None, files=None, **kwargs
    ):
        parsed = urlparse(url)
        call = {
            "method": method.upper(),
            "netloc": parsed.netloc,
            "path": parsed.path,
            "query": {key: values[-1] for key, values in parse_qs(parsed.query).items()},
            "headers": dict(headers or {}),
            "json": json,
        }
        self.calls.append(call)
        route = self.routes.get((method.upper(), parsed.netloc, parsed.path))
        if callable(route):
            result = route(call)
            return result if isinstance(result, Response) else Response(200, result)
        if route is not None:
            return route
        return Response(200, {})


class FakeSocket:
    def __init__(self) -> None:
        self.emits: list[tuple] = []
        self.handlers: dict[tuple[str, str], object] = {}

    def on(self, event, handler, namespace=None):
        self.handlers[(namespace, event)] = handler

    def emit(self, event, data=None, namespace=None):
        self.emits.append((event, data, namespace))


def make_order(**overrides) -> OrderDetail:
    payload = {
        "id": "o1",
        "shortId": "482QZ2SV",
        "status": "CREATED",
        "basePrice": 10000,
        "totalPrice": 11000,
        "quantity": 1,
        "offerPublicId": "offer-1",
        "offerDetails": {"briefDescription": "item"},
        "orderArgs": [{"id": "a", "nameRu": "Ник", "value": "Dragon"}],
        "deliveredGoods": [],
        "buyer": {"publicId": "b1", "username": "buyer"},
        "createdAt": "2026-12-20T10:00:00Z",
        "paidAt": "2026-12-20T10:01:00Z",
        "sellerCompletedAt": None,
        "completedAt": None,
        "refundedAt": None,
        "dispute": None,
        "refundRequest": None,
    }
    payload.update(overrides)
    return OrderDetail.model_validate(payload)


def make_review(**overrides) -> Review:
    payload = {
        "id": "r1",
        "rating": 5,
        "content": "great",
        "author": {"publicId": "b1", "username": "buyer"},
        "orderId": "o1",
        "orderShortId": "482QZ2SV",
        "response": None,
        "createdAt": "2026-12-16T00:00:00Z",
    }
    payload.update(overrides)
    return Review.model_validate(payload)


class TransitionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = Starvell(StarvellClientConfig())
        self.listener = EventListener(self.client)

    def test_new_order_then_seller_completion_is_not_buyer_completion(self):
        events = self.listener._apply_order(make_order())
        self.assertIsInstance(events[0], NewOrderEvent)
        self.assertEqual(self.listener._apply_order(make_order()), [])
        events = self.listener._apply_order(make_order(sellerCompletedAt="2026-12-20T10:30:00Z"))
        self.assertEqual([type(event) for event in events], [OrderSellerCompletedEvent])
        self.assertFalse(
            self.listener._apply_order(make_order(sellerCompletedAt="2026-12-20T10:30:00Z"))
        )

    def test_buyer_completion_and_refund_emit_transition_events(self):
        self.listener._apply_order(make_order(sellerCompletedAt="2026-12-20T10:30:00Z"))
        completed = make_order(
            status="COMPLETED",
            sellerCompletedAt="2026-12-20T10:30:00Z",
            completedAt="2026-12-20T11:00:00Z",
        )
        events = self.listener._apply_order(completed)
        types = [type(event) for event in events]
        self.assertIn(OrderStatusChangedEvent, types)
        self.assertIn(OrderClosedEvent, types)
        self.assertNotIn(NewOrderEvent, types)
        refunded = make_order(
            status="REFUND",
            sellerCompletedAt="2026-12-20T10:30:00Z",
            refundType="FULL",
            refundedAt="2026-12-20T12:00:00Z",
        )
        events = self.listener._apply_order(refunded)
        types = [type(event) for event in events]
        self.assertIn(OrderStatusChangedEvent, types)
        self.assertIn(OrderRefundedEvent, types)

    def test_reopened_order_does_not_emit_new_order_again(self):
        self.listener._apply_order(make_order())
        self.listener._apply_order(
            make_order(status="COMPLETED", completedAt="2026-12-20T11:00:00Z")
        )
        events = self.listener._apply_order(make_order(paidAt="2026-12-20T12:00:00Z"))
        self.assertEqual([type(event) for event in events], [OrderStatusChangedEvent])

    def test_historical_baseline_is_not_a_new_payment(self):
        self.listener._apply_order(make_order(), emit=False)
        self.assertEqual(self.listener._apply_order(make_order()), [])
        events = self.listener._apply_order(make_order(id="o2"))
        self.assertEqual([type(event) for event in events], [NewOrderEvent])

    def test_unpaid_created_order_is_mirrored_but_not_new_sale(self):
        self.assertEqual(self.listener._apply_order(make_order(paidAt=None)), [])
        events = self.listener._apply_order(make_order())
        self.assertEqual([type(event) for event in events], [NewOrderEvent])

    def test_unknown_status_is_preserved_as_a_transition(self):
        self.listener._apply_order(make_order())
        events = self.listener._apply_order(make_order(status="FUTURE_STATUS"))
        self.assertEqual([type(event) for event in events], [OrderStatusChangedEvent])
        self.assertEqual(events[0].order.status, "FUTURE_STATUS")

    def test_review_new_reply_change_and_delete_are_distinct(self):
        review = make_review()
        self.assertEqual(
            [type(event) for event in self.listener._apply_review(review)],
            [NewReviewEvent],
        )
        self.assertEqual(self.listener._apply_review(review), [])
        replied = make_review(response={"id": "resp-1", "content": "thanks"})
        events = self.listener._apply_review(replied)
        self.assertEqual([type(event) for event in events], [ReviewChangedEvent])
        self.assertEqual(self.listener._apply_review(replied), [])
        deleted = self.listener._delete_review("r1")
        self.assertEqual([type(event) for event in deleted], [ReviewDeletedEvent])
        self.assertEqual(self.listener._delete_review("r1"), [])

    def test_review_baseline_is_not_a_new_review(self):
        self.listener._apply_review(make_review(), emit=False)
        self.assertEqual(self.listener._apply_review(make_review()), [])
        events = self.listener._apply_review(make_review(id="r2"))
        self.assertEqual([type(event) for event in events], [NewReviewEvent])

    def test_balance_and_viewed_offer_are_deduplicated(self):
        import asyncio

        balance = {"rubBalance": 100, "holdedRubBalance": 20, "withdrawableRubBalance": 50}
        first = asyncio.run(self.listener._socket_balance(balance))
        self.assertEqual(first[0].balance.holded_rub_balance, 20)
        self.assertEqual(asyncio.run(self.listener._socket_balance(balance)), [])
        changed = dict(balance, rubBalance=200)
        self.assertEqual(len(asyncio.run(self.listener._socket_balance(changed))), 1)
        viewed = {
            "buyerPublicId": "b1",
            "offer": {
                "publicId": "offer-1",
                "type": "LOT",
                "game": "Roblox",
                "category": "Items",
                "subCategory": None,
                "briefDescription": "Sword",
                "availability": 3,
            },
        }
        self.assertEqual(len(self.listener._socket_viewed_offer(viewed)), 1)
        self.assertEqual(self.listener._socket_viewed_offer(viewed), [])
        self.assertEqual(
            len(self.listener._socket_viewed_offer({"buyerPublicId": "b1", "offer": None})), 1
        )


class MessageListenerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.http = HTTP()
        self.client = Starvell(StarvellClientConfig(api_key="stv_test", session="sess"))
        await self.client.start(http=self.http)
        self.addAsyncCleanup(self.client.close)
        self.listener = EventListener(self.client)
        self.messages: list[dict] = []
        self.chat_last = "m010"
        self.http.route("GET", "api-seller.starvell.com", "/v1/me", {"publicId": "me"})

        def chats(call):
            if call["json"]["offset"]:
                return {"data": [], "hasMore": False}
            return {
                "data": [
                    {
                        "id": "c1",
                        "participants": [],
                        "lastMessage": {
                            "id": self.chat_last,
                            "type": "DEFAULT",
                            "content": "x",
                            "authorPublicId": "buyer",
                            "createdAt": "2026-12-20T10:00:00Z",
                        },
                        "unreadMessageCount": 0,
                        "hasActiveRefundRequest": False,
                    }
                ],
                "hasMore": False,
            }

        self.http.handler("POST", "api-seller.starvell.com", "/v1/chats/list", chats)
        self.http.route(
            "POST",
            "api-seller.starvell.com",
            "/v1/orders/list",
            {"data": [], "hasMore": False},
        )
        self.http.route(
            "POST",
            "api-seller.starvell.com",
            "/v1/reviews/list",
            {"data": [], "hasMore": False},
        )
        self.http.route(
            "GET",
            "api-seller.starvell.com",
            "/v1/balance",
            {"rubBalance": 0, "heldRubBalance": 0, "withdrawableRubBalance": 0},
        )
        self.http.handler(
            "POST", "api-seller.starvell.com", "/v1/messages/list", self.messages_route
        )

    def messages_route(self, call):
        return self.messages_page(call["json"])

    def messages_page(self, body):
        after = body.get("afterId")
        newer = [row for row in self.messages if after is None or row["id"] > after]
        newer.sort(key=lambda row: row["id"])
        batch = newer[: body.get("limit", 50)]
        batch.sort(key=lambda row: row["id"], reverse=True)
        return {
            "data": batch,
            "hasMoreBefore": False,
            "hasMoreAfter": len(newer) > len(batch),
        }

    async def baseline(self):
        await self.listener._baseline(messages=True, orders=True, reviews=True)
        self.assertEqual(self.listener._chat_last["c1"], "m010")

    async def test_message_drain_hydrates_attachments_and_dedups_socket_with_rest(self):
        await self.baseline()
        self.messages.extend(
            [
                {
                    "id": "m011",
                    "type": "DEFAULT",
                    "content": "mine",
                    "authorPublicId": "me",
                    "createdAt": "2026-12-20T10:01:00Z",
                },
                {
                    "id": "m012",
                    "type": "DEFAULT",
                    "content": "hi",
                    "authorPublicId": "buyer",
                    "images": [{"url": "https://cdn.example/i.png", "width": 1, "height": 2}],
                    "createdAt": "2026-12-20T10:02:00Z",
                },
            ]
        )
        batch = [{"kind": "message", "data": {"chatId": "c1", "id": "m012"}}]
        events = await self.listener._process_batch(batch)
        messages = [event for event in events if isinstance(event, NewMessageEvent)]
        self.assertEqual([event.message.id for event in messages], ["m011", "m012"])
        self.assertTrue(messages[0].is_own)
        self.assertFalse(messages[1].is_own)
        self.assertEqual(messages[1].message.images[0].url, "https://cdn.example/i.png")
        self.assertEqual(await self.listener._process_batch(batch), [])
        self.assertEqual(self.listener._chat_last["c1"], "m012")

    async def test_after_cursor_walks_several_pages(self):
        await self.baseline()
        self.messages = [
            {
                "id": f"m{number:03d}",
                "type": "DEFAULT",
                "content": "x",
                "authorPublicId": "buyer",
                "createdAt": f"2026-12-20T10:{number // 60:02d}:{number % 60:02d}Z",
            }
            for number in range(1, 101)
        ]
        await self.listener._drain_chat("c1", "m000")
        self.assertEqual(self.listener._chat_last["c1"], "m100")
        self.assertEqual(len(self.listener._seen_messages["c1"]), 100)

    async def test_reconnect_resubscribes_orders_and_catches_missed_message(self):
        await self.baseline()
        socket = FakeSocket()
        self.listener._socket = socket
        self.listener._tracked_orders = {"o1", "o2"}
        self.listener._make_connect_handler("/orders")()
        self.assertEqual([emit[1]["orderId"] for emit in socket.emits], ["o1", "o2"])
        self.assertTrue(self.listener._reconnect_pending)
        self.chat_last = "m013"
        self.messages.append(
            {
                "id": "m013",
                "type": "DEFAULT",
                "content": "missed",
                "authorPublicId": "buyer",
                "createdAt": "2026-12-20T10:03:00Z",
            }
        )
        events = await self.listener._process_batch([{"kind": "reconnect"}])
        self.assertFalse(self.listener._reconnect_pending)
        self.assertEqual(
            [event.message.id for event in events if isinstance(event, NewMessageEvent)],
            ["m013"],
        )

    async def test_sale_update_dedups_rest_and_socket(self):
        await self.baseline()
        self.http.route(
            "GET",
            "api-seller.starvell.com",
            "/v1/orders/o1",
            make_order().model_dump(by_alias=True, mode="json"),
        )
        socket = FakeSocket()
        self.listener._socket = socket
        batch = [
            {"kind": "sale_update", "data": {"orderId": "o1", "delta": 1}},
            {"kind": "sale_update", "data": {"orderId": "o1", "delta": 1}},
        ]
        events = await self.listener._process_batch(batch)
        self.assertEqual(
            [type(event) for event in events if isinstance(event, NewOrderEvent)],
            [NewOrderEvent],
        )
        self.assertEqual(socket.emits[0][0], "order_subscribe")
        self.assertEqual(await self.listener._process_batch(batch), [])

    async def test_review_notification_reads_review_by_order(self):
        await self.baseline()
        self.messages.append(
            {
                "id": "m014",
                "type": "NOTIFICATION",
                "content": "",
                "authorPublicId": None,
                "metadata": {
                    "notificationType": "REVIEW_CREATED",
                    "reviewId": "r1",
                    "orderId": "o1",
                },
                "createdAt": "2026-12-20T10:04:00Z",
            }
        )
        self.http.route(
            "GET",
            "api-seller.starvell.com",
            "/v1/reviews/by-order/o1",
            make_review().model_dump(by_alias=True, mode="json"),
        )
        events = await self.listener._process_batch([{"kind": "message", "data": {"chatId": "c1"}}])
        self.assertEqual(
            [type(event) for event in events if isinstance(event, NewReviewEvent)],
            [NewReviewEvent],
        )

    async def test_disabled_message_feature_skips_chat_drain(self):
        await self.baseline()
        self.listener._messages = False
        before = len(self.http.calls)
        self.assertEqual(
            await self.listener._process_batch([{"kind": "message", "data": {"chatId": "c1"}}]),
            [],
        )
        self.assertEqual(len(self.http.calls), before)


class DispatchTests(unittest.IsolatedAsyncioTestCase):
    async def test_on_message_text_filter_dispatches_only_matching_events(self):
        client = Starvell(StarvellClientConfig())
        seen = []

        @client.on_message(text="hello")
        async def handler(event):
            seen.append(event)

        matching = NewMessageEvent(
            client=client,
            chat_id="c1",
            message=ChatMessage.model_validate({"id": "m1", "content": "hello"}),
        )
        other = NewMessageEvent(
            client=client,
            chat_id="c1",
            message=ChatMessage.model_validate({"id": "m2", "content": "bye"}),
        )
        await client._dispatch(matching)
        await client._dispatch(other)
        self.assertEqual([event.message.id for event in seen], ["m1"])

    async def test_on_new_order_registers_coroutine_handler(self):
        client = Starvell(StarvellClientConfig())
        seen = []

        @client.on_new_order
        async def handler(event):
            seen.append(event)

        event = NewOrderEvent(client=client, order=make_order())
        await client._dispatch(event)
        self.assertEqual(seen, [event])


class ReviewUpdatedTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.client = Starvell(StarvellClientConfig())
        self.listener = EventListener(self.client)

    async def test_review_updated_unknown_is_changed_and_null_is_deleted(self):
        events = await self.listener._guarded_review_updated(
            {
                "chatId": "c1",
                "reviewId": "r9",
                "review": {"id": "r9", "rating": 4, "content": "edited", "response": None},
            }
        )
        self.assertEqual([type(event) for event in events], [ReviewChangedEvent])
        events = await self.listener._guarded_review_updated(
            {"chatId": "c1", "reviewId": "r9", "review": None}
        )
        self.assertEqual([type(event) for event in events], [ReviewDeletedEvent])

    async def test_review_response_change_is_not_a_new_review(self):
        async def by_order(order_id):
            return Review.model_validate(
                {
                    "id": "r1",
                    "rating": 2,
                    "content": "bad",
                    "orderId": order_id,
                    "response": {"id": "resp-1", "content": "sorry"},
                }
            )

        self.listener._review_states["r1"] = self.listener._review_states.get("r1")
        # Seed an existing review with no response first.
        from aiosellers.starvell.listener import _ReviewState

        self.listener._review_states["r1"] = _ReviewState(
            rating=2, content="bad", order_id="o1", response_id=None, response_content=None
        )
        self.client.reviews.by_order = by_order
        events = await self.listener._refresh_review_for_order("o1", chat_id="c1")
        self.assertEqual([type(event) for event in events], [ReviewChangedEvent])


if __name__ == "__main__":
    unittest.main()
