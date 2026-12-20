"""Current Seller API behavior and credential isolation."""
from __future__ import annotations

import asyncio
import json
import unittest
from urllib.parse import urlparse

from aiosellers.starvell import Starvell, StarvellClientConfig
from aiosellers.starvell.exceptions import ApiKeyRequiredError, SessionRequiredError, UnauthorizedError


class Response:
    def __init__(self, status: int, body: object) -> None:
        self.status_code = status
        self._body = body
        self.text = json.dumps(body)

    def json(self):
        return self._body


class HTTP:
    def __init__(self) -> None:
        self.calls = []
        self.routes = {}

    async def request(self, method, url, *, headers=None, json=None, **kwargs):
        parsed = urlparse(url)
        self.calls.append((method, parsed.netloc, parsed.path, dict(headers or {}), json))
        return self.routes.get((method, parsed.netloc, parsed.path), Response(200, {}))


class StarvellTests(unittest.TestCase):
    def make_client(self):
        client = Starvell(StarvellClientConfig(api_key="stv_test", session="cookie-test"))
        http = HTTP()
        asyncio.run(client.start(http=http))
        return client, http

    def test_seller_and_website_credentials_do_not_cross_origins(self):
        client, http = self.make_client()
        http.routes["GET", "api-seller.starvell.com", "/v1/me"] = Response(200, {"publicId": "123", "username": "seller"})
        http.routes["GET", "starvell.com", "/api/profiles/me"] = Response(200, {"user": {"id": 1}})
        asyncio.run(client.account.me())
        asyncio.run(client.account.profile())
        seller, website = http.calls
        self.assertEqual(seller[3].get("X-Api-Key"), "stv_test")
        self.assertNotIn("Cookie", seller[3])
        self.assertEqual(website[3].get("Cookie"), "session=cookie-test")
        self.assertNotIn("X-Api-Key", website[3])

    def test_empty_successful_order_page_is_empty_not_error(self):
        client, http = self.make_client()
        http.routes["POST", "api-seller.starvell.com", "/v1/orders/list"] = Response(200, {"data": [], "hasMore": False})
        self.assertEqual(asyncio.run(client.orders.list()), [])

    def test_auth_failure_preserves_error_code(self):
        client, http = self.make_client()
        http.routes["GET", "api-seller.starvell.com", "/v1/me"] = Response(401, {"error": {"code": "INVALID_API_KEY", "message": "invalid"}})
        with self.assertRaises(UnauthorizedError) as caught:
            asyncio.run(client.account.me())
        self.assertEqual(caught.exception.code, "INVALID_API_KEY")
        self.assertEqual(caught.exception.status_code, 401)

    def test_each_api_rejects_missing_credential_before_network(self):
        client = Starvell(StarvellClientConfig())
        http = HTTP()
        asyncio.run(client.start(http=http))
        with self.assertRaises(ApiKeyRequiredError):
            asyncio.run(client.account.me())
        with self.assertRaises(SessionRequiredError):
            asyncio.run(client.account.profile())
        self.assertEqual(http.calls, [])

    def test_order_list_filters_are_top_level_and_preserve_false(self):
        client, http = self.make_client()
        http.routes["POST", "api-seller.starvell.com", "/v1/orders/list"] = Response(200, {"data": [], "hasMore": False})
        asyncio.run(client.orders.list(status="CREATED", is_seller_completed=False))
        payload = http.calls[-1][4]
        self.assertEqual(payload, {"limit": 150, "offset": 0, "status": "CREATED", "isSellerCompleted": False})
        self.assertNotIn("filter", payload)


if __name__ == "__main__":
    unittest.main()
