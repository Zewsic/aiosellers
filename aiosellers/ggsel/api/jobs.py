from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

from ..schemas import AsyncJob, AsyncJobData, JobStatuses

if TYPE_CHECKING:
    from ..ggsel import GGSel


class JobsAPI:
    """Results of asynchronous batch calls (`job_id`)."""

    def __init__(self, client: GGSel) -> None:
        self._client = client

    def _require(self):
        if self._client._raw is None:
            raise RuntimeError("Client is not started. Call start() first.")
        return self._client._raw.jobs

    async def get(self, job_id: str, *, locale: str | None = None) -> AsyncJob | None:
        payload = await self._require().get(job_id, locale=locale)
        return AsyncJobData.model_validate(payload).data

    async def wait(
        self,
        job_id: str,
        *,
        timeout: float = 60.0,
        interval: float = 1.0,
        locale: str | None = None,
    ) -> AsyncJob | None:
        """Poll until the job leaves ``pending`` or ``timeout`` runs out."""
        waited = 0.0
        job: AsyncJob | None = None
        while waited <= timeout:
            job = await self.get(job_id, locale=locale)
            if job is None or job.status != JobStatuses.PENDING:
                return job
            await asyncio.sleep(interval)
            waited += interval
        return job

    async def result(self, payload: dict[str, Any], *, timeout: float = 60.0) -> AsyncJob | None:
        """Follow a ``{"success": bool, "job_id": str}`` answer to its result."""
        job_id = payload.get("job_id")
        if not job_id:
            return None
        return await self.wait(str(job_id), timeout=timeout)
