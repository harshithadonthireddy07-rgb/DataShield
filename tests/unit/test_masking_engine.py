"""Unit tests for dynamic data masking engine (TASK-014 and TASK-015)."""

import re

import pytest

from backend.app.services.masking_engine import mask_value


@pytest.mark.parametrize(
    "method,params,secret",
    [
        ("ALLOW", None, None),
        ("REDACT", None, None),
        ("PARTIAL_MASK", {"type": "phone"}, None),
        ("PARTIAL_MASK", {"type": "card"}, None),
        ("PARTIAL_MASK", {"type": "email"}, None),
        ("PARTIAL_MASK", None, None),
        ("HMAC_PSEUDONYM", None, "test-secret"),
        ("NUMERIC_BUCKET", None, None),
        ("NUMERIC_ROUND", None, None),
    ],
)
def test_none_returns_none_for_all_methods(
    method: str,
    params: dict | None,
    secret: str | None,
) -> None:
    """NULL (None) input must always return None regardless of masking method."""
    assert mask_value(None, method, params=params, hmac_secret=secret) is None


def test_unknown_method_raises_value_error() -> None:
    """Unsupported or unknown masking methods raise ValueError."""
    with pytest.raises(ValueError, match="Unsupported masking method"):
        mask_value("Anita Rao", "UNKNOWN_METHOD")
    with pytest.raises(ValueError, match="Unsupported masking method"):
        mask_value(None, "DENY")


def test_allow_and_redact() -> None:
    """ALLOW preserves input unchanged; REDACT replaces any non-None value."""
    assert mask_value("Anita Rao", "ALLOW") == "Anita Rao"
    assert mask_value(45200.50, "ALLOW") == 45200.50

    assert mask_value("Anita Rao", "REDACT") == "REDACTED"
    assert mask_value("", "REDACT") == "REDACTED"
    assert mask_value(0, "REDACT") == "REDACTED"


def test_partial_mask_phone() -> None:
    """Phone masking keeps first 2 and last 2 digits and ignores separators and a leading +."""
    assert mask_value("9876543210", "PARTIAL_MASK", {"type": "phone"}) == "98XXXXXX10"
    assert mask_value("98765-43210", "PARTIAL_MASK", {"type": "phone"}) == "98XXXXXX10"
    assert mask_value("98765 43210", "PARTIAL_MASK", {"type": "phone"}) == "98XXXXXX10"
    assert mask_value("+919876543210", "PARTIAL_MASK", {"type": "phone"}) == "91XXXXXXXX10"
    assert mask_value("+91 98765 43210", "PARTIAL_MASK", {"type": "phone"}) == "91XXXXXXXX10"
    assert mask_value("1234", "PARTIAL_MASK", {"type": "phone"}) == "XXXX"
    assert mask_value("12", "PARTIAL_MASK", {"type": "phone"}) == "XX"
    assert mask_value("", "PARTIAL_MASK", {"type": "phone"}) == ""
    assert mask_value("---", "PARTIAL_MASK", {"type": "phone"}) == "REDACTED"
    assert mask_value("+", "PARTIAL_MASK", {"type": "phone"}) == "REDACTED"


def test_partial_mask_card() -> None:
    """Card masking keeps first 4 and last 4 digits and handles short/formatted values."""
    assert mask_value("4111111111111111", "PARTIAL_MASK", {"type": "card"}) == "4111-XXXX-XXXX-1111"
    assert (
        mask_value("4111-1111-1111-1111", "PARTIAL_MASK", {"type": "card"})
        == "4111-XXXX-XXXX-1111"
    )
    assert (
        mask_value("4111 1111 1111 1111", "PARTIAL_MASK", {"type": "card"})
        == "4111-XXXX-XXXX-1111"
    )
    assert mask_value("1234567", "PARTIAL_MASK", {"type": "card"}) == "REDACTED"
    assert mask_value("", "PARTIAL_MASK", {"type": "card"}) == "REDACTED"


def test_partial_mask_email_and_default() -> None:
    """Email masking hides local part after first char; malformed/default returns REDACTED."""
    assert mask_value("anita.rao@bank.com", "PARTIAL_MASK", {"type": "email"}) == "a***@bank.com"
    assert mask_value("a@bank.com", "PARTIAL_MASK", {"type": "email"}) == "a***@bank.com"
    assert mask_value("invalid-email", "PARTIAL_MASK", {"type": "email"}) == "REDACTED"
    assert mask_value("@bank.com", "PARTIAL_MASK", {"type": "email"}) == "REDACTED"
    assert mask_value("anita@", "PARTIAL_MASK", {"type": "email"}) == "REDACTED"
    assert mask_value("", "PARTIAL_MASK", {"type": "email"}) == "REDACTED"

    assert mask_value("sensitive", "PARTIAL_MASK") == "REDACTED"
    assert mask_value("sensitive", "PARTIAL_MASK", {"type": "unknown"}) == "REDACTED"


def test_hmac_pseudonym() -> None:
    """HMAC_PSEUDONYM is keyed, deterministic, and rejects missing/empty secrets."""
    token1 = mask_value("9876543210", "HMAC_PSEUDONYM", hmac_secret="secret-key-1")
    token2 = mask_value("9876543210", "HMAC_PSEUDONYM", hmac_secret="secret-key-1")
    token_other = mask_value("9876543210", "HMAC_PSEUDONYM", hmac_secret="secret-key-2")

    assert re.fullmatch(r"ps_[0-9a-f]{16}", token1)
    assert token1 == token2
    assert token1 != token_other

    with pytest.raises(ValueError, match="hmac_secret"):
        mask_value("9876543210", "HMAC_PSEUDONYM", hmac_secret=None)
    with pytest.raises(ValueError, match="hmac_secret"):
        mask_value("9876543210", "HMAC_PSEUDONYM", hmac_secret="")


def test_numeric_bucket_default_step_and_edge_cases() -> None:
    """NUMERIC_BUCKET supports step bucketing, 0, negative numbers, and non-numeric fallback."""
    assert mask_value(45200.50, "NUMERIC_BUCKET") == "40000-50000"
    assert mask_value("45200.50", "NUMERIC_BUCKET") == "40000-50000"
    assert mask_value(0, "NUMERIC_BUCKET") == "0-10000"
    assert mask_value(-500, "NUMERIC_BUCKET") == "-10000 to 0"
    assert mask_value(-15000, "NUMERIC_BUCKET") == "-20000 to -10000"
    assert mask_value(45200.50, "NUMERIC_BUCKET", {"step": 5000}) == "45000-50000"

    assert mask_value("not-a-number", "NUMERIC_BUCKET") == "REDACTED"
    assert mask_value(True, "NUMERIC_BUCKET") == "REDACTED"
    assert mask_value(float("nan"), "NUMERIC_BUCKET") == "REDACTED"

    with pytest.raises(ValueError, match="step"):
        mask_value(100, "NUMERIC_BUCKET", {"step": 0})


def test_numeric_bucket_configured_ranges_and_boundaries() -> None:
    """NUMERIC_BUCKET supports both boundary lists and [min, max, label] definitions."""
    boundary_params = {"buckets": [0, 10000, 50000, 100000]}
    assert mask_value(-1, "NUMERIC_BUCKET", boundary_params) == "<0"
    assert mask_value(0, "NUMERIC_BUCKET", boundary_params) == "0-10000"
    negative_bounds = {"buckets": [-20000, -10000, 0]}
    assert mask_value(-15000, "NUMERIC_BUCKET", negative_bounds) == "-20000 to -10000"
    assert mask_value(45200.50, "NUMERIC_BUCKET", boundary_params) == "10000-50000"
    assert mask_value(100000, "NUMERIC_BUCKET", boundary_params) == "100000+"

    labeled_params = {
        "buckets": [
            [0, 10000, "LOW"],
            [10000, 50000, "MEDIUM"],
            [50000, None, "HIGH"],
        ]
    }
    assert mask_value(-50, "NUMERIC_BUCKET", labeled_params) == "<0"
    assert mask_value(5000, "NUMERIC_BUCKET", labeled_params) == "LOW"
    assert mask_value(45200.50, "NUMERIC_BUCKET", labeled_params) == "MEDIUM"
    assert mask_value(125000, "NUMERIC_BUCKET", labeled_params) == "HIGH"


def test_numeric_round() -> None:
    """NUMERIC_ROUND rounds to nearest configured step and handles edge cases cleanly."""
    assert mask_value(45200.50, "NUMERIC_ROUND") == 45000
    assert isinstance(mask_value(45200.50, "NUMERIC_ROUND"), int)
    assert mask_value(0, "NUMERIC_ROUND") == 0
    assert mask_value(-4200, "NUMERIC_ROUND") == -4000
    assert mask_value(45200.50, "NUMERIC_ROUND", {"nearest": 500}) == 45000
    assert mask_value(12.345, "NUMERIC_ROUND", {"nearest": 0.1}) == 12.3

    assert mask_value("abc", "NUMERIC_ROUND") == "REDACTED"
    assert mask_value(False, "NUMERIC_ROUND") == "REDACTED"
    assert mask_value(float("inf"), "NUMERIC_ROUND") == "REDACTED"

    with pytest.raises(ValueError, match="nearest"):
        mask_value(100, "NUMERIC_ROUND", {"nearest": -10})


def test_redact_mask_nulls_option() -> None:
    """REDACT with mask_nulls=True masks None to prevent NULL vs non-NULL presence leakage."""
    assert mask_value(None, "REDACT") is None
    assert mask_value(None, "REDACT", params={"mask_nulls": True}) == "REDACTED"


def test_partial_mask_free_text_inline() -> None:
    """PARTIAL_MASK with type='text' masks embedded PII entities inline while preserving context."""
    sample = (
        "Card 5105105184750255 disputed; call +91 9876543210 or 9876543210, "
        "email anita.rao@bank.com. PAN FSRPS0000G, Aadhaar 1234 5678 9012."
    )
    masked = mask_value(sample, "PARTIAL_MASK", {"type": "text"})
    assert "Card 5105-XXXX-XXXX-0255 disputed;" in masked
    assert "91XXXXXXXX10" in masked
    assert "98XXXXXX10" in masked
    assert "a***@bank.com" in masked
    assert "[PAN_REDACTED]" in masked
    assert "[AADHAAR_REDACTED]" in masked
    assert "5105105184750255" not in masked
    assert "9876543210" not in masked
    assert "anita.rao@bank.com" not in masked
    assert "FSRPS0000G" not in masked
    assert "1234 5678 9012" not in masked

    clean = "The staff at the Mumbai branch were very helpful in closing my FD."
    assert mask_value(clean, "PARTIAL_MASK", {"type": "text"}) == clean
    assert mask_value(None, "PARTIAL_MASK", {"type": "text"}) is None
