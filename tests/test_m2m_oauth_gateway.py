import time
from m2m_oauth_gateway import M2MOAuthGateway, ClientCredentials, AccessToken

def test_access_token_active_boundary():
    """Ensures future expiration timestamps are not treated as expired."""
    token = AccessToken("active-sample", expires_at=time.time() + 60)
    assert token.is_expired() is False


def test_m2m_gateway_rejects_disallowed_scope(monkeypatch):
    """Ensures a valid client cannot mint tokens for unauthorized scopes."""
    monkeypatch.setenv("M2M_SIGNING_KEY", "secure-testing-secret-key-distribution-matrices")
    monkeypatch.setenv("M2M_CLIENT_SECRET_TELEMETRY_VALIDATOR", "secret123")
    gateway = M2MOAuthGateway()
    creds = ClientCredentials("telemetry_validator", "secret123")

    denied_token = gateway.generate_token(creds, "admin:delete_all")
    assert denied_token is None


def test_m2m_gateway_rejects_expired_and_tampered_tokens(monkeypatch):
    """Ensures expired or signature-tampered tokens fail validation."""
    import jwt

    monkeypatch.setenv("M2M_SIGNING_KEY", "secure-testing-secret-key-distribution-matrices")
    monkeypatch.setenv("M2M_CLIENT_SECRET_TELEMETRY_VALIDATOR", "secret123")
    gateway = M2MOAuthGateway()
    creds = ClientCredentials("telemetry_validator", "secret123")

    valid_token = gateway.generate_token(creds, "write")
    assert valid_token is not None

    tampered_token = f"{valid_token}tampered"
    assert gateway.validate_token(tampered_token) is False

    expired_token = jwt.encode(
        {
            "iss": getattr(gateway, "issuer", "vane-space-sla-m2m"),
            "sub": "telemetry_validator",
            "scope": "write",
            "exp": time.time() - 30,
        },
        gateway.signing_key,
        algorithm="HS256",
    )
    assert gateway.validate_token(expired_token) is False
