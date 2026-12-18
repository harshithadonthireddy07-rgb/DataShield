"""Dynamic data masking engine for PII and financial confidentiality transforms."""

import hashlib
import hmac
import math
import re
from decimal import Decimal, InvalidOperation
from typing import Any

SUPPORTED_METHODS = frozenset({
    "ALLOW",
    "REDACT",
    "PARTIAL_MASK",
    "HMAC_PSEUDONYM",
    "NUMERIC_BUCKET",
    "NUMERIC_ROUND",
})

def _mask_phone(value: Any) -> str:
    """Keep first 2 and last 2 digits of a phone string; mask the middle with X."""
    raw = str(value).strip()
    if not raw:
        return ""
    digits = "".join(ch for ch in raw if ch.isdigit())
    if not digits:
        return "REDACTED"
    if len(digits) <= 4:
        return "X" * len(digits)
    return f"{digits[:2]}{'X' * (len(digits) - 4)}{digits[-2:]}"


def _mask_card(value: Any) -> str:
    """Keep first 4 and last 4 digits of a card number formatted with dashes."""
    digits = "".join(ch for ch in str(value) if ch.isdigit())
    if len(digits) < 8:
        return "REDACTED"
    first4 = digits[:4]
    last4 = digits[-4:]
    mid_len = len(digits) - 8
    if mid_len == 0:
        return f"{first4}-{last4}"
    mid_groups = ["X" * min(4, mid_len - i) for i in range(0, mid_len, 4)]
    return f"{first4}-{'-'.join(mid_groups)}-{last4}"


def _mask_email(value: Any) -> str:
    """Keep first character of local part and full domain; mask rest of local part."""
    raw = str(value).strip()
    if "@" not in raw:
        return "REDACTED"
    local, domain = raw.split("@", 1)
    if not local or not domain:
        return "REDACTED"
    return f"{local[0]}***@{domain}"


_FREE_TEXT_CARD_RE = re.compile(r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)")
_FREE_TEXT_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_FREE_TEXT_AADHAAR_RE = re.compile(r"(?<!\d)\d{4}[- ]?\d{4}[- ]?\d{4}(?!\d)")
_FREE_TEXT_PHONE_RE = re.compile(r"(?<!\d)(?:\+91[- ]?)?[6-9]\d{9}(?!\d)")
_FREE_TEXT_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")


def _mask_free_text(value: Any) -> str:
    """Mask embedded card, email, Aadhaar, phone, and PAN entities inline within free text."""
    text = str(value)
    text = _FREE_TEXT_CARD_RE.sub(lambda m: _mask_card(m.group(0)), text)
    text = _FREE_TEXT_EMAIL_RE.sub(lambda m: _mask_email(m.group(0)), text)
    text = _FREE_TEXT_AADHAAR_RE.sub("[AADHAAR_REDACTED]", text)
    text = _FREE_TEXT_PHONE_RE.sub(lambda m: _mask_phone(m.group(0)), text)
    text = _FREE_TEXT_PAN_RE.sub("[PAN_REDACTED]", text)
    return text


def _partial_mask(value: Any, params: dict[str, Any]) -> str:
    """Dispatch PARTIAL_MASK according to params['type']."""
    raw_type = params.get("type", "default")
    mask_type = str(raw_type).lower() if raw_type is not None else "default"
    if mask_type == "phone":
        return _mask_phone(value)
    if mask_type == "card":
        return _mask_card(value)
    if mask_type == "email":
        return _mask_email(value)
    if mask_type == "text":
        return _mask_free_text(value)
    return "REDACTED"


def _hmac_pseudonym(value: Any, hmac_secret: str | None) -> str:
    """Compute keyed HMAC-SHA-256 pseudonym token prefixed with 'ps_'."""
    if not isinstance(hmac_secret, str) or not hmac_secret:
        raise ValueError("hmac_secret is required for HMAC_PSEUDONYM")
    digest = hmac.new(
        hmac_secret.encode("utf-8"),
        str(value).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:16]
    return f"ps_{digest}"


def _to_finite_float(value: Any) -> float | None:
    """Safely convert value to a finite float, returning None for non-numeric inputs."""
    if isinstance(value, bool):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num):
        return None
    return num


def _format_bound(num: float) -> str:
    """Format numeric bucket boundary cleanly without trailing .0 on integers."""
    if num == 0:
        return "0"
    return str(int(num)) if num.is_integer() else f"{num:g}"


def _format_range(lower: float, upper: float) -> str:
    """Join bucket bounds so a negative side cannot be read as a double minus."""
    lo = _format_bound(lower)
    hi = _format_bound(upper)
    if lower < 0 or upper < 0:
        return f"{lo} to {hi}"
    return f"{lo}-{hi}"


def _bucket_from_ranges(num: float, buckets: list[Any]) -> str:
    """Map num using either [min, max, label] tuples or sorted numeric boundary list."""
    if not buckets:
        raise ValueError("buckets must not be empty")

    first = buckets[0]
    if isinstance(first, (list, tuple)):
        min_bounds: list[float] = []
        max_bounds: list[float] = []
        for entry in buckets:
            if not isinstance(entry, (list, tuple)) or len(entry) != 3:
                raise ValueError("Range bucket entries must be [min_val, max_val, label]")
            min_val, max_val, label = entry
            lo = None if min_val is None else _to_finite_float(min_val)
            hi = None if max_val is None else _to_finite_float(max_val)
            if (min_val is not None and lo is None) or (max_val is not None and hi is None):
                raise ValueError("Bucket range bounds must be numeric or None")
            if lo is not None:
                min_bounds.append(lo)
            if hi is not None:
                max_bounds.append(hi)
            if (lo is None or num >= lo) and (hi is None or num < hi):
                return str(label)

        if min_bounds and num < min(min_bounds):
            return f"<{_format_bound(min(min_bounds))}"
        if max_bounds and num >= max(max_bounds):
            return f"{_format_bound(max(max_bounds))}+"
        return "REDACTED"

    boundaries = [_to_finite_float(b) for b in buckets]
    if any(b is None for b in boundaries):
        raise ValueError("Numeric boundary list must contain only finite numbers")
    sorted_bounds = sorted(b for b in boundaries if b is not None)
    if num < sorted_bounds[0]:
        return f"<{_format_bound(sorted_bounds[0])}"
    for idx in range(len(sorted_bounds) - 1):
        lo, hi = sorted_bounds[idx], sorted_bounds[idx + 1]
        if lo <= num < hi:
            return _format_range(lo, hi)
    return f"{_format_bound(sorted_bounds[-1])}+"


def _numeric_bucket(value: Any, params: dict[str, Any]) -> str:
    """Map a numeric value into a configured bucket range or fixed-step interval."""
    num = _to_finite_float(value)
    if num is None:
        return "REDACTED"

    buckets = params.get("buckets")
    if buckets is not None:
        if not isinstance(buckets, (list, tuple)):
            raise ValueError("buckets must be a list or tuple")
        return _bucket_from_ranges(num, list(buckets))

    step = _to_finite_float(params.get("step", 10000))
    if step is None or step <= 0:
        raise ValueError("step must be a positive number")

    lower = math.floor(num / step) * step
    upper = lower + step
    return _format_range(lower, upper)


def _numeric_round(value: Any, params: dict[str, Any]) -> int | float | str:
    """Round a numeric value to the nearest configured step/precision."""
    num = _to_finite_float(value)
    if num is None:
        return "REDACTED"

    raw_nearest = params.get("nearest", 1000)
    nearest_float = _to_finite_float(raw_nearest)
    if nearest_float is None or nearest_float <= 0:
        raise ValueError("nearest must be a positive number")

    try:
        dec_val = Decimal(str(num))
        dec_nearest = Decimal(str(raw_nearest))
        rounded_dec = round(dec_val / dec_nearest) * dec_nearest
        rounded_float = float(rounded_dec)
    except (InvalidOperation, ValueError):
        rounded_float = round(num / nearest_float) * nearest_float

    if rounded_float == 0:
        return 0 if nearest_float >= 1 else 0.0
    if nearest_float >= 1 and rounded_float.is_integer():
        return int(rounded_float)
    return rounded_float


def mask_value(
    value: Any,
    method: str,
    params: dict[str, Any] | None = None,
    hmac_secret: str | None = None,
) -> Any:
    """Transform a single cell value according to the configured masking method."""
    if method not in SUPPORTED_METHODS:
        raise ValueError(f"Unsupported masking method: {method}")

    cfg = params or {}

    if value is None:
        if method == "REDACT" and cfg.get("mask_nulls"):
            return "REDACTED"
        return None

    if method == "ALLOW":
        return value
    if method == "REDACT":
        return "REDACTED"
    if method == "PARTIAL_MASK":
        return _partial_mask(value, cfg)
    if method == "HMAC_PSEUDONYM":
        return _hmac_pseudonym(value, hmac_secret)
    if method == "NUMERIC_BUCKET":
        return _numeric_bucket(value, cfg)
    if method == "NUMERIC_ROUND":
        return _numeric_round(value, cfg)

    raise ValueError(f"Unsupported masking method: {method}")
