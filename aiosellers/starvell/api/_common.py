from __future__ import annotations

from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from ..core.exceptions import RequestFailedError

ModelT = TypeVar("ModelT", bound=BaseModel)


def compact(**fields: Any) -> dict[str, Any]:
    """Drop None values but keep False and 0."""
    return {key: value for key, value in fields.items() if value is not None}


def body_dict(body: Any) -> dict[str, Any]:
    if isinstance(body, BaseModel):
        return body.model_dump(by_alias=True, mode="json")
    if isinstance(body, dict):
        return dict(body)
    raise TypeError("body must be a dict or a pydantic model")


def with_offer_id(body: Any, public_id: str) -> dict[str, Any]:
    payload = body_dict(body)
    existing = payload.get("offerId")
    if existing is not None and str(existing) != str(public_id):
        raise ValueError("body.offerId does not match the offer public id")
    payload["offerId"] = public_id
    return payload


def validate_response(model: type[ModelT], payload: Any, what: str) -> ModelT:
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        raise RequestFailedError(f"unexpected {what} response", body=payload) from exc
