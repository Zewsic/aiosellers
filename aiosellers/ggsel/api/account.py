from __future__ import annotations

from typing import TYPE_CHECKING

from ..schemas import Balance, LoginToken, Receipt, ReceiptsPage

if TYPE_CHECKING:
    from ..ggsel import GGSel


class AccountAPI:
    """V1 seller account: login, balance, receipts."""

    def __init__(self, client: GGSel) -> None:
        self._client = client

    def _require(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw.account

    async def login(self, *, force: bool = False) -> LoginToken:
        """Fetch (or reuse) the V1 token signed with the api key."""
        raw = self._require()
        token = await raw.transport.token(force=force)
        return LoginToken(
            token=token,
            seller_id=raw.transport.seller_id,
            valid_thru=raw.transport.token_valid_thru.isoformat()
            if raw.transport.token_valid_thru
            else None,
        )

    async def balance(self, *, locale: str | None = None) -> Balance:
        payload = await self._require().balance(locale=locale)
        content = payload.get("content") if isinstance(payload, dict) else None
        return Balance.model_validate(content or {})

    async def receipts(
        self,
        *,
        page: int = 1,
        count: int = 100,
        currency: str | None = None,
        type: str | None = None,
        code_filter: str | None = None,
        allow_type: str | None = None,
        start: str | None = None,
        finish: str | None = None,
        locale: str | None = None,
    ) -> ReceiptsPage:
        payload = await self._require().receipts(
            params={
                "page": page,
                "count": count,
                "currency": currency,
                "type": type,
                "codeFilter": code_filter,
                "allowType": allow_type,
                "start": start,
                "finish": finish,
            },
            locale=locale,
        )
        content = payload.get("content") if isinstance(payload, dict) else None
        return ReceiptsPage.model_validate(content or {})

    async def iter_receipts(self, *, count: int = 100, **filters):
        page = 1
        while True:
            chunk = await self.receipts(page=page, count=count, **filters)
            for row in chunk.items:
                yield row
            if not chunk.has_next_page:
                return
            page += 1


__all__ = ["AccountAPI", "Receipt", "ReceiptsPage"]
