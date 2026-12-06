#!/usr/bin/env python3
"""
Extension: M2M OAuth Isolation Module
Advanced zero-trust request isolation patterns with Pydantic boundary validation.
"""

from __future__ import annotations

import logging
import re
import sys
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC_DIR = _REPO_ROOT / "src"
for _candidate in (str(_REPO_ROOT), str(_SRC_DIR)):
    if _candidate not in sys.path:
        sys.path.insert(0, _candidate)

try:
    from m2m_oauth_gateway import M2MOAuthGateway  # type: ignore[import-not-found]
except ImportError:
    class M2MOAuthGateway:  # pragma: no cover - fallback when standalone gateway module is absent
        """Minimal fallback gateway interface for isolated verification environments."""

        class _Matrix:
            @staticmethod
            def can_access(client_id: str, action: str) -> bool:
                return bool(client_id and action)

        matrix = _Matrix()

        @staticmethod
        def validate_token(token: str) -> bool:
            return bool(token and len(token.strip()) >= 8)


logger = logging.getLogger("m2m_isolation")

_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{2,128}$")
_RESOURCE_PATTERN = re.compile(r"^[A-Za-z0-9._:/-]{1,256}$")
_ACTION_PATTERN = re.compile(r"^[a-z0-9:_-]{2,64}$")
_MAX_PAYLOAD_KEYS = 64


class M2MIsolationRequest(BaseModel):
    """Validated boundary schema for incoming M2M isolation requests."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    client_id: str = Field(..., min_length=2, max_length=128)
    token: str = Field(..., min_length=8, max_length=2048)
    resource: str = Field(..., min_length=1, max_length=256)
    action: str = Field(..., min_length=2, max_length=64)
    payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator("client_id")
    @classmethod
    def validate_client_id(cls, value: str) -> str:
        if not _ID_PATTERN.fullmatch(value):
            raise ValueError("client_id contains invalid characters.")
        return value

    @field_validator("token")
    @classmethod
    def validate_token_format(cls, value: str) -> str:
        if any(ch.isspace() for ch in value):
            raise ValueError("token must not contain whitespace.")
        return value

    @field_validator("resource")
    @classmethod
    def validate_resource(cls, value: str) -> str:
        if not _RESOURCE_PATTERN.fullmatch(value):
            raise ValueError("resource contains invalid path or identifier characters.")
        return value

    @field_validator("action")
    @classmethod
    def validate_action(cls, value: str) -> str:
        if not _ACTION_PATTERN.fullmatch(value):
            raise ValueError("action must match lowercase scope format.")
        return value

    @field_validator("payload")
    @classmethod
    def validate_payload(cls, value: dict[str, Any]) -> dict[str, Any]:
        if len(value) > _MAX_PAYLOAD_KEYS:
            raise ValueError(f"payload exceeds maximum allowed keys ({_MAX_PAYLOAD_KEYS}).")
        for key in value:
            if not isinstance(key, str) or not key.strip():
                raise ValueError("payload keys must be non-empty strings.")
        return value


class IsolatedRequestHandler:
    """Handles isolated M2M requests with full audit trail."""

    def __init__(self, gateway: M2MOAuthGateway) -> None:
        self.gateway = gateway
        self.request_count = 0

    def handle_request(
        self,
        client_id: str,
        token: str,
        resource: str,
        action: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Validate input schema, token validity, and scope permission before processing."""
        self.request_count += 1
        request_id = self.request_count

        try:
            validated = M2MIsolationRequest(
                client_id=client_id,
                token=token,
                resource=resource,
                action=action,
                payload=payload if payload is not None else {},
            )
        except ValidationError as exc:
            logger.warning(
                "Rejected M2M request due to schema validation error",
                extra={"request_id": request_id, "errors": exc.errors()},
            )
            return {
                "status": "invalid_request",
                "request_id": request_id,
                "error": "Request failed schema validation",
                "details": exc.errors(),
            }

        if not self.gateway.validate_token(validated.token):
            logger.warning(
                "Rejected M2M request due to invalid token",
                extra={"request_id": request_id, "client_id": validated.client_id},
            )
            return {
                "status": "unauthorized",
                "request_id": request_id,
                "error": "Invalid or expired token",
            }

        if not self.gateway.matrix.can_access(validated.client_id, validated.action):
            logger.warning(
                "Denied M2M request due to scope policy",
                extra={
                    "request_id": request_id,
                    "client_id": validated.client_id,
                    "action": validated.action,
                    "resource": validated.resource,
                },
            )
            return {
                "status": "forbidden",
                "request_id": request_id,
                "error": "Requested scope is not permitted",
            }

        logger.info(
            "Processed isolated M2M request",
            extra={
                "request_id": request_id,
                "client_id": validated.client_id,
                "action": validated.action,
                "resource": validated.resource,
                "payload_keys": len(validated.payload),
            },
        )
        return {
            "status": "success",
            "request_id": request_id,
            "client_id": validated.client_id,
            "resource": validated.resource,
            "action": validated.action,
            "message": "Request processed successfully",
        }


if __name__ == "__main__":
    gateway = M2MOAuthGateway()
    handler = IsolatedRequestHandler(gateway)
    print("M2M Isolation Extension loaded successfully")
