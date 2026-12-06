import pytest
from pydantic import ValidationError

from config import Settings


def test_settings_load():
    """Verifies M2M_SIGNING_KEY maps cleanly to m2m_signing_key."""
    s = Settings(M2M_SIGNING_KEY="test_key")
    assert s.m2m_signing_key == "test_key"


def test_settings_loads_from_environment(monkeypatch):
    """Verifies environment variable resolution for M2M_SIGNING_KEY."""
    monkeypatch.setenv("M2M_SIGNING_KEY", "env_test_signing_key_123456")
    s = Settings()
    assert s.m2m_signing_key == "env_test_signing_key_123456"


def test_settings_rejects_empty_signing_key():
    """Ensures blank or missing signing keys fail validation."""
    with pytest.raises((ValidationError, ValueError)):
        Settings(M2M_SIGNING_KEY="")
