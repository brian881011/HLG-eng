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
from utils import load_custom_css, initialize_session_state
from modes import (
    render_single_paper_mode,
    render_multi_paper_mode,
    render_cross_researcher_mode,
    render_embedding_mode,
    render_hlg_search_mode,
    render_collaboration_proposals_mode
)


# Page configuration
st.set_page_config(
    page_title="Research Logic Graph Extractor",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)


def load_custom_css():
    """Load custom CSS for better styling."""
    st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #4A90E2;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stButton>button {
        width: 100%;
        background-color: #4A90E2;
        color: white;
        font-weight: bold;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        border: none;
    }
    .stButton>button:hover {
        background-color: #357ABD;
    }
    .info-box {
        padding: 1rem;
        border-radius: 8px;
        background-color: #f0f8ff;
        border-left: 4px solid #4A90E2;
        margin: 1rem 0;
    }
    .success-box {
        padding: 1rem;
        border-radius: 8px;
        background-color: #f0fff4;
        border-left: 4px solid #50C878;
        margin: 1rem 0;
    }
    .error-box {
        padding: 1rem;
        border-radius: 8px;
        background-color: #fff5f5;
        border-left: 4px solid #E85D75;
        margin: 1rem 0;
    }
    </style>
    """, unsafe_allow_html=True)


def initialize_session_state():
    """Initialize session state variables."""
    # Single paper mode
    if 'extracted_text' not in st.session_state:
        st.session_state.extracted_text = None
    if 'hlg_data' not in st.session_state:
        st.session_state.hlg_data = None
    if 'graph_html' not in st.session_state:
        st.session_state.graph_html = None
    if 'processing_complete' not in st.session_state:
        st.session_state.processing_complete = False
    
    # Multi-paper mode
    if 'multi_papers' not in st.session_state:
        st.session_state.multi_papers = []  # List of {id, name, text, hlg_data, color}
    if 'multi_graph_data' not in st.session_state:
        st.session_state.multi_graph_data = None
    if 'multi_graph_html' not in st.session_state:
        st.session_state.multi_graph_html = None
    if 'multi_processing_complete' not in st.session_state:
        st.session_state.multi_processing_complete = False
    
    # HLG search mode
    if 'hlg_matching_nodes' not in st.session_state:
        st.session_state.hlg_matching_nodes = None
    if 'hlg_search_text' not in st.session_state:
        st.session_state.hlg_search_text = None
    if 'hlg_subgraph_html' not in st.session_state:
        st.session_state.hlg_subgraph_html = None
    
    # Embedding mode
    if 'embedding_data' not in st.session_state:
        st.session_state.embedding_data = None
    
    # Cross-researcher mode
    if 'cross_researcher_data' not in st.session_state:
        st.session_state.cross_researcher_data = None
    if 'researcher_1_hlg' not in st.session_state:
        st.session_state.researcher_1_hlg = None
    if 'researcher_2_hlg' not in st.session_state:
        st.session_state.researcher_2_hlg = None
    if 'cross_researcher_graph_html' not in st.session_state:
        st.session_state.cross_researcher_graph_html = None
    
    # Debug: Log state status (comment out in production)
    # st.sidebar.markdown("---")
    # st.sidebar.caption("🔍 State Debug Info")
    # st.sidebar.caption(f"extracted_text: {'✅' if st.session_state.extracted_text else '❌'}")
    # st.sidebar.caption(f"hlg_data: {'✅' if st.session_state.hlg_data else '❌'}")
    # st.sidebar.caption(f"processing_complete: {st.session_state.processing_complete}")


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
        ["📄 Single Paper Mode", "📚 Multi-Paper Mode", "👥 Cross-Researcher Mode", "🌐 Embedding Mode", "🔍 HLG Search Mode", "🤝 Collaboration Proposals"],
        horizontal=True,
        help="Single Paper: Analyze one paper | Multi-Paper: Compare multiple papers | Cross-Researcher: Compare two researchers' HLGs | Embedding: 3D visualization of multi-paper nodes | HLG: Semantic search and subgraph extraction | Collaboration Proposals: Generate collaboration proposals from cross-researcher analysis"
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
        model = st.selectbox(
            "LLM Model",
            [
                "anthropic/claude-3.5-sonnet",
                "openai/gpt-4-turbo",
                "openai/gpt-4o",
                "meta-llama/llama-3.1-70b-instruct"
            ],
            index=0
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
        
        if mode == "📄 Single Paper Mode":
            if st.session_state.hlg_data:
                st.success("✅ Analysis Complete")
                st.caption("Your analysis data is available in all tabs")
            elif st.session_state.extracted_text:
                st.info("📝 Text Extracted - Ready to Analyze")
            else:
                st.warning("⏳ No data yet - Upload a PDF to start")
        elif mode == "📚 Multi-Paper Mode":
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
        else:  # Cross-Researcher mode
            if st.session_state.cross_researcher_data:
                st.success("✅ Cross-Researcher Analysis Complete")
                st.caption("Your analysis data is available in all tabs")
            else:
                st.info("📝 Load two HLG JSON files to start cross-researcher analysis")
    
    # ==================== SINGLE PAPER MODE ====================
    if mode == "📄 Single Paper Mode":
        render_single_paper_mode()
    
    # ==================== MULTI-PAPER MODE ====================
    elif mode == "📚 Multi-Paper Mode":
        render_multi_paper_mode()
    
    # ==================== EMBEDDING MODE ====================
    elif mode == "🌐 Embedding Mode":
        render_embedding_mode()
    
    # ==================== HLG SEARCH MODE ====================
    elif mode == "🔍 HLG Search Mode":
        render_hlg_search_mode()
    
    # ==================== COLLABORATION PROPOSALS MODE ====================
    elif mode == "🤝 Collaboration Proposals":
        render_collaboration_proposals_mode()
    
    # ==================== CROSS-RESEARCHER MODE ====================
    else:  # Cross-Researcher mode
        render_cross_researcher_mode()

# Utility functions are now in utils.py


if __name__ == "__main__":
    main()

