from __future__ import annotations

from typing import Any

from pydantic import Field

from .basic import ApiModel
from .enums import JobStatuses


class AsyncJob(ApiModel):
    """`GET /async_job_results/{job_id}`."""

    job_id: str
    status: JobStatuses
    results: dict[str, Any] = Field(default_factory=dict)


class AsyncJobData(ApiModel):
    data: AsyncJob | None = None


class LegacyTaskError(ApiModel):
    key: str | None = None
    value: str | None = None


class LegacyTask(ApiModel):
    """`GET /api/product/edit/UpdateProductsTaskStatus` (V1)."""

    task_id: str | None = None
    status: int | None = None
    success_count: int | None = None
    error_count: int | None = None
    total_count: int | None = None
    errors_descriptions: list[LegacyTaskError] = Field(default_factory=list)

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> LegacyTask:
        return cls(
            task_id=payload.get("TaskId"),
            status=payload.get("Status"),
            success_count=payload.get("SuccessCount"),
            error_count=payload.get("ErrorCount"),
            total_count=payload.get("TotalCount"),
            errors_descriptions=[
                LegacyTaskError(key=item.get("Key"), value=item.get("Value"))
                for item in payload.get("ErrorsDescriptions") or []
                if isinstance(item, dict)
            ],
        )
