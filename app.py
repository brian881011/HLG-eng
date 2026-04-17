"""
Research Logic Graph Extractor - Streamlit Application
Main application for extracting and visualizing hierarchical logic graphs from research papers
"""

import streamlit as st
from utils import load_custom_css, initialize_session_state
from modes import render_hlg_database_mode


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
    
    mode = "🍃 HLG-Database Mode"
    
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
            index=2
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
        
        if st.session_state.hlg_data:
            st.success("✅ Analysis Complete")
            st.caption("Your analysis data is available in all tabs")
        elif st.session_state.extracted_text:
            st.info("📝 Text Extracted - Ready to Analyze")
        else:
            st.warning("⏳ No data yet - Upload a PDF to start")
    
    render_hlg_database_mode()

# Utility functions are now in utils.py


if __name__ == "__main__":
    main()

