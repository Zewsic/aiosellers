import asyncio
import json
import threading
import unittest
from unittest.mock import patch

from tls_requests.models.tls import TLSClient

from aiosellers.network import install_async_tls

_UPSTREAM = TLSClient.arequest

install_async_tls()

# The native library is not loaded here; freeing a stub response id is a no-op.
TLSClient.free_memory = classmethod(lambda cls, response_id: None)


class AsyncTlsTests(unittest.IsolatedAsyncioTestCase):
    def test_constructing_a_transport_installs_the_boundary(self) -> None:
        from aiosellers.funpay import FunPayClientConfig
        from aiosellers.funpay.transport.tls import FunPayTransport
        from aiosellers.playerok import PlayerokClientConfig
        from aiosellers.playerok.transport.tls import PlayerokTransport

        TLSClient.arequest = _UPSTREAM
        FunPayTransport(FunPayClientConfig(golden_key="k", user_agent="ua"))
        self.assertEqual(TLSClient.arequest.__module__, "aiosellers.network")

        TLSClient.arequest = _UPSTREAM
        PlayerokTransport(PlayerokClientConfig(access_token="t", user_agent="ua"))
        self.assertEqual(TLSClient.arequest.__module__, "aiosellers.network")

    async def test_network_wait_does_not_stop_other_requests(self) -> None:
        entered = threading.Event()
        release = threading.Event()
        released_by_loop = []

        def native_request(_payload):
            entered.set()
            released_by_loop.append(release.wait(timeout=1))
            return json.dumps({"status": 200, "body": "response"}).encode()

        with patch.object(TLSClient, "_request", staticmethod(native_request)):
            request = asyncio.create_task(TLSClient.arequest({"sessionId": "test"}))
            try:
                await asyncio.to_thread(entered.wait, 2)
                release.set()
                response = await request
            finally:
                release.set()
                await asyncio.gather(request, return_exceptions=True)
        self.assertEqual(response.status, 200)
        self.assertEqual(response.body, "response")
        self.assertEqual(
            released_by_loop, [True], "TLS blocked the event loop until its wait expired"
        )

    async def test_cancel_does_not_close_session_while_native_request_is_running(self) -> None:
        entered = threading.Event()
        release = threading.Event()
        finished = threading.Event()
        calls = []

        def native_request(_payload):
            calls.append("request")
            entered.set()
            release.wait(timeout=2)
            finished.set()
            return b'{"status":200,"body":"paid"}'

        with patch.object(TLSClient, "_request", staticmethod(native_request)):
            request = asyncio.create_task(TLSClient.arequest({"sessionId": "test"}))
            try:
                await asyncio.to_thread(entered.wait, 3)
                self.assertFalse(finished.is_set(), "Network call prevented cancellation")
                request.cancel()
                await asyncio.sleep(0)
                self.assertFalse(request.done(), "Session closed while native TLS still uses it")
                release.set()
                with self.assertRaises(asyncio.CancelledError):
                    await request
            finally:
                release.set()
                await asyncio.gather(request, return_exceptions=True)
        self.assertTrue(finished.is_set())
        self.assertEqual(calls, ["request"])

    async def test_native_error_reaches_caller_without_retry(self) -> None:
        calls = []

        def native_request(_payload):
            calls.append("request")
            raise OSError("network unavailable")

        with patch.object(TLSClient, "_request", staticmethod(native_request)):
            with self.assertRaisesRegex(OSError, "network unavailable"):
                await TLSClient.arequest({"sessionId": "test"})
        self.assertEqual(calls, ["request"])


if __name__ == "__main__":
    unittest.main()
