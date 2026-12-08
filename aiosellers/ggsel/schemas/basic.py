from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ApiModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")


class Pagination(ApiModel):
    page: int | None = None
    limit: int | None = None
    has_next_page: bool | None = None
    has_previous_page: bool | None = None
    total_pages: int | None = None
    total_count: int | None = None
    polling_required: bool | None = None


class Page[T: BaseModel](ApiModel):
    """V2 list answer: ``data`` plus ``pagination``."""

    data: list[T] = Field(default_factory=list)
    pagination: Pagination | None = None

    @property
    def has_next_page(self) -> bool:
        return bool(self.pagination and self.pagination.has_next_page)


class ErrorEntity(ApiModel):
    id: int | None = None
    resource: str | None = None
    description: str | None = None


class ErrorItem(ApiModel):
    code: str | None = None
    entity: ErrorEntity | None = None
    message: str | None = None


class ErrorResponse(ApiModel):
    errors: list[ErrorItem] = Field(default_factory=list)


class SuccessJob(ApiModel):
    """Answer of every asynchronous batch call."""

    success: bool = False
    job_id: str | None = None


class V1Envelope(ApiModel):
    """V1 answers carry ``retval`` 0 on success and a message otherwise."""

    retval: int | None = None
    retdesc: str | None = None
    errors: list[Any] | None = None
