"""
Render HLG-Database Mode.

Focused flow:
1) Upload PDF
2) Analyze paper into HLG
3) Visualize HLG
4) Upload HLG to MongoDB
"""

import streamlit as st
import tempfile
import json
import streamlit.components.v1 as components

from pdf_extractor import extract_text_from_pdf_bytes
from llm_parser import LLMParser
from graph_builder import GraphBuilder
from mongo_store import mongodb_configured, save_single_paper_hlg


def render_hlg_database_mode():
    """Render a streamlined mode for PDF -> HLG -> MongoDB upload."""
    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["📄 Upload PDF", "🔍 Analysis", "🎨 Visualization", "📥 Export", "🍃 Upload to DB"]
    )

    # Tab 1: Upload PDF
    with tab1:
        st.header("📄 Upload Research Paper")
        uploaded_file = st.file_uploader(
            "Choose a PDF file",
            type=["pdf"],
            key="hlg_db_pdf_upload",
            help="Upload a research paper in PDF format",
        )

        if uploaded_file is None:
            st.info("👆 Please upload a PDF file to begin")
        else:
            st.success(f"✅ File uploaded: {uploaded_file.name}")
            if st.button("🔍 Extract Text from PDF", key="hlg_db_extract_pdf"):
                with st.spinner("Extracting text from PDF (section-aware)..."):
                    try:
                        pdf_bytes = uploaded_file.read()
                        text, full_length = extract_text_from_pdf_bytes(
                            pdf_bytes,
                            section_aware=True,
                            max_chars=st.session_state.max_chars,
                        )
                        st.session_state.extracted_text = text
                        st.session_state.full_text_length = full_length

                        # Reset downstream artifacts when source changes.
                        st.session_state.hlg_data = None
                        st.session_state.graph_html = None
                        st.session_state.processing_complete = False
                        st.session_state.eval_result = None

                        extracted_len = len(text)
                        if full_length > extracted_len:
                            st.success(
                                f"✅ Extracted {extracted_len:,} characters (from {full_length:,} total)"
                            )
                        else:
                            st.success(
                                f"✅ Extracted {extracted_len:,} characters (full paper)"
                            )

                        with st.expander("📖 Text Preview (first 1000 characters)"):
                            st.text(text[:1000] + "..." if len(text) > 1000 else text)
                    except Exception as e:
                        st.error(f"❌ Error extracting text: {e}")

    # Tab 2: Analysis
    with tab2:
        st.header("🔍 LLM Analysis")
        if not st.session_state.get("extracted_text"):
            st.warning("⚠️ Please upload and extract text first (Upload PDF tab)")
        else:
            st.markdown(
                f"""
                <div class="info-box">
                <strong>Ready for Analysis</strong><br>
                Text length: {len(st.session_state.extracted_text):,} characters<br>
                Model: {st.session_state.model}<br>
                Pass 3 (Inference): {"✅ Enabled" if st.session_state.get("enable_inference", False) else "❌ Disabled"}
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.button("🚀 Analyze Paper with LLM", key="hlg_db_analyze"):
                with st.spinner("🧠 Analyzing paper structure with LLM..."):
                    try:
                        parser = LLMParser(model=st.session_state.model)
                        hlg_data = parser.parse_paper(
                            st.session_state.extracted_text,
                            max_chars=st.session_state.max_chars,
                            enable_inference=st.session_state.get("enable_inference", False),
                        )
                        st.session_state.hlg_data = hlg_data
                        st.session_state.processing_complete = True
                        st.success("✅ Analysis complete!")
                    except Exception as e:
                        st.error(f"❌ Error during analysis: {e}")

    # Tab 3: Visualization
    with tab3:
        st.header("🎨 Interactive Graph Visualization")

        if not st.session_state.get("hlg_data"):
            st.warning("⚠️ No analysis data available")
            st.info("💡 Complete Upload PDF and Analysis steps first")
        else:
            try:
                layout_option = st.radio(
                    "📐 Layout Style:",
                    ["Linear (Horizontal Lines)", "Circular (Concentric Circles)"],
                    horizontal=True,
                    key="hlg_db_layout",
                )
                layout = (
                    "circular"
                    if layout_option == "Circular (Concentric Circles)"
                    else "linear"
                )

                builder = GraphBuilder(layout=layout)
                G = builder.build_graph(st.session_state.hlg_data)
                _ = G  # keep for parity with other modes and future extension

                stats = builder.get_statistics()
                col1, col2 = st.columns(2)
                col1.metric("Total Nodes", stats["total_nodes"])
                col2.metric("Total Edges", stats["total_edges"])

                with st.spinner("Generating interactive graph..."):
                    net = builder.to_pyvis(height="700px", width="100%")
                    with tempfile.NamedTemporaryFile(
                        delete=False, suffix=".html", mode="w", encoding="utf-8"
                    ) as f:
                        net.save_graph(f.name)
                        st.session_state.graph_html = f.name
                        with open(f.name, "r", encoding="utf-8") as html_file:
                            html_content = html_file.read()
                            components.html(html_content, height=750, scrolling=True)
            except Exception as e:
                st.error(f"❌ Error creating visualization: {e}")

    # Tab 4: Export
    with tab4:
        st.header("📥 Export HLG JSON")

        if not st.session_state.get("hlg_data"):
            st.warning("⚠️ No HLG data available to export")
            st.info("💡 Analyze a paper first, then export the result here")
        else:
            hlg_json = json.dumps(st.session_state.hlg_data, indent=2, ensure_ascii=False)
            st.download_button(
                "⬇️ Download HLG JSON",
                data=hlg_json,
                file_name="hlg_output.json",
                mime="application/json",
                key="hlg_db_download_json",
            )
            st.caption("Downloads the latest analysis result as a JSON file.")

    # Tab 5: Upload to DB
    with tab5:
        st.header("🍃 Upload HLG to MongoDB")

        if not st.session_state.get("hlg_data"):
            st.warning("⚠️ No HLG data available to upload")
            st.info("💡 Analyze a paper first, then upload the result here")
        elif not mongodb_configured():
            st.caption(
                "Set `MONGODB_URI` and optionally `MONGODB_DB` in `.env` or Streamlit secrets."
            )
        else:
            mongo_title = st.text_input(
                "Label (optional)",
                placeholder="e.g. paper title or note",
                key="hlg_db_save_title",
            )
            if st.button("💾 Upload HLG to MongoDB", key="hlg_db_upload_btn"):
                try:
                    doc_id = save_single_paper_hlg(
                        st.session_state.hlg_data,
                        title=mongo_title or None,
                        model=st.session_state.get("model"),
                        eval_result=st.session_state.get("eval_result"),
                    )
                    st.success(f"Uploaded to MongoDB. Document id: `{doc_id}`")
                except Exception as e:
                    st.error(f"❌ MongoDB error: {e}")
