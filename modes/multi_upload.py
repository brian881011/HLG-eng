"""
Render Multi-upload Mode.

Focused flow:
1) Upload PDFs
2) Analyze papers into multi-paper HLG
3) Visualize multi-paper graph
"""

import json

import streamlit as st
import streamlit.components.v1 as components

from pdf_extractor import extract_text_from_pdf_bytes
from llm_parser import LLMParser
from graph_builder import GraphBuilder
from utils import generate_paper_color


PAPER_COLORS = [
    {"name": "Blue", "hex": "#4A90E2", "l3": "#4A90E2", "l2p": "#9B59B6", "l2m": "#50C878", "l1": "#9B9B9B"},
    {"name": "Red", "hex": "#E74C3C", "l3": "#E74C3C", "l2p": "#E67E22", "l2m": "#F39C12", "l1": "#BDC3C7"},
    {"name": "Green", "hex": "#27AE60", "l3": "#27AE60", "l2p": "#16A085", "l2m": "#1ABC9C", "l1": "#95A5A6"},
    {"name": "Purple", "hex": "#8E44AD", "l3": "#8E44AD", "l2p": "#9B59B6", "l2m": "#BB79C6", "l1": "#A9AEAF"},
    {"name": "Orange", "hex": "#D35400", "l3": "#D35400", "l2p": "#E67E22", "l2m": "#F39C12", "l1": "#BDC3C7"},
]


def render_multi_upload_mode():
    """Render a streamlined mode for multi-PDF -> HLG analysis and visualization."""
    tab1, tab2, tab3 = st.tabs(
        ["Upload PDFs", "Analysis", "Visualization"]
    )

    # Tab 1: Upload PDFs
    with tab1:
        st.header("Upload Research Papers")
        uploaded_files = st.file_uploader(
            "Choose PDF files",
            type=["pdf"],
            accept_multiple_files=True,
            key="multi_upload_pdf_files",
            help="Upload 2-5 research papers in PDF format",
        )

        if not uploaded_files:
            st.info("Please upload at least 2 PDF files to begin")
        else:
            st.success(f"{len(uploaded_files)} file(s) uploaded")
            if st.button("Extract Text from All Papers", key="multi_upload_extract_btn"):
                with st.spinner("Extracting text from all papers (section-aware)..."):
                    try:
                        papers = []
                        for idx, uploaded_file in enumerate(uploaded_files):
                            color = generate_paper_color(idx, PAPER_COLORS)
                            pdf_bytes = uploaded_file.read()
                            text, full_length = extract_text_from_pdf_bytes(
                                pdf_bytes,
                                section_aware=True,
                                max_chars=st.session_state.max_chars,
                            )
                            papers.append(
                                {
                                    "id": f"paper_{idx + 1}",
                                    "name": uploaded_file.name,
                                    "text": text,
                                    "full_text_length": full_length,
                                    "color": color,
                                    "hlg_data": None,
                                }
                            )
                            uploaded_file.seek(0)

                        st.session_state.multi_papers = papers
                        st.session_state.multi_graph_data = None
                        st.session_state.multi_graph_html = None
                        st.session_state.multi_processing_complete = False

                        st.success(f"Extracted text from {len(papers)} papers")
                    except Exception as e:
                        st.error(f"Error extracting text: {e}")

        if st.session_state.get("multi_papers"):
            st.markdown("### Papers Ready")
            for paper in st.session_state.multi_papers:
                st.markdown(f"- **{paper['name']}** ({len(paper['text']):,} chars)")

    # Tab 2: Analysis
    with tab2:
        st.header("Multi-Paper Analysis")
        papers = st.session_state.get("multi_papers", [])
        if len(papers) < 2:
            st.warning("Please upload and extract at least 2 papers first")
        else:
            st.markdown(
                f"""
                <div class="info-box">
                <strong>Ready for Analysis</strong><br>
                Papers: {len(papers)}<br>
                Model: {st.session_state.model}<br>
                Pass 3 (Inference): {"Enabled" if st.session_state.get("enable_inference", False) else "Disabled"}
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.button(
                "Analyze All Papers & Find Cross-Paper Relations",
                key="multi_upload_analyze_btn",
            ):
                with st.spinner("Running multi-paper analysis..."):
                    try:
                        parser = LLMParser(model=st.session_state.model)

                        for paper in papers:
                            hlg_data = parser.parse_paper(
                                paper["text"],
                                max_chars=st.session_state.max_chars,
                                enable_inference=st.session_state.get("enable_inference", False),
                            )
                            paper["hlg_data"] = hlg_data

                        cross_paper_data = parser.find_cross_paper_relations(papers)
                        st.session_state.multi_graph_data = {
                            "papers": papers,
                            "cross_paper_relations": cross_paper_data.get("relations", []),
                            "cross_paper_confidence": cross_paper_data.get(
                                "overall_confidence", "N/A"
                            ),
                            "cross_paper_explanation": cross_paper_data.get(
                                "overall_explanation", ""
                            ),
                            "_cross_paper_token_usage": cross_paper_data.get(
                                "_token_usage", {}
                            ),
                        }
                        st.session_state.multi_processing_complete = True
                        st.success("Multi-paper analysis complete!")
                    except Exception as e:
                        st.error(f"Error during analysis: {e}")

    # Tab 3: Visualization
    with tab3:
        st.header("Multi-Paper Graph Visualization")
        multi_graph_data = st.session_state.get("multi_graph_data")
        if not multi_graph_data:
            st.warning("No multi-paper analysis data available")
            st.info("Complete Upload and Analysis steps first")
        else:
            try:
                layout_option = st.radio(
                    "Layout Style:",
                    ["Linear (Horizontal Lines)", "Circular (Concentric Circles)"],
                    horizontal=True,
                    key="multi_upload_layout",
                )
                layout = (
                    "circular"
                    if layout_option == "Circular (Concentric Circles)"
                    else "linear"
                )

                builder = GraphBuilder(layout=layout)
                _ = builder.build_multi_paper_graph(multi_graph_data)
                stats = builder.get_statistics()

                col1, col2, col3 = st.columns(3)
                col1.metric("Total Nodes", stats["total_nodes"])
                col2.metric("Total Edges", stats["total_edges"])
                col3.metric(
                    "Cross-Paper Relations",
                    len(multi_graph_data.get("cross_paper_relations", [])),
                )

                if stats["total_nodes"] == 0:
                    st.warning(
                        "No graph nodes were built. Re-run analysis on the Analysis tab — "
                        "HLG data may be missing from the uploaded papers."
                    )
                else:
                    with st.spinner("Generating interactive graph..."):
                        net = builder.to_pyvis(height="700px", width="100%")
                        html_content = builder.get_pyvis_html(net)
                        st.session_state.multi_graph_html = html_content
                        components.html(html_content, height=750, scrolling=True)

                    st.markdown("---")
                    st.subheader("Export")
                    export_col1, export_col2, export_col3 = st.columns(3)

                    with export_col1:
                        st.markdown("**Analysis JSON**")
                        st.download_button(
                            label="Download Multi-Paper JSON",
                            data=json.dumps(multi_graph_data, ensure_ascii=False, indent=2),
                            file_name="multi_paper_hlg.json",
                            mime="application/json",
                            key="multi_upload_download_json",
                        )

                    with export_col2:
                        st.markdown("**Interactive Graph HTML**")
                        html_content = st.session_state.get("multi_graph_html")
                        if html_content:
                            layout_suffix = "circular" if layout == "circular" else "linear"
                            st.download_button(
                                label="Download Graph HTML",
                                data=html_content,
                                file_name=f"multi_paper_graph_{layout_suffix}.html",
                                mime="text/html",
                                key="multi_upload_download_html",
                            )
                        else:
                            st.caption("Generate the visualization above first.")

                    with export_col3:
                        st.markdown("**Graph Structure JSON**")
                        st.download_button(
                            label="Download Graph Structure",
                            data=builder.to_json(),
                            file_name="multi_paper_graph_structure.json",
                            mime="application/json",
                            key="multi_upload_download_structure",
                        )
            except Exception as e:
                st.error(f"Error creating visualization: {e}")
