"""
Render Single-dashboard Mode.

Shows all saved single-paper HLG records from MongoDB as a table.
"""

import tempfile

import streamlit as st
import streamlit.components.v1 as components

from graph_builder import GraphBuilder
from mongo_store import (
    mongodb_configured,
    list_single_paper_dashboard_rows,
    load_single_paper_document,
)


def render_single_dashboard_mode():
    """Render dashboard table for single-paper cluster data."""
    st.header("📊 Single-dashboard Mode")
    st.caption("Browse all saved single-paper records in MongoDB.")

    if not mongodb_configured():
        st.caption(
            "Set `MONGODB_URI` (and optionally `MONGODB_DB`) in `.env` or Streamlit secrets to use this dashboard."
        )
        return

    col1, col2 = st.columns([1, 4])
    with col1:
        refresh = st.button("🔄 Refresh", key="single_dashboard_refresh")
    with col2:
        st.caption("Columns: title, confidence score, number of nodes, number of edges")

    try:
        rows = list_single_paper_dashboard_rows(limit=2000)
    except Exception as e:
        st.error(f"Could not fetch single-paper records: {e}")
        return

    if not rows:
        st.info("No single-paper records found in MongoDB yet.")
        return

    if "single_dashboard_selected_id" not in st.session_state:
        st.session_state.single_dashboard_selected_id = None

    # Keep only user-requested table columns and map to display names.
    st.success(f"Loaded {len(rows)} row(s).")
    st.caption("Click any row to open the HLG visualization below.")
    st.markdown(
        """
        <style>
        .single-dashboard-header {
            font-weight: 600;
            border-bottom: 1px solid #ddd;
            padding: 6px 0;
            margin-bottom: 6px;
        }
        div[data-testid="stButton"] button {
            text-align: left;
            width: 100%;
            border-radius: 4px;
            border: 1px solid transparent;
            background-color: transparent;
            color: #111827;
            padding: 0.15rem 0.35rem;
            margin: 0.05rem 0;
        }
        div[data-testid="stButton"] button:hover {
            background-color: #eef4ff;
            border-color: #8fb2ff;
            color: #0f3d9e;
        }
        .single-dashboard-row-sep {
            border-bottom: 1px solid #ececec;
            margin: 2px 0 4px 0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    h1, h2, h3, h4, h5 = st.columns([0.6, 3.2, 1.4, 1.6, 1.4])
    h1.markdown('<div class="single-dashboard-header">#</div>', unsafe_allow_html=True)
    h2.markdown('<div class="single-dashboard-header">title</div>', unsafe_allow_html=True)
    h3.markdown('<div class="single-dashboard-header">confidence score</div>', unsafe_allow_html=True)
    h4.markdown('<div class="single-dashboard-header">number of nodes</div>', unsafe_allow_html=True)
    h5.markdown('<div class="single-dashboard-header">number of edges</div>', unsafe_allow_html=True)
    st.markdown('<div class="single-dashboard-row-sep"></div>', unsafe_allow_html=True)

    for idx, row in enumerate(rows, start=1):
        title = row.get("title") or "(untitled)"
        confidence = row.get("confidence_score")
        nodes = row.get("number_of_nodes", 0)
        edges = row.get("number_of_edges", 0)
        is_selected = st.session_state.single_dashboard_selected_id == row["_id"]

        c1, c2, c3, c4, c5 = st.columns([0.6, 3.2, 1.4, 1.6, 1.4])
        c1.markdown(f"**{idx}**" if is_selected else str(idx))
        if c2.button(
            f"▶ {title}" if is_selected else title,
            key=f"single_dashboard_row_click_{row['_id']}",
            help="Click to load this HLG graph",
        ):
            st.session_state.single_dashboard_selected_id = row["_id"]
        c3.markdown(str(confidence))
        c4.markdown(str(nodes))
        c5.markdown(str(edges))
        st.markdown('<div class="single-dashboard-row-sep"></div>', unsafe_allow_html=True)

    selected_id = st.session_state.single_dashboard_selected_id
    selected_row = next((r for r in rows if r["_id"] == selected_id), None)
    if selected_row is None:
        selected_row = rows[0]
        st.session_state.single_dashboard_selected_id = selected_row["_id"]
    selected_row_number = next(
        (i for i, r in enumerate(rows, start=1) if r["_id"] == selected_row["_id"]),
        1,
    )

    with st.expander(
        f"HLG Visualization - Row {selected_row_number}: {selected_row.get('title') or '(untitled)'}",
        expanded=True,
    ):
        try:
            doc = load_single_paper_document(selected_row["_id"])
            if not doc or not doc.get("hlg_data"):
                st.error("Could not load selected HLG document.")
            else:
                hlg_data = doc["hlg_data"]
                eval_data = doc.get("eval_result")

                layout_option = st.radio(
                    "📐 Layout Style:",
                    ["Linear (Horizontal Lines)", "Circular (Concentric Circles)"],
                    horizontal=True,
                    key=f"single_dashboard_layout_{selected_row['_id']}",
                )
                layout = (
                    "circular"
                    if layout_option == "Circular (Concentric Circles)"
                    else "linear"
                )

                builder = GraphBuilder(layout=layout)
                builder.build_graph(hlg_data, eval_data=eval_data)
                stats = builder.get_statistics()

                c1, c2 = st.columns(2)
                c1.metric("Total Nodes", stats.get("total_nodes", 0))
                c2.metric("Total Edges", stats.get("total_edges", 0))

                net = builder.to_pyvis(height="700px", width="100%")
                with tempfile.NamedTemporaryFile(
                    delete=False, suffix=".html", mode="w", encoding="utf-8"
                ) as f:
                    net.save_graph(f.name)
                    with open(f.name, "r", encoding="utf-8") as html_file:
                        html_content = html_file.read()
                        components.html(html_content, height=750, scrolling=True)
        except Exception as e:
            st.error(f"Error rendering selected HLG: {e}")

    # Small no-op branch to keep explicit rerender intent from refresh click.
    if refresh:
        st.experimental_rerun()

