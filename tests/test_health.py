"""Health-check tests for the M2M OAuth gateway."""

import json

from m2m_oauth_gateway import health_check, main


def test_health_check_reports_ok_when_signing_key_is_configured(monkeypatch):
    """Verifies health_check returns ok when M2M_SIGNING_KEY is non-empty."""
    monkeypatch.setenv("M2M_SIGNING_KEY", "test-only-signing-key")

    assert health_check() == {
        "status": "ok",
        "checks": {"m2m_signing_key": "configured"},
    }


def test_health_check_reports_error_when_signing_key_is_missing(monkeypatch):
    """Verifies health_check returns error when M2M_SIGNING_KEY is unset."""
    monkeypatch.delenv("M2M_SIGNING_KEY", raising=False)

    assert health_check() == {
        "status": "error",
        "checks": {"m2m_signing_key": "missing"},
    }


def test_health_check_reports_error_when_signing_key_is_blank(monkeypatch):
    """Verifies blank or whitespace-only M2M_SIGNING_KEY fails health check."""
    monkeypatch.setenv("M2M_SIGNING_KEY", "   ")

    result = health_check()
    assert result["status"] == "error"
    assert result["checks"]["m2m_signing_key"] in {"missing", "invalid"}


def test_health_cli_emits_json_and_returns_success(monkeypatch, capsys):
    """Verifies CLI main() outputs valid JSON and exits 0 when configured."""
    monkeypatch.setenv("M2M_SIGNING_KEY", "a-test-signing-key-for-health-probe")
    assert main() == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "ok"
    assert payload["checks"]["m2m_signing_key"] == "configured"


def test_health_cli_returns_failure_when_signing_key_is_missing(monkeypatch, capsys):
    """Verifies CLI main() exits 1 and reports error JSON when key is missing."""
    monkeypatch.delenv("M2M_SIGNING_KEY", raising=False)
    assert main() == 1
    assert json.loads(capsys.readouterr().out)["status"] == "error"
