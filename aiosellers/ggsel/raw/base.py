from __future__ import annotations

from typing import Any

from ..transport.tls import GGSelTransport


class RawBase:
    """Thin HTTP access: paths, payloads, nothing else."""

    def __init__(self, transport: GGSelTransport) -> None:
        self.transport = transport

    async def _v2(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json_body: Any = None,
        locale: str | None = None,
        retry: bool = True,
    ) -> dict:
        return await self.transport.request(
            method,
            path,
            params=params,
            json_body=json_body,
            locale=locale,
            auth="v2",
            retry=retry,
        )

    async def _v1(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json_body: Any = None,
        data: dict | None = None,
        locale: str | None = None,
        retry: bool = True,
    ) -> Any:
        return await self.transport.request(
            method,
            path,
            params=params,
            json_body=json_body,
            data=data,
            locale=locale,
            auth="v1",
            v1_envelope=True,
            retry=retry,
        )
