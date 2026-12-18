"""Discovery Review page — inspect proposed tags, detection evidence, and approve/override."""

import html

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page
from frontend.components.ui import (
    badge_html,
    render_empty_state,
    render_kpi_card,
    render_meta_strip,
    render_page_header,
    render_section_header,
)


def _explain_evidence(evidence: str) -> list[str]:
    """Parse semi-colon/comma-delimited classifier evidence into readable signals."""
    if not evidence:
        return ["No classifier evidence recorded."]
    parts = [p.strip() for p in evidence.replace(";", "|").split("|") if p.strip()]
    return parts or [evidence]


def main() -> None:
    client = require_authenticated_page("admin")
    render_page_header(
        title="Schema Discovery & Classification Review",
        subtitle=(
            "Inspect deterministic PII_HIGH and FINANCIAL_CONFIDENTIAL proposals, review "
            "detection evidence, and approve or override tags. Unreviewed columns default to DENY."
        ),
        breadcrumb="GOVERNANCE · DISCOVERY REVIEW",
        badge="ADMIN",
    )

    try:
        sources = client.list_sources()
    except APIError as exc:
        st.error(f"Could not load data sources ({exc.status_code}): {exc.detail}")
        return

    if not sources:
        render_empty_state(
            "No Data Sources Configured",
            "Configure a target data source before running schema discovery.",
        )
        return

    source_options = {f"{s['name']} ({s['dialect']})": s for s in sources}
    col_src, col_scan = st.columns([1.1, 2], vertical_alignment="bottom")
    with col_src:
        selected_src_label = st.selectbox("Data Source", list(source_options.keys()))
        selected_source = source_options[selected_src_label]

    try:
        scans = client.list_scans(source_id=selected_source["id"])
    except APIError as exc:
        st.error(f"Could not load scan history ({exc.status_code}): {exc.detail}")
        return

    if not scans:
        render_empty_state(
            f"No Discovery Scans for {selected_source['name']}",
            "Run a schema discovery scan from Governance -> Data Sources first.",
        )
        return

    last_scan_id = st.session_state.get("last_scan_id")
    scan_ids = [s["id"] for s in scans]
    completed_scans = [s for s in scans if s["status"] == "COMPLETED"]
    if last_scan_id in scan_ids and next(
        (s for s in scans if s["id"] == last_scan_id and s["status"] == "COMPLETED"), None
    ):
        default_scan_id = last_scan_id
    elif completed_scans:
        default_scan_id = completed_scans[0]["id"]
    else:
        default_scan_id = scans[0]["id"]

    scan_labels = {
        s["id"]: (
            f"Scan #{s['id']} · {s['status']} · "
            f"{str(s['started_at'])[:19].replace('T', ' ')} UTC · "
            f"{s['classification_count']} cols"
        )
        for s in scans
    }
    with col_scan:
        scan_id = st.selectbox(
            "Historical Scan",
            scan_ids,
            index=scan_ids.index(default_scan_id),
            format_func=lambda sid: scan_labels[sid],
        )

    try:
        scan = client.get_scan(int(scan_id))
    except APIError as exc:
        st.error(f"Could not load Scan #{scan_id} ({exc.status_code}): {exc.detail}")
        return

    fp = scan["schema_fingerprint"][:16] if scan.get("schema_fingerprint") else "n/a"
    started = str(scan.get("started_at", ""))[:19].replace("T", " ")
    completed_at = scan.get("completed_at")
    completed_str = str(completed_at)[:19].replace("T", " ") if completed_at else "in progress"
    render_meta_strip(
        [
            badge_html(scan["status"]),
            f"<strong>Scan #{scan['id']}</strong>",
            f"Source: <code>{html.escape(selected_source['name'])}</code>",
            f"Started: <code>{started} UTC</code>",
            f"Completed: <code>{completed_str}</code>",
            f"Fingerprint: <code>{html.escape(fp)}...</code>",
        ]
    )

    items = scan.get("classifications", [])
    if not items:
        if scan["status"] == "FAILED":
            render_empty_state(
                f"Scan #{scan['id']} Failed",
                "This scan did not complete; no classifications were recorded. "
                "Previous completed scans remain intact.",
            )
        else:
            render_empty_state(
                f"No Columns Recorded for Scan #{scan['id']}",
                "No tables or columns were discovered during this scan.",
            )
        return

    pii_count = sum(1 for i in items if (i["approved_tag"] or i["proposed_tag"]) == "PII_HIGH")
    fin_count = sum(
        1 for i in items if (i["approved_tag"] or i["proposed_tag"]) == "FINANCIAL_CONFIDENTIAL"
    )
    pending_count = sum(1 for i in items if i["review_status"] == "PENDING")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Total Columns", len(items), "Discovered in scan", tone="navy")
    with k2:
        render_kpi_card("PII_HIGH", pii_count, "High-sensitivity PII", tone="danger")
    with k3:
        render_kpi_card("FINANCIAL_CONFIDENTIAL", fin_count, "Cards, balances, loans", tone="blue")
    with k4:
        render_kpi_card(
            "Pending Review",
            pending_count,
            "Default-DENY until approved" if pending_count else "All reviewed",
            tone="warning" if pending_count else "success",
        )

    high_conf_pending = [
        i for i in items if i["review_status"] == "PENDING" and float(i["confidence"]) >= 0.80
    ]
    if high_conf_pending:
        st.markdown("<div style='height: 0.65rem;'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            b_left, b_right = st.columns([2.4, 1], vertical_alignment="center")
            with b_left:
                st.markdown(
                    f"**Bulk Governance Action:** {len(high_conf_pending)} pending columns "
                    "have classifier confidence ≥ 0.80."
                )
            with b_right:
                if st.button(
                    f"Bulk Approve ({len(high_conf_pending)} ≥ 0.80)",
                    type="primary",
                    use_container_width=True,
                ):
                    with st.spinner(
                        f"Approving {len(high_conf_pending)} high-confidence columns..."
                    ):
                        try:
                            res = client.bulk_approve_scan(int(scan["id"]), min_confidence=0.80)
                            st.success(f"Approved {res['approved_count']} high-confidence columns.")
                            st.rerun()
                        except APIError as exc:
                            st.error(f"Bulk approval failed ({exc.status_code}): {exc.detail}")

    render_section_header(
        "Filter & Inspect Classifications",
        "Narrow results by column, table, sensitivity tag, or review status.",
    )
    f1, f2, f3, f4 = st.columns([2, 1.1, 1.2, 1.1])
    search_q = f1.text_input(
        "Search column, table, or evidence", placeholder="e.g., mob_no, CARD_NO"
    )
    tables = ["ALL"] + sorted({i["table_name"] for i in items})
    table_filter = f2.selectbox("Table", tables)
    tag_filter = f3.selectbox(
        "Effective Tag", ["ALL", "PII_HIGH", "FINANCIAL_CONFIDENTIAL", "PUBLIC"]
    )
    status_filter = f4.selectbox("Review Status", ["ALL", "PENDING", "APPROVED", "OVERRIDDEN"])

    filtered = [
        i
        for i in items
        if (table_filter == "ALL" or i["table_name"] == table_filter)
        and (status_filter == "ALL" or i["review_status"] == status_filter)
        and (tag_filter == "ALL" or (i["approved_tag"] or i["proposed_tag"]) == tag_filter)
        and (
            not search_q.strip()
            or search_q.strip().lower() in i["column_name"].lower()
            or search_q.strip().lower() in i["table_name"].lower()
            or search_q.strip().lower() in i["evidence"].lower()
        )
    ]

    if not filtered:
        render_empty_state("No Matching Columns", "Adjust your search, tag, or status filters.")
        return

    st.markdown(f"**Matching Columns ({len(filtered)})**")
    df = pd.DataFrame(
        [
            {
                "Table": i["table_name"],
                "Column": i["column_name"],
                "Proposed": i["proposed_tag"],
                "Approved": i["approved_tag"] or "—",
                "Confidence": float(i["confidence"]),
                "Status": i["review_status"],
            }
            for i in filtered
        ]
    )
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        height=340,
        column_config={
            "Confidence": st.column_config.ProgressColumn(
                "Confidence",
                min_value=0.0,
                max_value=1.0,
                format="%.2f",
            ),
        },
    )

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown("#### Selected Column Review")
        options = {
            (
                f"{i['table_name']}.{i['column_name']}"
                f" · {i['proposed_tag']} ({i['review_status']})"
            ): i
            for i in filtered
        }
        selected_label = st.selectbox("Select Column", list(options.keys()))
        selected = options[selected_label]

        eff_tag = selected["approved_tag"] or selected["proposed_tag"]
        conf_val = float(selected["confidence"])

        ev_col, act_col = st.columns([1.3, 1], gap="large")
        with ev_col:
            st.markdown(
                f"<code>{html.escape(selected['table_name'])}."
                f"{html.escape(selected['column_name'])}</code>"
                f" &nbsp;{badge_html(selected['review_status'])}",
                unsafe_allow_html=True,
            )
            st.markdown(
                f"Proposed: {badge_html(selected['proposed_tag'])} &nbsp; "
                f"Effective: {badge_html(eff_tag)}",
                unsafe_allow_html=True,
            )
            st.progress(
                min(max(conf_val, 0.0), 1.0),
                text=f"Classifier Confidence: {conf_val:.0%}",
            )
            st.markdown("**Why It Was Classified (Detection Evidence)**")
            for signal in _explain_evidence(selected.get("evidence", "")):
                st.markdown(f"- `{signal}`")
            st.caption("Raw sample values are never persisted or exposed in the UI.")

        with act_col:
            tags = ["PII_HIGH", "FINANCIAL_CONFIDENTIAL", "PUBLIC"]
            tag_choice = st.selectbox(
                "Approved Sensitivity Tag",
                tags,
                index=tags.index(eff_tag) if eff_tag in tags else 0,
            )
            status_choice = st.selectbox("Review Decision", ["APPROVED", "OVERRIDDEN"])
            if st.button("Save Classification Decision", type="primary", use_container_width=True):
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

    other_scans = [s for s in scans if s["id"] != scan["id"]]
    if other_scans:
        with st.expander("Compare with Another Historical Scan"):
            other_ids = [s["id"] for s in other_scans]
            base_scan_id = st.selectbox(
                "Baseline Scan to Compare Against",
                other_ids,
                format_func=lambda sid: scan_labels[sid],
                key="compare_base_scan_id",
            )
            try:
                diff = client.compare_scans(int(base_scan_id), int(scan["id"]))
                c_add, c_rem, c_chg = st.columns(3)
                c_add.metric("Added Columns", len(diff["added_columns"]))
                c_rem.metric("Removed Columns", len(diff["removed_columns"]))
                c_chg.metric("Changed Columns", len(diff["changed_columns"]))

                if diff["added_columns"]:
                    st.markdown("**Added Columns**")
                    st.dataframe(
                        pd.DataFrame(diff["added_columns"]),
                        use_container_width=True,
                        hide_index=True,
                    )
                if diff["removed_columns"]:
                    st.markdown("**Removed Columns**")
                    st.dataframe(
                        pd.DataFrame(diff["removed_columns"]),
                        use_container_width=True,
                        hide_index=True,
                    )
                if diff["changed_columns"]:
                    st.markdown("**Changed Classifications / Review Status**")
                    st.dataframe(
                        pd.DataFrame(diff["changed_columns"]),
                        use_container_width=True,
                        hide_index=True,
                    )
                if (
                    not diff["added_columns"]
                    and not diff["removed_columns"]
                    and not diff["changed_columns"]
                ):
                    st.info("No differences detected between the selected scans.")
            except APIError as exc:
                st.error(f"Comparison failed ({exc.status_code}): {exc.detail}")


main()
