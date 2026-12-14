"""Data Sources page — test read-only connectivity and trigger schema scans."""

import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page


def main() -> None:
    client = require_authenticated_page("admin")
    st.title("🗄️ Target Data Sources")
    st.caption("Connections are strictly read-only and managed server-side.")

    try:
        sources = client.list_sources()
    except APIError as exc:
        st.error(f"Failed to load data sources ({exc.status_code}): {exc.detail}")
        return

    if not sources:
        st.warning("No data sources configured yet.")
        return

    for src in sources:
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 1, 1])
            c1.markdown(f"**{src['name']}** (`{src['dialect']}`) — Enabled: `{src['enabled']}`")
            if c2.button("Test Connection", key=f"test_{src['id']}", use_container_width=True):
                try:
                    res = client.test_source(src["id"])
                    if res["ok"]:
                        st.success(
                            f"Connected ({res['dialect']}), {res['table_count']} tables: "
                            f"{', '.join(res['tables'])}"
                        )
                    else:
                        st.error(f"Connection failed: {res.get('error')}")
                except APIError as exc:
                    st.error(f"Test failed ({exc.status_code}): {exc.detail}")

            if c3.button("Run Discovery Scan", key=f"scan_{src['id']}", use_container_width=True):
                try:
                    scan = client.scan_source(src["id"])
                    st.session_state["last_scan_id"] = scan["scan_id"]
                    st.success(
                        f"Scan #{scan['scan_id']} complete: {scan['tables_scanned']} tables, "
                        f"{scan['columns_classified']} columns "
                        f"({scan['needs_review_count']} flagged for review)."
                    )
                except APIError as exc:
                    st.error(f"Scan failed ({exc.status_code}): {exc.detail}")


main()
