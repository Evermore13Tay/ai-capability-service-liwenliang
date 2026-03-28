from typing import Any

from pydantic import BaseModel, Field


class CapabilityRunRequest(BaseModel):
    capability: str = Field(..., min_length=1, max_length=64)
    input: dict[str, Any] = Field(default_factory=dict)
    request_id: str | None = Field(default=None, max_length=128)


class TextSummaryInput(BaseModel):
    text: str = Field(..., min_length=1, max_length=20000)
    max_length: int = Field(default=120, ge=24, le=1000)


class SuccessData(BaseModel):
    result: str


class ErrorData(BaseModel):
    code: str
    message: str
    details: dict[str, Any] | list[Any] = Field(default_factory=dict)


class MetaData(BaseModel):
    request_id: str
    capability: str
    elapsed_ms: int


class CapabilityRunSuccess(BaseModel):
    ok: bool = True
    data: SuccessData
    meta: MetaData


class CapabilityRunError(BaseModel):
    ok: bool = False
    error: ErrorData
    meta: MetaData
