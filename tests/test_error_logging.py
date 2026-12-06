"""Tests for structured error reporting in CLI entrypoints."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pydantic import ValidationError

from src import agent_orchestrator, repo_audit


def _build_validation_error(model_cls, payload: dict) -> ValidationError:
    """Construct a real Pydantic ValidationError for testing error paths."""
    try:
        model_cls(**payload)
    except ValidationError as exc:
        return exc
    raise AssertionError("Expected ValidationError to be raised")


def test_agent_orchestrator_records_unexpected_failure(monkeypatch, capsys) -> None:
    """Verifies unexpected errors in agent_orchestrator.main() return exit code 1 and log."""
    monkeypatch.setattr(
        agent_orchestrator.argparse.ArgumentParser,
        "parse_args",
        lambda self, *args, **kwargs: SimpleNamespace(task="test task", model="test-model"),
    )

    def fail(*args, **kwargs):
        raise RuntimeError("simulated orchestration failure")

    monkeypatch.setattr(agent_orchestrator, "run_agent_orchestrator", fail)
    with patch.object(agent_orchestrator.logger, "exception") as log_exception:
        assert agent_orchestrator.main() == 1
        log_exception.assert_called_once()

    captured = capsys.readouterr()
    assert "simulated orchestration failure" in captured.err


def test_agent_orchestrator_records_validation_failure(monkeypatch, capsys) -> None:
    """Verifies schema validation errors in agent_orchestrator.main() return exit code 2."""
    validation_err = _build_validation_error(
        agent_orchestrator.OrchestratorRequest,
        {"task_description": "   ", "model": "gemini-2.5-flash"},
    )
    monkeypatch.setattr(
        agent_orchestrator.argparse.ArgumentParser,
        "parse_args",
        lambda self, *args, **kwargs: SimpleNamespace(task="   ", model="gemini-2.5-flash"),
    )

    def raise_validation(*args, **kwargs):
        raise validation_err

    monkeypatch.setattr(agent_orchestrator, "run_agent_orchestrator", raise_validation)
    with patch.object(agent_orchestrator.logger, "warning") as log_warning:
        assert agent_orchestrator.main() == 2
        log_warning.assert_called_once()

    captured = capsys.readouterr()
    assert "Input validation error" in captured.err


def test_repository_audit_records_unexpected_failure(monkeypatch, capsys) -> None:
    """Verifies unexpected errors in repo_audit.main() return exit code 1 and log."""
    monkeypatch.setattr(
        repo_audit.argparse.ArgumentParser,
        "parse_args",
        lambda self, *args, **kwargs: SimpleNamespace(target=Path("src"), model="test-model"),
    )

    def fail(*args, **kwargs):
        raise RuntimeError("simulated audit failure")

    monkeypatch.setattr(repo_audit, "audit_repository", fail)
    with patch.object(repo_audit.logger, "exception") as log_exception:
        assert repo_audit.main() == 1
        log_exception.assert_called_once()

    captured = capsys.readouterr()
    assert "simulated audit failure" in captured.err


def test_repository_audit_records_validation_failure(monkeypatch, capsys) -> None:
    """Verifies schema validation errors in repo_audit.main() return exit code 2."""
    validation_err = _build_validation_error(
        repo_audit.RepoAuditRequest,
        {"target_path": Path("src"), "model": "bad model!"},
    )
    monkeypatch.setattr(
        repo_audit.argparse.ArgumentParser,
        "parse_args",
        lambda self, *args, **kwargs: SimpleNamespace(target=Path("src"), model="bad model!"),
    )

    def raise_validation(*args, **kwargs):
        raise validation_err

    monkeypatch.setattr(repo_audit, "audit_repository", raise_validation)
    with patch.object(repo_audit.logger, "warning") as log_warning:
        assert repo_audit.main() == 2
        log_warning.assert_called_once()

    captured = capsys.readouterr()
    assert "Input validation error" in captured.err
