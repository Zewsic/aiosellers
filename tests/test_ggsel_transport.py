import asyncio
import hashlib
import json
import unittest
from urllib.parse import parse_qs, urlparse

from aiosellers.ggsel import GGSel, GGSelClientConfig
from aiosellers.ggsel.exceptions import (
    ApiError,
    RequestFailedError,
    TokenRequiredError,
    UnauthorizedError,
)

API_KEY = "secret-key"
SELLER_ID = 42


class _Response:
    def __init__(self, status: int, payload) -> None:
        self.status_code = status
        self._payload = payload
        self.text = "" if payload is None else json.dumps(payload)


class _HTTP:
    """Stands in for tls_requests.AsyncClient."""

    def __init__(self, routes: dict[tuple[str, str], object] | None = None) -> None:
        self.routes = {
            key: value if isinstance(value, _Response) else _Response(200, value)
            for key, value in (routes or {}).items()
        }
        self.calls: list[dict] = []

    def route(self, method: str, path: str, payload, status: int = 200) -> None:
        self.routes[(method.upper(), path)] = _Response(status, payload)

    async def request(self, method, url, *, headers=None, json=None, data=None, **_kwargs):
        parsed = urlparse(url)
        query = {key: value[-1] for key, value in parse_qs(parsed.query).items()}
        call = {
            "method": method.upper(),
            "path": parsed.path,
            "query": query,
            "headers": dict(headers or {}),
            "json": json,
        }
        self.calls.append(call)
        found = self.routes.get((method.upper(), parsed.path))
        if found is not None:
            return found
        if parsed.path == "/api_sellers/api/apilogin":
            return _Response(
                200,
                {
                    "retval": 0,
                    "token": "v1-token",
                    "seller_id": SELLER_ID,
                    "valid_thru": "2999-01-01T00:00:00+00:00",
                },
            )
        raise AssertionError(f"unexpected call {method} {parsed.path}")

    def last(self) -> dict:
        return self.calls[-1]


def _client(routes: dict | None = None) -> tuple[GGSel, _HTTP]:
    http = _HTTP(routes)
    client = GGSel(GGSelClientConfig(api_key=API_KEY, seller_id=SELLER_ID))
    asyncio.run(client.start(http=http))
    return client, http


class TransportTests(unittest.TestCase):
    def test_v2_sends_the_api_key_and_locale(self) -> None:
        client, http = _client({("GET", "/api_sellers/v2/categories"): {"data": []}})
        asyncio.run(client.categories.list(page=1, limit=2))
        call = http.last()
        self.assertEqual(call["headers"]["authorization"], API_KEY)
        self.assertEqual(call["headers"]["locale"], "ru")
        self.assertEqual(call["query"], {"page": "1", "limit": "2"})

    def test_unauthorized_becomes_an_error(self) -> None:
        client, http = _client()
        http.route("GET", "/api_sellers/v2/offers", {"errors": [{"code": "UNAUTHORIZED"}]}, 401)
        with self.assertRaises(UnauthorizedError) as caught:
            asyncio.run(client.offers.list())
        self.assertEqual(caught.exception.code, "UNAUTHORIZED")

    def test_error_list_keeps_codes_and_entity(self) -> None:
        client, http = _client()
        http.route(
            "POST",
            "/api_sellers/v2/offers",
            {
                "errors": [
                    {
                        "code": "VALIDATION_ERROR",
                        "entity": {"id": 7, "resource": "offers", "description": "bad price"},
                    }
                ]
            },
            422,
        )
        with self.assertRaises(ApiError) as caught:
            asyncio.run(client.offers.create({"title_ru": "x"}))
        self.assertEqual(caught.exception.code, "VALIDATION_ERROR")
        self.assertEqual(caught.exception.entity["resource"], "offers")

    def test_v1_envelope_error_is_raised(self) -> None:
        client, http = _client()
        http.route(
            "GET",
            "/api_sellers/api/sellers/account/balance/info",
            {"retval": -1, "retdesc": "Не найдено"},
        )
        with self.assertRaises(RequestFailedError) as caught:
            asyncio.run(client.account.balance())
        self.assertEqual(caught.exception.message, "Не найдено")

    def test_v1_login_signs_and_reuses_the_token(self) -> None:
        client, http = _client()
        http.route(
            "GET",
            "/api_sellers/api/sellers/account/balance/info",
            {"retval": 0, "content": {"amount_t_free": 10.5}},
        )
        asyncio.run(client.account.balance())
        asyncio.run(client.account.balance())
        login = http.calls[0]
        self.assertEqual(login["path"], "/api_sellers/api/apilogin")
        stamp = login["json"]["timestamp"]
        self.assertEqual(
            login["json"]["sign"], hashlib.sha256(f"{API_KEY}{stamp}".encode()).hexdigest()
        )
        self.assertEqual(login["json"]["seller_id"], SELLER_ID)
        self.assertEqual(http.calls[1]["query"]["token"], "v1-token")
        self.assertEqual(http.calls[2]["query"]["token"], "v1-token")
        self.assertEqual(
            [call["path"] for call in http.calls].count("/api_sellers/api/apilogin"), 1
        )

    def test_rejected_login_is_an_auth_error(self) -> None:
        client, http = _client()
        http.route(
            "POST",
            "/api_sellers/api/apilogin",
            {"retval": -1, "retdesc": "Не найдено"},
            400,
        )
        with self.assertRaises(UnauthorizedError) as caught:
            asyncio.run(client.account.balance())
        self.assertEqual(caught.exception.message, "Не найдено")

    def test_v1_without_seller_id_says_so(self) -> None:
        client = GGSel(GGSelClientConfig(api_key=API_KEY))
        asyncio.run(client.start(http=_HTTP()))
        with self.assertRaises(TokenRequiredError):
            asyncio.run(client.account.balance())


if __name__ == "__main__":
    unittest.main()
