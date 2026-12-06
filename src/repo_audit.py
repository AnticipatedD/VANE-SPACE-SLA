#!/usr/bin/env python3
"""Automated repository code health auditor using Google Gemini."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import sys

import structlog
from google import genai
from google.genai import types
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

logger = structlog.get_logger(__name__)

IGNORED_DIRS: set[str] = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    "dist",
    "build",
}
MAX_FILE_BYTES: int = 500_000  # 500 KB limit per file
_MODEL_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{1,127}$")
_DEFAULT_TARGET = "src"
_DEFAULT_MODEL = "gemini-2.5-flash"


class RepoAuditRequest(BaseModel):
    """Validated input schema for repository health auditing."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", arbitrary_types_allowed=True)

    target_path: Path = Field(
        default=Path(_DEFAULT_TARGET),
        description="Path to directory or package to audit.",
    )
    model: str = Field(
        default=_DEFAULT_MODEL,
        min_length=2,
        max_length=128,
        description="Gemini model identifier.",
    )
    max_file_bytes: int = Field(
        default=MAX_FILE_BYTES,
        ge=1024,
        le=5_000_000,
        description="Maximum size in bytes for individual source files.",
    )

    @field_validator("target_path")
    @classmethod
    def validate_target_path(cls, value: Path) -> Path:
        """Validate target path exists and is a directory."""
        if not str(value).strip():
            raise ValueError("target_path must not be empty.")
        resolved = value.resolve()
        if not resolved.exists():
            raise FileNotFoundError(f"Target path '{value}' does not exist.")
        if not resolved.is_dir():
            raise ValueError(f"Target path '{value}' must be a directory.")
        return resolved

    @field_validator("model")
    @classmethod
    def validate_model_name(cls, value: str) -> str:
        """Enforce a valid model identifier string."""
        if not _MODEL_PATTERN.fullmatch(value):
            raise ValueError("model must be a valid model identifier string.")
        return value


def collect_python_files(target_dir: Path, max_file_bytes: int = MAX_FILE_BYTES) -> dict[Path, str]:
    """Recursively collect readable Python source files within target_dir."""
    collected: dict[Path, str] = {}

    for root, dirs, files in os.walk(target_dir, followlinks=False):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        for file in files:
            if file.endswith(".py"):
                path = Path(root) / file
                try:
                    if path.is_symlink():
                        collected[path] = "# [File skipped: symbolic link]"
                        continue
                    if path.stat().st_size > max_file_bytes:
                        collected[path] = "# [File skipped: exceeds maximum size limit]"
                        continue
                    collected[path] = path.read_text(encoding="utf-8")
                except (UnicodeDecodeError, OSError) as exc:
                    collected[path] = f"# [Error reading file: {exc}]"

    return collected


def build_audit_prompt(file_contents: dict[Path, str]) -> str:
    """Format collected files into clean Markdown context."""
    sections: list[str] = [
        "Perform a rigorous code health and structural audit on the following repository source files.",
        "Identify potential bottlenecks, type-hint compliance, and structural improvements.\n",
    ]
    for path, code in file_contents.items():
        sections.append(f"### File: `{path.as_posix()}`\n```python\n{code}\n```\n")
    return "\n".join(sections)


def audit_repository(
    target_path: Path,
    model: str = _DEFAULT_MODEL,
    client: genai.Client | None = None,
) -> None:
    """Executes the repository health check with streaming output."""
    request = RepoAuditRequest(target_path=target_path, model=model)

    files = collect_python_files(request.target_path, max_file_bytes=request.max_file_bytes)
    if not files:
        print("No Python files found to audit.")
        return

    prompt = build_audit_prompt(files)
    if client is None:
        client = genai.Client()

    print(f"Auditing {len(files)} files with model '{request.model}'...\n")
    print("=== Automated Repository Health Report ===\n")

    response_stream = client.models.generate_content_stream(
        model=request.model,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.2,
        ),
    )
    for chunk in response_stream:
        if chunk.text:
            print(chunk.text, end="", flush=True)
    print("\n")


def _build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser."""
    parser = argparse.ArgumentParser(description="Audit repository source code via Gemini.")
    parser.add_argument(
        "target",
        nargs="?",
        default=Path(_DEFAULT_TARGET),
        type=Path,
        help="Path to directory or package to audit (default: 'src')",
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
        audit_repository(args.target, model=args.model)
        return 0
    except ValidationError as exc:
        logger.warning("Invalid audit parameters", errors=exc.errors())
        print(f"Input validation error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        logger.exception("Repository audit failed", error=str(exc))
        print(f"Audit failure: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
