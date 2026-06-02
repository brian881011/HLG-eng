"""
Research Logic Graph Extractor - Streamlit Application
Main application for extracting and visualizing hierarchical logic graphs from research papers
"""

import streamlit as st
import os
import json
import tempfile
import colorsys
import numpy as np
from difflib import SequenceMatcher
import networkx as nx
from pdf_extractor import extract_text_from_pdf_bytes, get_pdf_metadata
from llm_parser import LLMParser
from graph_builder import GraphBuilder
import streamlit.components.v1 as components
from utils import (
    LLM_MODEL_OPTIONS,
    get_default_llm_model,
    initialize_session_state,
    llm_model_select_index,
    load_custom_css,
)
from modes import (
    render_single_paper_mode,
    render_hlg_database_mode,
    render_single_dashboard_mode,
    render_multi_paper_mode,
    render_multi_upload_mode,
    render_cross_researcher_mode,
    render_embedding_mode,
    render_hlg_search_mode,
    render_collaboration_proposals_mode,
    render_hierarchy_discovery_mode,
    render_assessment_mode,
    render_baseline_mode,
    render_cross_idea_mode,
)


# Page configuration
st.set_page_config(
    page_title="Research Logic Graph Extractor",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)


def main():
    """Main application function."""
    load_custom_css()
    initialize_session_state()
    
    # Header
    st.markdown('<div class="main-header">🧠 Research Logic Graph Extractor</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">建立論文的問題→形式化→解法三層邏輯圖 (Problem→Formulation→Solution)</div>', unsafe_allow_html=True)
    
    # Mode Selection
    mode = st.radio(
        "Select Mode:",
        [
            "📄 Single Paper Mode",
            "🍃 Single-upload",
            "📊 Single-dashboard",
            "📚 Multi-Paper Mode",
            "🍃 Multi-upload",
            "👥 Cross-Researcher Mode",
            "🌐 Embedding Mode",
            "🔍 HLG Search Mode",
            "🤝 Collaboration Proposals",
            "🔍 Hierarchy Discovery",
            "📋 Assessment Mode",
            "📝 Baseline Mode",
            "💡 Cross-Idea Mode",
        ],
        horizontal=True,
        help=(
            "Single Paper: Analyze one paper | Single-upload: PDF -> HLG -> DB upload | "
            "Single-dashboard: View all saved single-paper records in DB | "
            "Multi-Paper: Compare multiple papers | Multi-upload: Multi-PDF -> multi-HLG -> DB upload | "
            "Cross-Researcher: Compare two researchers' HLGs | Embedding: 3D visualization "
            "of multi-paper nodes | HLG: Semantic search and subgraph extraction | "
            "Collaboration Proposals: Generate collaboration proposals | "
            "Hierarchy Discovery: Discover hierarchical structure from multiple documents | "
            "Assessment Mode: Assess a document against custom criteria | "
            "Baseline Mode: Generate research proposal directly from source document | "
            "Cross-Idea Mode: multi-paper HLG + cross-relations + idea feasibility"
        ),
    )
    
    st.markdown("---")
    
    # Sidebar
    with st.sidebar:
        st.header("📊 About")
        st.markdown("""
        This tool uses LLMs with a **two-pass approach** to extract and visualize the logical structure of research papers.
        
        **Two-Pass (or Three-Pass) Analysis:**
        - 📝 **Pass 1**: Extract all concepts (nodes) from paper
        - 🔗 **Pass 2**: Find ALL relations **grounded in paper text**
        - 🔮 **Pass 3 (Optional)**: Infer contextual nodes & relations
          - Adds concepts not in paper but relevant to research context
          - Infers logical connections and broader research context
          - Visually distinguished with dashed borders/lines
        - ✅ Every element has confidence scores and explanations
        
        **Smart Extraction:**
        - 🎯 Prioritizes key sections (Abstract, Methods, Conclusions)
        - 🚫 Skips low-value content (References, Acknowledgments)
        - ⚡ Optimizes content for LLM analysis
        
        **Three Levels (Problem → Formulation → Solution):**
        - 🔵 **Level 3**: Research field problems & challenges
        - 🟣 **Level 2**: Mathematical/conceptual formulations
        - ⚫ **Level 1**: Technical solutions & algorithms
        
        **Relation Types:**
        
        *Problem → Problem (L3→L3):* causes, contributes-to, related-to, extends, conflicts
        
        *Problem → Formulation (L3→L2):* formulated-as, reduced-to, modeled-as
        
        *Formulation → Solution (L2→L1):* solved-by, implemented-via, optimized-by
        
        *Solution → Formulation (L1→L2):* implements, approximates
        
        *Within-Level (L2→L2, L1→L1):* related-to, improves, extends, conflicts, is-part-of
        
        *Dependencies:* requires, enables
        
        *Validation:* validates, supports
        
        *...or any other type the LLM deems appropriate!*
        """)
        
        st.markdown("---")
        
        # Model selection
        st.header("⚙️ Settings")
        _default_model = get_default_llm_model()
        model = st.selectbox(
            "LLM Model",
            LLM_MODEL_OPTIONS,
            index=llm_model_select_index(_default_model),
            help="Use GPT ids supported by your provider (Highland). Set LLM_MODEL in .env for the default.",
        )
        
        max_chars = st.slider(
            "Max Characters to Process",
            min_value=5000,
            max_value=30000,
            value=15000,
            step=1000,
            help="Longer texts may take more time and tokens"
        )
        
        enable_inference = st.checkbox(
            "🔮 Enable Pass 3: Contextual Inference",
            value=False,
            help="Infer additional context nodes and relations beyond what's in the paper. Uses extra tokens."
        )
        
        st.session_state.model = model
        st.session_state.max_chars = max_chars
        st.session_state.enable_inference = enable_inference
        
        # Status indicator
        st.markdown("---")
        st.header("📊 Current Status")
        
        if mode in ["📄 Single Paper Mode", "🍃 Single-upload"]:
            if st.session_state.hlg_data:
                st.success("✅ Analysis Complete")
                st.caption("Your analysis data is available in all tabs")
            elif st.session_state.extracted_text:
                st.info("📝 Text Extracted - Ready to Analyze")
            else:
                st.warning("⏳ No data yet - Upload a PDF to start")
        elif mode == "📊 Single-dashboard":
            st.info("📊 Dashboard mode - loading saved single-paper rows from MongoDB")
        elif mode in ["📚 Multi-Paper Mode", "🍃 Multi-upload"]:
            if st.session_state.multi_graph_data:
                st.success(f"✅ Multi-Paper Analysis Complete ({len(st.session_state.multi_papers)} papers)")
                st.caption("Your analysis data is available in all tabs")
            elif st.session_state.multi_papers:
                st.info(f"📝 {len(st.session_state.multi_papers)} Paper(s) Ready to Analyze")
        elif mode == "🌐 Embedding Mode":
            if st.session_state.embedding_data:
                st.success("✅ Embedding Visualization Ready")
                st.caption("3D embedding plot is available")
            else:
                st.info("📝 Upload a multi-paper JSON file to generate 3D embeddings")
        elif mode == "🤝 Collaboration Proposals":
            if st.session_state.get('collaboration_proposals'):
                st.success(f"✅ {len(st.session_state.collaboration_proposals)} Proposal(s) Generated")
            elif st.session_state.get('collaboration_uploaded_data'):
                st.info("📝 Data loaded - Ready to generate proposals")
            else:
                st.info("📝 Upload cross-researcher analysis JSON to generate proposals")
        elif mode == "🔍 Hierarchy Discovery":
            if st.session_state.discovery_complete and st.session_state.hierarchy_schema:
                docs_with_graphs = sum(1 for doc in st.session_state.discovered_documents if doc.get('hlg_data'))
                st.success(f"✅ Hierarchy Discovered ({len(st.session_state.discovered_documents)} documents, {docs_with_graphs} graphs extracted)")
                st.caption("Your analysis data is available in all tabs")
            elif st.session_state.discovered_documents:
                st.info(f"📝 {len(st.session_state.discovered_documents)} Document(s) Ready - Discover hierarchy to continue")
            else:
                st.info("📝 Upload 3+ documents to discover their hierarchical structure")
        elif mode == "📋 Assessment Mode":
            if st.session_state.get("assessment_result"):
                st.success("✅ Assessment Complete")
                st.caption("Assessment results are available in the Results tab")
            elif st.session_state.get("assessment_criteria") and st.session_state.get(
                "assessment_document_text"
            ):
                st.info("📝 Criteria and document loaded - Ready to run assessment")
            else:
                st.info(
                    "📝 Upload a criteria TXT file and a PDF/DOCX document in Assessment Mode to start"
                )
        elif mode == "📝 Baseline Mode":
            if st.session_state.get("baseline_proposal"):
                st.success("✅ Research Proposal Generated")
                st.caption("Proposal is available for download")
            elif st.session_state.get("baseline_document_text"):
                st.info("📝 Document loaded - Ready to generate proposal")
            else:
                st.info("📝 Upload a PDF or TXT document in Baseline Mode to start")
        elif mode == "💡 Cross-Idea Mode":
            if st.session_state.get("cross_idea_proposal"):
                st.success("✅ Idea & Feasibility Generated")
                st.caption("Proposal and assessment are ready in the mode tabs")
            elif st.session_state.get("cross_idea_relations_data"):
                st.info("📝 Cross relations ready - generate idea proposal")
            elif st.session_state.get("cross_idea_papers"):
                st.info("📝 Per-paper HLGs ready - run cross-relation analysis")
            else:
                st.info("📝 Upload multiple PDFs in Cross-Idea Mode to begin")
        else:  # Cross-Researcher mode
            if st.session_state.cross_researcher_data:
                st.success("✅ Cross-Researcher Analysis Complete")
                st.caption("Your analysis data is available in all tabs")
            else:
                st.info("📝 Load two HLG JSON files to start cross-researcher analysis")
    
    # ==================== SINGLE PAPER MODE ====================
    if mode == "📄 Single Paper Mode":
        render_single_paper_mode()
    elif mode == "🍃 Single-upload":
        render_hlg_database_mode()
    elif mode == "📊 Single-dashboard":
        render_single_dashboard_mode()
    
    # ==================== MULTI-PAPER MODE ====================
    elif mode == "📚 Multi-Paper Mode":
        render_multi_paper_mode()
    elif mode == "🍃 Multi-upload":
        render_multi_upload_mode()
    
    # ==================== EMBEDDING MODE ====================
    elif mode == "🌐 Embedding Mode":
        render_embedding_mode()
    
    # ==================== HLG SEARCH MODE ====================
    elif mode == "🔍 HLG Search Mode":
        render_hlg_search_mode()
    
    # ==================== COLLABORATION PROPOSALS MODE ====================
    elif mode == "🤝 Collaboration Proposals":
        render_collaboration_proposals_mode()
    
    # ==================== HIERARCHY DISCOVERY MODE ====================
    elif mode == "🔍 Hierarchy Discovery":
        render_hierarchy_discovery_mode()

    # ==================== ASSESSMENT MODE ====================
    elif mode == "📋 Assessment Mode":
        render_assessment_mode()
    
    # ==================== BASELINE MODE ====================
    elif mode == "📝 Baseline Mode":
        render_baseline_mode()
    elif mode == "💡 Cross-Idea Mode":
        render_cross_idea_mode()
    
    # ==================== CROSS-RESEARCHER MODE ====================
    else:  # Cross-Researcher mode
        render_cross_researcher_mode()

# Utility functions are now in utils.py


if __name__ == "__main__":
    main()

