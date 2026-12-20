from __future__ import annotations

from typing import Any

from ..transport.tls import Gateway, StarvellTransport


class RawBase:
    """Thin HTTP access: paths and payloads, nothing else."""

    def __init__(self, transport: StarvellTransport) -> None:
        self.transport = transport

    async def _request(
        self,
        gateway: Gateway,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        files: Any = None,
        bucket: str | None = None,
    ) -> Any:
        return await self.transport.request(
            gateway,
            method,
            path,
            params=params,
            json_body=json_body,
            files=files,
            bucket=bucket,
        )

    async def _seller(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        files: Any = None,
        bucket: str | None = None,
    ) -> Any:
        return await self._request(
            "seller",
            method,
            path,
            params=params,
            json_body=json_body,
            files=files,
            bucket=bucket,
        )

    async def _website(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        files: Any = None,
        bucket: str | None = None,
    ) -> Any:
        return await self._request(
            "website",
            method,
            path,
            params=params,
            json_body=json_body,
            files=files,
            bucket=bucket,
        )
