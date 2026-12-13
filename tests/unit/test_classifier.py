"""Unit tests for deterministic PII_HIGH and FINANCIAL_CONFIDENTIAL classifier."""

from backend.app.services.classifier import (
    TAG_FINANCIAL_CONFIDENTIAL,
    TAG_PII_HIGH,
    TAG_PUBLIC,
    classify_column,
)
from backend.app.services.schema_scanner import ColumnSchemaSample, compute_schema_fingerprint


def test_classifier_handles_abbreviated_and_uppercase_columns() -> None:
    """Abbreviated and uppercase banking column names classify accurately."""
    samples = [
        ColumnSchemaSample("customers", "cust_nm", "VARCHAR(80)", ["Anita Rao", "Ravi Kumar"]),
        ColumnSchemaSample("customers", "mob_no", "VARCHAR(20)", ["9876543210", "9123456789"]),
        ColumnSchemaSample("customers", "pita_nm", "VARCHAR(80)", ["Suresh Rao"]),
        ColumnSchemaSample("cards", "CARD_NO", "VARCHAR(19)", ["4111-1111-1111-1111"]),
        ColumnSchemaSample("accounts", "curr_bal", "DECIMAL(15,2)", ["45200.50", "1200.00"]),
        ColumnSchemaSample("branches", "city", "VARCHAR(40)", ["Hyderabad", "Bengaluru"]),
    ]

    results = {c.column_name: classify_column(c) for c in samples}
    assert results["cust_nm"].proposed_tag == TAG_PII_HIGH
    assert results["mob_no"].proposed_tag == TAG_PII_HIGH
    assert results["pita_nm"].proposed_tag == TAG_PII_HIGH
    assert results["CARD_NO"].proposed_tag == TAG_FINANCIAL_CONFIDENTIAL
    assert results["curr_bal"].proposed_tag == TAG_FINANCIAL_CONFIDENTIAL
    assert results["city"].proposed_tag == TAG_PUBLIC


def test_classifier_flags_generic_column_and_free_text_pii_for_review() -> None:
    """Generic columns like col_7 and free-text with embedded PII require human review."""
    col_7 = ColumnSchemaSample("loan_applications", "col_7", "VARCHAR(12)", ["A1", "B2"])
    res_generic = classify_column(col_7)
    assert res_generic.needs_review is True
    assert res_generic.confidence < 0.6

    notes = ColumnSchemaSample(
        "support_tickets",
        "ticket_text",
        "TEXT",
        ["Customer called from 9876543210 regarding card issue"],
    )
    res_text = classify_column(notes)
    assert res_text.proposed_tag == TAG_PII_HIGH
    assert res_text.needs_review is True
    assert "9876543210" not in res_text.evidence


def test_classifier_detects_value_patterns_even_without_known_name() -> None:
    """PAN and SSN value patterns trigger classification even on non-standard names."""
    pan_col = ColumnSchemaSample("kyc_records", "doc_ref_x", "VARCHAR(10)", ["ABCDE1234F"])
    res_pan = classify_column(pan_col)
    assert res_pan.proposed_tag == TAG_PII_HIGH

    ssn_col = ColumnSchemaSample("intl", "tax_ref", "VARCHAR(11)", ["123-45-6789"])
    res_ssn = classify_column(ssn_col)
    assert res_ssn.proposed_tag == TAG_PII_HIGH


def test_schema_fingerprint_is_deterministic_and_order_independent() -> None:
    """Fingerprint matches regardless of input tuple order."""
    fp1 = compute_schema_fingerprint([("b", "x", "INT"), ("a", "y", "TEXT")])
    fp2 = compute_schema_fingerprint([("a", "y", "TEXT"), ("b", "x", "INT")])
    assert fp1 == fp2
    assert len(fp1) == 64
