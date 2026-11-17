"""
Unit tests for secret sanitization and credential guarding in memory storage.
"""

from omniforge_engine.memory import SecretSanitizer


def test_sanitize_api_keys():
    text_with_keys = (
        "Configured keys:\n"
        "OpenAI: sk-proj-1234567890abcdef1234567890abcdef\n"
        "Google: AIzaSyA1B2C3D4E5F6G7H8I9J0K1L2M3N4O5P6Q\n"
        "Anthropic: sk-ant-api03-abcdef1234567890abcdef1234567890\n"
        "GitHub: ghp_1234567890abcdef1234567890abcdef12\n"
    )

    result = SecretSanitizer.sanitize(text_with_keys)

    assert result.redactions_count >= 4
    assert "sk-proj-" not in result.sanitized_text
    assert "AIzaSy" not in result.sanitized_text
    assert "sk-ant-" not in result.sanitized_text
    assert "ghp_" not in result.sanitized_text

    assert "[REDACTED_OPENAI_API_KEY]" in result.sanitized_text
    assert "[REDACTED_GOOGLE_API_KEY]" in result.sanitized_text
    assert "[REDACTED_ANTHROPIC_API_KEY]" in result.sanitized_text
    assert "[REDACTED_GITHUB_TOKEN]" in result.sanitized_text


def test_sanitize_database_passwords():
    raw = "Connect to postgresql://postgres:superSecretP@ss123@db.prod.internal:5432/omniforge"
    result = SecretSanitizer.sanitize(raw)

    assert result.redactions_count == 1
    assert "superSecretP@ss123" not in result.sanitized_text
    assert "postgresql://postgres:[REDACTED_PASSWORD]@db.prod.internal:5432/omniforge" in result.sanitized_text


def test_sanitize_private_keys():
    raw_key = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "MIIEowIBAAKCAQEA0m4HkQeZ1...fake...data...\n"
        "-----END RSA PRIVATE KEY-----\n"
    )
    result = SecretSanitizer.sanitize(raw_key)

    assert result.redactions_count == 1
    assert "BEGIN RSA PRIVATE KEY" not in result.sanitized_text
    assert "[REDACTED_PRIVATE_KEY]" in result.sanitized_text
