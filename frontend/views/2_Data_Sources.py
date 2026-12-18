"""Data Sources page — test read-only connectivity and trigger bounded schema scans."""

import html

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
        title="Target Data Sources",
        subtitle=(
            "Manage preconfigured banking database connections. "
            "All connections are strictly read-only and resolved server-side."
        ),
        breadcrumb="GOVERNANCE · DATA SOURCES",
        badge="ADMIN",
    )

    try:
        sources = client.list_sources()
    except APIError as exc:
        st.error(f"Failed to load data sources ({exc.status_code}): {exc.detail}")
        return

    if not sources:
        render_empty_state(
            "No Data Sources Configured",
            "Register a target SQLite or PostgreSQL source in the backend metadata database.",
        )
        return

    enabled_cnt = sum(1 for s in sources if s.get("enabled"))
    k1, k2 = st.columns(2)
    with k1:
        render_kpi_card(
            "Configured Sources", len(sources), "Registered in metadata DB", tone="navy"
        )
    with k2:
        render_kpi_card("Enabled Sources", enabled_cnt, "Read-only gateway active", tone="teal")

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    for src in sources:
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 1.1, 1.2], vertical_alignment="center")
            with c1:
                dialect_badge = badge_html(src["dialect"].upper(), "info")
                status_badge = badge_html(
                    "ENABLED" if src["enabled"] else "DISABLED",
                    "success" if src["enabled"] else "neutral",
                )
                st.markdown(
                    f"**{html.escape(src['name'])}** &nbsp;{dialect_badge} &nbsp;{status_badge}",
                    unsafe_allow_html=True,
                )
                st.caption(f"Source ID: `{src['id']}` · Read-only gateway enforcement")

            with c2:
                test_clicked = st.button(
                    "Test Connection", key=f"test_{src['id']}", use_container_width=True
                )
            with c3:
                scan_clicked = st.button(
                    "Run Discovery Scan",
                    key=f"scan_{src['id']}",
                    type="primary",
                    use_container_width=True,
                )

            if test_clicked:
                with st.spinner(f"Testing read-only connection to {src['name']}..."):
                    try:
                        res = client.test_source(src["id"])
                        if res["ok"]:
                            st.success(
                                f"Connected ({res['dialect']}) — {res['table_count']} tables found."
                            )
                            with st.expander("View Discovered Tables"):
                                st.write(", ".join(f"`{t}`" for t in res["tables"]))
                        else:
                            st.error(f"Connection failed: {res.get('error')}")
                    except APIError as exc:
                        st.error(f"Test failed ({exc.status_code}): {exc.detail}")

            if scan_clicked:
                with st.spinner(f"Scanning schema & bounded samples on {src['name']}..."):
                    try:
                        scan = client.scan_source(src["id"])
                        st.session_state["last_scan_id"] = scan["scan_id"]
                        st.success(
                            f"Scan #{scan['scan_id']} complete: {scan['tables_scanned']} tables, "
                            f"{scan['columns_classified']} columns classified "
                            f"({scan['needs_review_count']} flagged for review)."
                        )
                        st.info(
                            "Next step: Open **Discovery Review** in the sidebar to approve or "
                            "override proposed sensitivity tags."
                        )
                    except APIError as exc:
                        st.error(f"Scan failed ({exc.status_code}): {exc.detail}")


main()
