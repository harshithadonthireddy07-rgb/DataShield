"""Policy Simulator page — preview how active policies mask a sample record across roles."""

import pandas as pd
import streamlit as st

from frontend.components.api_client import APIError
from frontend.components.auth_guard import require_authenticated_page


def main() -> None:
    client = require_authenticated_page("admin")
    st.title("🧪 Policy Simulator")
    st.caption("Compare how the same synthetic record is masked under different roles.")

    try:
        sources = client.list_sources()
    except APIError as exc:
        st.error(f"Failed to load sources ({exc.status_code}): {exc.detail}")
        return

    if not sources:
        st.warning("No configured data sources found.")
        return

    source_map = {s["name"]: s["id"] for s in sources}
    selected_source = st.selectbox("Target Source", list(source_map.keys()))
    table_name = st.text_input("Table Name", value="customers")
    roles = st.multiselect(
        "Roles to Compare",
        ["support", "analyst", "auditor"],
        default=["support", "analyst"],
    )

    if st.button("Simulate Across Roles", type="primary"):
        if not roles:
            st.error("Select at least one role to simulate.")
            return
        try:
            result = client.simulate_policy(
                {
                    "source_id": source_map[selected_source],
                    "table_name": table_name.strip(),
                    "roles": roles,
                }
            )
            st.dataframe(pd.DataFrame(result.get("comparisons", [])), use_container_width=True)
        except APIError as exc:
            if exc.status_code == 404:
                st.info(
                    "Policy simulation endpoint (`/api/v1/policies/simulate`) will be active "
                    "once `masking_engine.py` (`TASK-014`/`TASK-015`) is merged."
                )
            else:
                st.error(f"Simulation failed ({exc.status_code}): {exc.detail}")


main()
