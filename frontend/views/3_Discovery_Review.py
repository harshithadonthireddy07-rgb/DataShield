"""Discovery Review page — inspect proposed tags and approve or override them."""

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page


def main() -> None:
    client = require_authenticated_page("admin")
    st.title("🔍 Schema Discovery & Classification Review")
    st.caption("Unreviewed columns default to DENY until approved or overridden.")

    default_scan = int(st.session_state.get("last_scan_id", 1))
    scan_id = st.number_input("Scan ID", min_value=1, value=default_scan, step=1)

    try:
        scan = client.get_scan(int(scan_id))
    except APIError as exc:
        st.warning(f"Could not load Scan #{scan_id} ({exc.status_code}): {exc.detail}")
        return

    st.info(
        f"Scan #{scan['id']} | Status: **{scan['status']}** | "
        f"Fingerprint: `{scan['schema_fingerprint'][:16]}...`"
    )

    items = scan.get("classifications", [])
    if not items:
        st.warning("No classifications found for this scan.")
        return

    only_pending = st.checkbox("Show only PENDING classifications", value=False)
    filtered = [i for i in items if not only_pending or i["review_status"] == "PENDING"]

    df = pd.DataFrame(filtered)[
        [
            "id",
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

    st.subheader("Approve or Override Column Tag")
    if not filtered:
        return

    options = {
        f"[{i['id']}] {i['table_name']}.{i['column_name']} (proposed: {i['proposed_tag']})": i
        for i in filtered
    }
    selected_label = st.selectbox("Select Column", list(options.keys()))
    selected = options[selected_label]

    col1, col2 = st.columns(2)
    tag_choice = col1.selectbox(
        "Approved Tag",
        ["PII_HIGH", "FINANCIAL_CONFIDENTIAL", "PUBLIC"],
        index=["PII_HIGH", "FINANCIAL_CONFIDENTIAL", "PUBLIC"].index(
            selected["approved_tag"] or selected["proposed_tag"]
        ),
    )
    status_choice = col2.selectbox("Review Status", ["APPROVED", "OVERRIDDEN"])

    if st.button("Save Review Decision", type="primary"):
        try:
            updated = client.review_classification(
                selected["id"], approved_tag=tag_choice, review_status=status_choice
            )
            st.success(
                f"Updated {updated['table_name']}.{updated['column_name']} -> "
                f"{updated['approved_tag']} ({updated['review_status']})"
            )
            st.rerun()
        except APIError as exc:
            st.error(f"Update failed ({exc.status_code}): {exc.detail}")


main()
