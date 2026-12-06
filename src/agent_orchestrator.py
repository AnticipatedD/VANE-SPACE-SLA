#!/usr/bin/env python3
"""Multi-agent orchestration pipeline using Google Gemini."""

from __future__ import annotations

import argparse
import re
import sys

import structlog
from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

logger = structlog.get_logger(__name__)

_MODEL_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{1,127}$")
_DEFAULT_TASK = (
    "Deploy a real-time zero-trust validation loop for ARM64 node telemetry."
)
_DEFAULT_MODEL = "gemini-2.5-flash"


class OrchestratorRequest(BaseModel):
    """Validated input schema for multi-agent orchestration."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    task_description: str = Field(
        default=_DEFAULT_TASK,
        min_length=3,
        max_length=4000,
        description="Task description for the agent pipeline.",
    )
    model: str = Field(
        default=_DEFAULT_MODEL,
        min_length=2,
        max_length=128,
        description="Gemini model identifier.",
    )

    @field_validator("task_description")
    @classmethod
    def validate_task_description(cls, value: str) -> str:
        """Reject blank or control-character-only task descriptions."""
        cleaned = " ".join(value.split())
        if not cleaned or any(ord(ch) < 32 and ch not in ("\n", "\t") for ch in value):
            raise ValueError("task_description must contain printable non-empty text.")
        return cleaned

    @field_validator("model")
    @classmethod
    def validate_model_name(cls, value: str) -> str:
        """Enforce a safe model identifier format."""
        if not _MODEL_PATTERN.fullmatch(value):
            raise ValueError("model must be a valid model identifier string.")
        return value


def run_agent_phase(
    client: genai.Client,
    model: str,
    system_instruction: str,
    user_input: str,
    phase_header: str,
) -> str:
    """Execute a single agent streaming phase with system instructions."""
    print(phase_header)
    output_parts: list[str] = []

    response_stream = client.models.generate_content_stream(
        model=model,
        contents=user_input,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.3,
        ),
    )

    for chunk in response_stream:
        if chunk.text:
            print(chunk.text, end="", flush=True)
            output_parts.append(chunk.text)

    print("\n\n" + "=" * 40 + "\n")
    return "".join(output_parts)


def run_agent_orchestrator(
    task_description: str,
    model: str = _DEFAULT_MODEL,
    client: genai.Client | None = None,
) -> None:
    """Orchestrates multi-phase architecture and security analysis."""
    validated = OrchestratorRequest(task_description=task_description, model=model)

    if client is None:
        client = genai.Client()

    # Phase 1: Code Architect
    architect_system = (
        "You are an expert Code Architect specializing in deterministic AI governance "
        "and mobile edge systems. Provide precise architectural implementation strategies."
    )
    architect_plan = run_agent_phase(
        client=client,
        model=validated.model,
        system_instruction=architect_system,
        user_input=f"Objective: {validated.task_description}",
        phase_header=f"=== [Agent 1: Code Architect] (Model: {validated.model}) ===",
    )

    # Phase 2: Security Auditor
    security_system = (
        "You are a Zero-Trust Security Auditor. Review the architectural plan, "
        "evaluate zero-trust telemetry risks, and enforce strict compliance standards."
    )
    run_agent_phase(
        client=client,
        model=validated.model,
        system_instruction=security_system,
        user_input=f"Architectural Plan:\n{architect_plan}",
        phase_header="=== [Agent 2: Security Auditor] ===",
    )


def _build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Multi-agent architectural orchestration via Gemini."
    )
    parser.add_argument(
        "task",
        nargs="?",
        default=_DEFAULT_TASK,
        help="Task description for the agent pipeline",
    )
    parser.add_argument(
        "--model",
        default=_DEFAULT_MODEL,
        help="Gemini model identifier (default: gemini-2.5-flash)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI execution entrypoint."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        run_agent_orchestrator(args.task, model=args.model)
        return 0
    except ValidationError as exc:
        logger.warning("Invalid orchestration input", errors=exc.errors())
        print(f"Input validation error: {exc}", file=sys.stderr)
        return 2
    except APIError as exc:
        error_msg = getattr(exc, "message", None) or str(exc)
        logger.exception("Gemini API orchestration failed", error=error_msg)
        print(f"API Error during orchestration: {error_msg}", file=sys.stderr)
        return 1
    except Exception as exc:
        logger.exception("Unexpected orchestration failure", error=str(exc))
        print(f"Orchestration failure: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
