from __future__ import annotations

from typing import TYPE_CHECKING

from ..schemas import Invoice, Sale, UniqueCodeCheck

if TYPE_CHECKING:
    from ..ggsel import GGSel


class OrdersAPI:
    """V1 orders: last sales, invoice info, unique code check."""

    def __init__(self, client: GGSel) -> None:
        self._client = client

    def _require(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw.orders

    async def last_sales(
        self,
        *,
        seller_id: int | None = None,
        group: bool | None = None,
        top: int | None = None,
        locale: str | None = None,
    ) -> list[Sale]:
        payload = await self._require().last_sales(
            params={"seller_id": seller_id, "group": group, "top": top}, locale=locale
        )
        return [Sale.model_validate(item) for item in payload.get("sales") or []]

    async def info(self, invoice_id: int, *, locale: str | None = None) -> Invoice | None:
        payload = await self._require().info(invoice_id, locale=locale)
        content = payload.get("content") if isinstance(payload, dict) else None
        return None if content is None else Invoice.model_validate(content)

    async def unique_code(self, code: str, *, locale: str | None = None) -> UniqueCodeCheck:
        """Look an order up by the unique code the buyer received."""
        payload = await self._require().unique_code(code, locale=locale)
        return UniqueCodeCheck.model_validate(payload or {})
