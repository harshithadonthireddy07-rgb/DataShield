"""Discovery Review page — inspect proposed tags, filter findings, and approve/override."""

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page
from frontend.components.ui import (
    badge_html,
    render_empty_state,
    render_kpi_card,
    render_page_header,
)


def main() -> None:
    client = require_authenticated_page("admin")
    render_page_header(
        title="Schema Discovery & Classification Review",
        subtitle=(
            "Inspect deterministic PII_HIGH and FINANCIAL_CONFIDENTIAL proposals. "
            "Unreviewed columns default to DENY."
        ),
        breadcrumb="GOVERNANCE · DISCOVERY REVIEW",
    )

    default_scan = int(st.session_state.get("last_scan_id", 1))
    col_id, col_meta = st.columns([1, 3], vertical_alignment="bottom")
    with col_id:
        scan_id = st.number_input("Scan ID", min_value=1, value=default_scan, step=1)

    try:
        scan = client.get_scan(int(scan_id))
    except APIError as exc:
        if exc.status_code == 404:
            render_empty_state(
                f"Scan #{scan_id} Not Found",
                "Run a schema discovery scan from Governance -> Data Sources first.",
            )
        else:
            st.error(f"Could not load Scan #{scan_id} ({exc.status_code}): {exc.detail}")
        return

    with col_meta:
        status_badge = badge_html(scan["status"])
        fp = scan["schema_fingerprint"][:16]
        st.markdown(
            f"{status_badge} &nbsp; **Scan #{scan['id']}** · "
            f"Fingerprint: <code>{fp}...</code>",
            unsafe_allow_html=True,
        )

    items = scan.get("classifications", [])
    if not items:
        render_empty_state(
            "No Columns Attached to This Scan",
            "If you ran a newer scan on the same source, columns moved to the latest Scan ID.",
        )
        return

    pii_count = sum(1 for i in items if (i["approved_tag"] or i["proposed_tag"]) == "PII_HIGH")
    fin_count = sum(
        1 for i in items if (i["approved_tag"] or i["proposed_tag"]) == "FINANCIAL_CONFIDENTIAL"
    )
    pending_count = sum(1 for i in items if i["review_status"] == "PENDING")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Total Columns", len(items))
    with k2:
        render_kpi_card("PII_HIGH", pii_count, "High-sensitivity PII")
    with k3:
        render_kpi_card("FINANCIAL_CONFIDENTIAL", fin_count, "Cards, balances, loans")
    with k4:
        render_kpi_card("Pending Review", pending_count, "Default-DENY until approved")

    high_conf_pending = [
        i for i in items if i["review_status"] == "PENDING" and float(i["confidence"]) >= 0.80
    ]
    if high_conf_pending:
        if st.button(
            f"Bulk Approve High-Confidence Pending ({len(high_conf_pending)} columns ≥ 0.80)",
            type="secondary",
        ):
            with st.spinner(f"Approving {len(high_conf_pending)} high-confidence columns..."):
                for item in high_conf_pending:
                    client.review_classification(
                        item["id"],
                        approved_tag=item["proposed_tag"],
                        review_status="APPROVED",
                    )
            st.success(f"Approved {len(high_conf_pending)} high-confidence columns.")
            st.rerun()

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    f1, f2, f3 = st.columns([2, 1.2, 1.2])
    search_q = f1.text_input("Search column or evidence", placeholder="e.g., mob_no, CARD_NO")
    tables = ["ALL"] + sorted({i["table_name"] for i in items})
    table_filter = f2.selectbox("Table", tables)
    status_filter = f3.selectbox("Review Status", ["ALL", "PENDING", "APPROVED", "OVERRIDDEN"])

    filtered = [
        i
        for i in items
        if (table_filter == "ALL" or i["table_name"] == table_filter)
        and (status_filter == "ALL" or i["review_status"] == status_filter)
        and (
            not search_q.strip()
            or search_q.strip().lower() in i["column_name"].lower()
            or search_q.strip().lower() in i["table_name"].lower()
            or search_q.strip().lower() in i["evidence"].lower()
        )
    ]

    if not filtered:
        render_empty_state("No Matching Columns", "Adjust your search or status filters.")
        return

    df = pd.DataFrame(filtered)[
        [
            "table_name",
            "column_name",
            "proposed_tag",
            "approved_tag",
            "confidence",
            "review_status",
            "evidence",
        ]
    ]
    st.dataframe(df, use_container_width=True, hide_index=True)

    with st.container(border=True):
        st.markdown("#### Review & Approve Column Classification")
        options = {
            f"{i['table_name']}.{i['column_name']} — {i['proposed_tag']} ({i['review_status']})": i
            for i in filtered
        }
        selected_label = st.selectbox("Select Column to Review", list(options.keys()))
        selected = options[selected_label]

        st.caption(f"**Classifier Evidence:** `{selected['evidence']}`")
        c1, c2, c3 = st.columns([1.2, 1.2, 1], vertical_alignment="bottom")
        tags = ["PII_HIGH", "FINANCIAL_CONFIDENTIAL", "PUBLIC"]
        current_tag = selected["approved_tag"] or selected["proposed_tag"]
        tag_choice = c1.selectbox(
            "Approved Tag",
            tags,
            index=tags.index(current_tag) if current_tag in tags else 0,
        )
        status_choice = c2.selectbox("Review Status", ["APPROVED", "OVERRIDDEN"])
        if c3.button("Save Decision", type="primary", use_container_width=True):
            try:
                updated = client.review_classification(
                    selected["id"], approved_tag=tag_choice, review_status=status_choice
                )
                st.success(
                    f"Saved: {updated['table_name']}.{updated['column_name']} -> "
                    f"{updated['approved_tag']} ({updated['review_status']})"
                )
                st.rerun()
            except APIError as exc:
                st.error(f"Update failed ({exc.status_code}): {exc.detail}")


main()
