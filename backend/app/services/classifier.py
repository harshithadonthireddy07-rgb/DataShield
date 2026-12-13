"""Deterministic rule-based sensitivity classifier (no AI/ML dependencies)."""

import re
from dataclasses import dataclass

from backend.app.services.schema_scanner import ColumnSchemaSample

TAG_PII_HIGH = "PII_HIGH"
TAG_FINANCIAL_CONFIDENTIAL = "FINANCIAL_CONFIDENTIAL"
TAG_PUBLIC = "PUBLIC"

# Exact/normalized column-name dictionaries (case-insensitive)
PII_COLUMN_EXACT = frozenset({
    "cust_nm",
    "name_on_card",
    "nominee_nm",
    "pita_nm",
    "mob_no",
    "alt_mob",
    "us_phone",
    "phone",
    "mobile",
    "emailid",
    "email",
    "dob_dt",
    "dob",
    "addr_line1",
    "addr_line2",
    "us_addr",
    "pan_no",
    "pan",
    "aadhaar_no",
    "aadhaar",
    "ssn",
    "employer_nm",
})

FINANCIAL_COLUMN_EXACT = frozenset({
    "account_no",
    "linked_acct",
    "card_no",
    "card_ref",
    "curr_bal",
    "bal_after",
    "od_limit_inr",
    "int_rate_pct",
    "credit_limit",
    "outstanding_amt",
    "exp_mm",
    "exp_yyyy",
    "amt_requested_inr",
    "declared_income_inr",
    "sanctioned_amt_inr",
    "roi_pct",
    "credit_score",
    "amount_inr",
    "counterparty",
})

PII_NAME_TOKENS = (
    "name",
    "_nm",
    "mob",
    "phone",
    "email",
    "dob",
    "birth",
    "addr",
    "pan",
    "aadhaar",
    "ssn",
    "pita",
    "nominee",
    "passport",
)

FINANCIAL_NAME_TOKENS = (
    "card_no",
    "acct",
    "account",
    "bal",
    "limit",
    "income",
    "amt",
    "amount",
    "sanction",
    "credit_score",
    "roi",
    "int_rate",
    "salary",
    "loan",
)

GENERIC_COLUMN_PATTERN = re.compile(r"^(col|field|attr|column|var)_?\d+$", re.IGNORECASE)

# Value-pattern regexes (applied only to bounded sample values)
VALUE_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    ("email", TAG_PII_HIGH, re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")),
    ("indian_mobile", TAG_PII_HIGH, re.compile(r"^(?:\+91[- ]?)?[6-9]\d{9}$")),
    ("pan_number", TAG_PII_HIGH, re.compile(r"^[A-Z]{5}\d{4}[A-Z]$")),
    ("aadhaar_number", TAG_PII_HIGH, re.compile(r"^\d{4}[- ]?\d{4}[- ]?\d{4}$")),
    ("us_ssn", TAG_PII_HIGH, re.compile(r"^\d{3}-\d{2}-\d{4}$")),
    ("card_number", TAG_FINANCIAL_CONFIDENTIAL, re.compile(r"^(?:\d[ -]?){13,19}$")),
]

EMBEDDED_PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("embedded_email", re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")),
    ("embedded_phone", re.compile(r"\b(?:\+91[- ]?)?[6-9]\d{9}\b")),
    ("embedded_pan", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),
    ("embedded_card", re.compile(r"\b(?:\d{4}[- ]?){3}\d{4}\b")),
]


@dataclass(frozen=True)
class ClassificationResult:
    """Deterministic classification output for a single column (no raw PII in evidence)."""

    table_name: str
    column_name: str
    proposed_tag: str
    confidence: float
    evidence: str
    needs_review: bool


def _match_value_patterns(samples: list[str]) -> tuple[str | None, str | None, float]:
    """Return (tag, pattern_name, match_ratio) for the strongest sample value pattern."""
    if not samples:
        return None, None, 0.0

    best_tag: str | None = None
    best_name: str | None = None
    best_ratio = 0.0

    for pat_name, tag, regex in VALUE_PATTERNS:
        hits = sum(1 for val in samples if regex.match(val.strip()))
        ratio = hits / len(samples)
        if ratio > best_ratio:
            best_ratio = ratio
            best_tag = tag
            best_name = pat_name

    return best_tag, best_name, best_ratio


def _match_embedded_pii(samples: list[str]) -> list[str]:
    """Detect embedded PII patterns inside free-text columns without storing raw values."""
    found: list[str] = []
    for pat_name, regex in EMBEDDED_PII_PATTERNS:
        if any(regex.search(val) for val in samples):
            found.append(pat_name)
    return found


def classify_column(sample: ColumnSchemaSample) -> ClassificationResult:
    """Classify a single column using column-name rules, type context, and bounded samples."""
    col_lower = sample.column_name.strip().lower()
    table_lower = sample.table_name.strip().lower()
    evidence_parts: list[str] = []

    # 1. Generic / ambiguous column names always require human review
    if GENERIC_COLUMN_PATTERN.match(col_lower):
        return ClassificationResult(
            table_name=sample.table_name,
            column_name=sample.column_name,
            proposed_tag=TAG_PII_HIGH,
            confidence=0.40,
            evidence=f"generic_column_name:{sample.column_name} (requires human review)",
            needs_review=True,
        )

    # 2. Exact dictionary match
    if col_lower in PII_COLUMN_EXACT:
        evidence_parts.append(f"exact_pii_dict:{col_lower}")
        val_tag, val_name, val_ratio = _match_value_patterns(sample.sample_values)
        if val_tag == TAG_PII_HIGH and val_ratio >= 0.5:
            evidence_parts.append(f"value_pattern:{val_name}({val_ratio:.0%})")
            return ClassificationResult(
                table_name=sample.table_name,
                column_name=sample.column_name,
                proposed_tag=TAG_PII_HIGH,
                confidence=0.98,
                evidence="; ".join(evidence_parts),
                needs_review=False,
            )
        return ClassificationResult(
            table_name=sample.table_name,
            column_name=sample.column_name,
            proposed_tag=TAG_PII_HIGH,
            confidence=0.92,
            evidence="; ".join(evidence_parts),
            needs_review=False,
        )

    if col_lower in FINANCIAL_COLUMN_EXACT:
        evidence_parts.append(f"exact_financial_dict:{col_lower}")
        val_tag, val_name, val_ratio = _match_value_patterns(sample.sample_values)
        if val_tag == TAG_FINANCIAL_CONFIDENTIAL and val_ratio >= 0.5:
            evidence_parts.append(f"value_pattern:{val_name}({val_ratio:.0%})")
            return ClassificationResult(
                table_name=sample.table_name,
                column_name=sample.column_name,
                proposed_tag=TAG_FINANCIAL_CONFIDENTIAL,
                confidence=0.98,
                evidence="; ".join(evidence_parts),
                needs_review=False,
            )
        return ClassificationResult(
            table_name=sample.table_name,
            column_name=sample.column_name,
            proposed_tag=TAG_FINANCIAL_CONFIDENTIAL,
            confidence=0.92,
            evidence="; ".join(evidence_parts),
            needs_review=False,
        )

    # 3. Value-pattern match on bounded samples
    val_tag, val_name, val_ratio = _match_value_patterns(sample.sample_values)
    if val_tag is not None and val_ratio >= 0.6:
        return ClassificationResult(
            table_name=sample.table_name,
            column_name=sample.column_name,
            proposed_tag=val_tag,
            confidence=round(0.75 + 0.20 * val_ratio, 2),
            evidence=f"value_pattern:{val_name}({val_ratio:.0%})",
            needs_review=val_ratio < 0.85,
        )

    # 4. Token-based column name heuristics
    if any(tok in col_lower for tok in PII_NAME_TOKENS):
        # Branch contact info is less sensitive than customer PII -> flag for review
        is_branch = table_lower == "branches"
        return ClassificationResult(
            table_name=sample.table_name,
            column_name=sample.column_name,
            proposed_tag=TAG_PII_HIGH,
            confidence=0.70 if is_branch else 0.85,
            evidence=f"name_token_pii:{col_lower}",
            needs_review=is_branch,
        )

    if any(tok in col_lower for tok in FINANCIAL_NAME_TOKENS):
        return ClassificationResult(
            table_name=sample.table_name,
            column_name=sample.column_name,
            proposed_tag=TAG_FINANCIAL_CONFIDENTIAL,
            confidence=0.85,
            evidence=f"name_token_financial:{col_lower}",
            needs_review=False,
        )

    # 5. Free-text embedded PII check
    if "text" in sample.data_type.lower() or col_lower in {
        "remarks",
        "notes",
        "narration",
        "extra_info",
        "kyc_meta",
        "ticket_text",
    }:
        embedded = _match_embedded_pii(sample.sample_values)
        if embedded:
            return ClassificationResult(
                table_name=sample.table_name,
                column_name=sample.column_name,
                proposed_tag=TAG_PII_HIGH,
                confidence=0.70,
                evidence=f"free_text_embedded_pii:{','.join(embedded)}",
                needs_review=True,
            )

    # 6. Default non-sensitive operational column
    return ClassificationResult(
        table_name=sample.table_name,
        column_name=sample.column_name,
        proposed_tag=TAG_PUBLIC,
        confidence=0.80,
        evidence="no_sensitive_signal",
        needs_review=False,
    )
