"""Deterministic in-memory security verification for candidate masking policies."""

from dataclasses import dataclass
from typing import Any

from backend.app.services.masking_engine import SUPPORTED_METHODS, mask_value
from backend.app.services.policy_engine import PolicyRule, evaluate_column_policy

_VERIFICATION_SAMPLES: dict[str, Any] = {
    "phone": "9876543210",
    "card": "4111111111111111",
    "email": "anita.rao@bank.com",
    "text": "Card 5105105184750255; call 9876543210; PAN FSRPS0000G",
    "numeric": 45200.50,
}


@dataclass(frozen=True)
class VerificationCheck:
    """Single deterministic check result for a candidate policy."""

    name: str
    status: str  # PASS | WARN | FAIL
    detail: str


@dataclass(frozen=True)
class PolicyVerificationResult:
    """Aggregated verification result and synthetic preview for a candidate policy."""

    passed: bool
    checks: list[VerificationCheck]
    preview: dict[str, Any]


def _pick_sample_key(method: str | None, params: dict[str, Any], target_value: str) -> str:
    """Select the most representative synthetic sample for the candidate policy."""
    if method in {"NUMERIC_BUCKET", "NUMERIC_ROUND"}:
        return "numeric"
    if method == "PARTIAL_MASK":
        mask_type = str(params.get("type", "")).lower()
        if mask_type in _VERIFICATION_SAMPLES:
            return mask_type
    lowered = target_value.lower()
    if "card" in lowered:
        return "card"
    if "email" in lowered:
        return "email"
    if "ticket_text" in lowered or "remarks" in lowered or "notes" in lowered:
        return "text"
    return "phone"


def verify_candidate_policy(
    *,
    role_name: str,
    target_type: str,
    target_value: str,
    action: str,
    method: str | None,
    params: dict[str, Any],
    priority: int = 100,
    enabled: bool = True,
    hmac_secret: str = "verify-preview-secret",
) -> PolicyVerificationResult:
    """Run deterministic security checks on a candidate policy before activation."""
    checks: list[VerificationCheck] = []
    preview: dict[str, Any] = {}

    # 1. Auditor isolation check
    if role_name == "auditor" and action == "ALLOW":
        checks.append(
            VerificationCheck(
                name="Auditor Isolation",
                status="FAIL",
                detail="Auditor role must not be granted ALLOW access to target data.",
            )
        )
    else:
        checks.append(
            VerificationCheck(
                name="Auditor Isolation",
                status="PASS",
                detail="Role boundary respected (Auditor has no unmasked data access).",
            )
        )

    # 2. Masking execution & non-leakage check
    sample_key = _pick_sample_key(method, params, target_value)
    sample_input = _VERIFICATION_SAMPLES[sample_key]
    if action == "MASK":
        if not method or method not in SUPPORTED_METHODS or method == "ALLOW":
            checks.append(
                VerificationCheck(
                    name="Masking Transform",
                    status="FAIL",
                    detail=f"Invalid or missing masking method '{method}' for action MASK.",
                )
            )
        else:
            try:
                masked_output = mask_value(
                    sample_input,
                    method,
                    params=params,
                    hmac_secret=hmac_secret,
                )
                null_output = mask_value(
                    None,
                    method,
                    params=params,
                    hmac_secret=hmac_secret,
                )
                leaked = str(sample_input) == str(masked_output)
                if leaked:
                    checks.append(
                        VerificationCheck(
                            name="Masking Transform",
                            status="FAIL",
                            detail=f"Method '{method}' returned unmasked sample input.",
                        )
                    )
                else:
                    checks.append(
                        VerificationCheck(
                            name="Masking Transform",
                            status="PASS",
                            detail=(
                                f"{method} transformed synthetic '{sample_key}' "
                                f"and handled NULL -> {null_output!r}."
                            ),
                        )
                    )
                    preview = {"sample_type": sample_key, "masked_output": masked_output}
            except Exception as exc:
                checks.append(
                    VerificationCheck(
                        name="Masking Transform",
                        status="FAIL",
                        detail=f"Masking transform raised an error: {exc}",
                    )
                )
    elif action == "DENY":
        checks.append(
            VerificationCheck(
                name="Masking Transform",
                status="PASS",
                detail="Action DENY blocks column retrieval (403 Forbidden).",
            )
        )
        preview = {"sample_type": sample_key, "masked_output": "<DENIED (403)>"}
    else:
        checks.append(
            VerificationCheck(
                name="Masking Transform",
                status="PASS",
                detail="Action ALLOW passes column values unmasked.",
            )
        )
        preview = {"sample_type": sample_key, "masked_output": "<UNMASKED (ALLOW)>"}

    # 3. Inference-clause guard check
    sim_tag = (
        target_value
        if target_type == "TAG"
        else ("FINANCIAL_CONFIDENTIAL" if sample_key in {"card", "numeric"} else "PII_HIGH")
    )
    if "." in target_value:
        sim_table, sim_col = target_value.split(".", 1)
    else:
        sim_table, sim_col = "demo", target_value
    candidate_rule = PolicyRule(
        role_name=role_name,
        target_type=target_type,
        target_value=target_value,
        action=action,
        method=method,
        params=params,
        priority=priority,
        enabled=enabled,
    )
    decision = evaluate_column_policy(
        role_names=[role_name],
        table_name=sim_table,
        column_name=sim_col,
        approved_tag=sim_tag,
        policies=[candidate_rule],
    )
    if action in {"DENY", "MASK"} and enabled and not decision.blocks_inference_clauses:
        checks.append(
            VerificationCheck(
                name="Inference Guard",
                status="FAIL",
                detail="Restricted policy failed to block WHERE/ORDER BY/GROUP BY clauses.",
            )
        )
    elif action in {"DENY", "MASK"} and enabled:
        checks.append(
            VerificationCheck(
                name="Inference Guard",
                status="PASS",
                detail="WHERE / ORDER BY / GROUP BY / HAVING / JOIN ON inference blocked.",
            )
        )
    else:
        checks.append(
            VerificationCheck(
                name="Inference Guard",
                status="PASS",
                detail="Clause policy consistent with ALLOW/disabled rule.",
            )
        )

    # 4. Sensitive tag exposure check (warning for non-admin ALLOW on sensitive targets)
    if (
        role_name != "admin"
        and action == "ALLOW"
        and target_value in {"PII_HIGH", "FINANCIAL_CONFIDENTIAL"}
    ):
        checks.append(
            VerificationCheck(
                name="Sensitive Tag Exposure",
                status="WARN",
                detail=(
                    f"Granting ALLOW on '{target_value}' to '{role_name}' "
                    "exposes sensitive fields unmasked."
                ),
            )
        )
    else:
        checks.append(
            VerificationCheck(
                name="Sensitive Tag Exposure",
                status="PASS",
                detail="No blanket ALLOW exposure on sensitive tags.",
            )
        )

    passed = all(c.status != "FAIL" for c in checks)
    return PolicyVerificationResult(passed=passed, checks=checks, preview=preview)
