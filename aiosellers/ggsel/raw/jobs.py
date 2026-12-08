from __future__ import annotations

from .base import RawBase


class RawJobs(RawBase):
    async def get(self, job_id: str, *, locale: str | None = None) -> dict:
        return await self._v2("GET", f"/api_sellers/v2/async_job_results/{job_id}", locale=locale)
