"""Pydantic request models with strict input bounds."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

IDEMPOTENCY_KEY_PATTERN = r"^[\x21-\x7e]{1,128}$"  # visible ASCII, no whitespace
EVENT_TYPE_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._:\-]{0,127}$"


class RagQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=1, max_length=500)
    top_k: int = Field(4, ge=1, le=8)
    mode: Literal["hybrid", "lexical", "vector"] = "hybrid"

    @field_validator("query")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("query must not be blank")
        return v


class SignDemoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_type: str = Field(..., pattern=EVENT_TYPE_PATTERN)
    idempotency_key: str = Field(..., pattern=IDEMPOTENCY_KEY_PATTERN)
    source_system: str = Field("ops-hub-ui", min_length=1, max_length=64)
    payload: dict[str, Any] = Field(default_factory=dict)


class IngestBody(BaseModel):
    """Shape of the (already HMAC-verified) JSON body accepted by /api/webhooks/ingest."""

    model_config = ConfigDict(extra="ignore")

    event_type: str = Field(..., pattern=EVENT_TYPE_PATTERN)
    source_system: str = Field("unknown", min_length=1, max_length=64)
    payload: dict[str, Any] = Field(default_factory=dict)
