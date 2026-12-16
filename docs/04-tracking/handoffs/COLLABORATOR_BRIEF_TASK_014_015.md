# Collaborator Brief: `TASK-014` & `TASK-015` — Dynamic Masking Engine

**Assigned To:** `harshithadonthireddy07-rgb`  
**Tasks Covered:** `TASK-014`, `TASK-015`  
**Branch to Create:** `feature/masking-engine`  
**Status:** COMPLETED. Merged to `main` on 2026-12-16 (PR #1). `pytest tests/unit/test_masking_engine.py` — 18 passed.  
**Do You Need to Read Other Docs?** No — everything you need is in this file.

---

## 1. Quick Setup (Do This First)

1. Pull the latest `main` branch and create your feature branch:
   ```powershell
   git checkout main
   git pull origin main
   git checkout -b feature/masking-engine
   ```
2. Create/activate your Python virtual environment (if not already active) and install dev dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements-dev.txt
   ```
3. Verify the existing tests and linter pass before you start:
   ```powershell
   ruff check .
   pytest -v
   ```

---

## 2. Files You Will Create (Do Not Edit Other Files)

1. `backend/app/services/masking_engine.py` — Your implementation of all masking functions.
2. `tests/unit/test_masking_engine.py` — Your unit tests covering every method and edge case.

> **Important:** Keep your work strictly inside these two files so there are zero merge conflicts with other teammates.

---

## 3. Exact Function Contract You Must Follow

Other backend modules will call your `mask_value` function with this exact signature:

```python
from typing import Any

def mask_value(
    value: Any,
    method: str,
    params: dict[str, Any] | None = None,
    hmac_secret: str | None = None,
) -> Any:
    """Transform a single cell value according to the configured masking method."""
```

### Supported `method` Values

| `method` | Behavior | Example Input -> Output |
| :--- | :--- | :--- |
| `"ALLOW"` | Return `value` unchanged. | `"Anita Rao"` -> `"Anita Rao"` |
| `"REDACT"` | Return `"REDACTED"` (if `value` is not `None`). | `"Anita Rao"` -> `"REDACTED"` |
| `"PARTIAL_MASK"` | Mask based on `params["type"]` (`"phone"`, `"card"`, `"email"`). | See Section 4 below |
| `"HMAC_PSEUDONYM"` | Keyed HMAC-SHA-256 pseudonym token (`"ps_<16 hex chars>"`). | `"9876543210"` -> `"ps_a1b2c3d4e5f60718"` |
| `"NUMERIC_BUCKET"` | Map numeric value into a range bucket string. | `45200.50` -> `"10000-50000"` |
| `"NUMERIC_ROUND"` | Round numeric value to nearest configured step/precision. | `45200.50` -> `45000` |

If an unknown `method` is passed, raise `ValueError(f"Unsupported masking method: {method}")`.

---

## 4. Detailed Rules & Edge Cases

### Rule A: `None` (`NULL`) Handling
- If `value is None`, **always return `None`** immediately for every method.

### Rule B: `PARTIAL_MASK` (`TASK-014`)
Check `mask_type = (params or {}).get("type", "default")`:
1. **`"phone"`**:
   - Strip spaces/dashes to inspect digits, or preserve length if simple: keep **first 2** and **last 2** characters, mask the middle with `X`.
   - Example: `"9876543210"` -> `"98XXXXXX10"`.
   - Edge case: if string length `<= 4`, return `"X" * len(s)` (never crash).
2. **`"card"`**:
   - Strip spaces/dashes to get digits; if length >= 8, keep **first 4** and **last 4** digits formatted as `XXXX-XXXX-XXXX-XXXX` (for 16-digit cards: `"4111-XXXX-XXXX-1111"`).
   - Edge case: if shorter than 8 digits, return `"REDACTED"` or mask all digits with `X` (never crash).
3. **`"email"`**:
   - Split on `"@"`. Keep first character of local part + `"***@"` + domain.
   - Example: `"anita.rao@bank.com"` -> `"a***@bank.com"`.
   - Edge case: if `"@"` is missing or local part is empty, return `"REDACTED"`.
4. **`"default"`** (fallback if `type` is omitted):
   - Return `"REDACTED"`.

### Rule C: `HMAC_PSEUDONYM` (`TASK-014`)
- **NEVER** use plain `hashlib.sha256` without a key, and **NEVER** hardcode a secret key.
- Require `hmac_secret` to be a non-empty string; if missing/empty, raise `ValueError("hmac_secret is required for HMAC_PSEUDONYM")`.
- Compute:
  ```python
  digest = hmac.new(
      hmac_secret.encode("utf-8"),
      str(value).encode("utf-8"),
      hashlib.sha256,
  ).hexdigest()[:16]
  return f"ps_{digest}"
  ```
- Same input + same `hmac_secret` must always produce the same output; different `hmac_secret` must produce a different output.

### Rule D: `NUMERIC_BUCKET` (`TASK-015`)
- Convert `value` to `float(value)` (if conversion fails, raise `ValueError` or return `"REDACTED"` — document your choice and test it; returning `"REDACTED"` for non-numeric strings is safer).
- Check `params`:
  - Support `params.get("buckets")`: a list of `[min_val, max_val, label]` or numeric boundaries (e.g. `[0, 10000, 50000, 100000]`).
  - If `buckets` is not provided, use sensible default step bucketing via `step = (params or {}).get("step", 10000)`:
    - Example for `step=10000`: `45200.50` -> `"40000-50000"`.
  - Handle negative numbers cleanly.

### Rule E: `NUMERIC_ROUND` (`TASK-015`)
- Convert `value` to `float(value)` (safe fallback `"REDACTED"` if non-numeric).
- Use `nearest = (params or {}).get("nearest", 1000)`:
  - Example: `round(val / nearest) * nearest` -> `45200.50` with `nearest=1000` becomes `45000` (return `int` if `nearest >= 1` and whole, or `float`).

---

## 5. Testing & Pre-PR Checklist

Write tests in `tests/unit/test_masking_engine.py` covering:
- `ALLOW`, `REDACT`, `PARTIAL_MASK` (`phone`, `card`, `email`, short strings, missing `@`),
- `HMAC_PSEUDONYM` (deterministic output, different key -> different output, missing key raises `ValueError`),
- `NUMERIC_BUCKET` and `NUMERIC_ROUND` (normal, `0`, negative, non-numeric string),
- `None` returns `None` for all methods,
- Unknown method raises `ValueError`.

Before pushing your branch and opening a Pull Request to `main`:
```powershell
ruff check .
pytest tests/unit/test_masking_engine.py -v
```
Both commands **must** pass with 0 errors.
