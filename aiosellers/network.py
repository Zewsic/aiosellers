"""Keep the native TLS call off the caller's event loop.

wrapper-tls-requests 1.2.5 performs its synchronous ctypes request from
``TLSClient.arequest``. Every marketplace transport uses that client, so the
blocking call has to be fixed at the shared boundary once: listing refreshes,
listeners and payment callbacks must not wait behind each other.

Both ``aiosellers.playerok.transport.tls`` and ``aiosellers.funpay.transport.tls``
install this boundary on import. The patch is idempotent.
"""

from __future__ import annotations

import asyncio


async def _arequest(cls, payload):
    task = asyncio.create_task(asyncio.to_thread(cls.request, payload))
    cancelled = False
    while not task.done():
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            # Cancelling a coroutine cannot stop ctypes. Keep its session alive
            # until the native request finishes, then propagate cancellation.
            cancelled = True
        except Exception:  # noqa: BLE001 - propagate the worker's exception below
            break
    if cancelled:
        task.exception()  # Retrieve any native error; cancellation remains primary.
        raise asyncio.CancelledError
    return task.result()


def install_async_tls() -> None:
    """Route ``TLSClient.arequest`` through a worker thread."""
    from tls_requests.models.tls import TLSClient

    # Both transports install the same implementation; repeated imports are safe.
    # request() also releases native response memory, unlike upstream arequest().
    TLSClient.arequest = classmethod(_arequest)
