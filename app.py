"""
Research Logic Graph Extractor - Streamlit Application
Main application for extracting and visualizing hierarchical logic graphs from research papers
"""

import streamlit as st
import os
import json
import tempfile
import colorsys
from pdf_extractor import extract_text_from_pdf_bytes, get_pdf_metadata
from llm_parser import LLMParser
from graph_builder import GraphBuilder
import streamlit.components.v1 as components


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
        ["📄 Single Paper Mode", "📚 Multi-Paper Mode", "👥 Cross-Researcher Mode"],
        horizontal=True,
        help="Single Paper: Analyze one paper | Multi-Paper: Compare multiple papers | Cross-Researcher: Compare two researchers' HLGs"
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
    
    # ==================== CROSS-RESEARCHER MODE ====================
    else:  # Cross-Researcher mode
        render_cross_researcher_mode()


def render_single_paper_mode():
    """Render the single paper analysis mode."""
    # Main content
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📁 Load JSON", "📄 Upload PDF", "🔍 Analysis", "🎨 Visualization", "🔍 Self-Evaluation", "💾 Export"])
    
    # Tab 1: Load JSON
    with tab1:
        st.header("📁 Load Analysis from JSON")
        
        st.markdown("""
        **Quick Start: Upload Previously Exported Analysis**
        
        Skip the PDF extraction and LLM analysis steps by uploading a JSON file that was exported from a previous analysis.
        
        **Benefits:**
        - ✅ Instant visualization without LLM API costs
        - 📊 Share analysis results with collaborators
        - 💾 Review past analyses offline
        - ⚡ No waiting for API calls
        
        **Compatible Files:**
        - Files exported from 'Export' tab → 'Download HLG JSON'
        - Any valid hierarchical logic graph JSON with Level1, Level2, Level3 structure
        """)
        
        st.markdown("---")
        
        uploaded_json = st.file_uploader(
            "Choose a JSON file",
            type=['json'],
            key="json_upload_tab",
            help="Upload a hierarchical logic graph JSON file exported from a previous analysis"
        )
        
        if uploaded_json is not None:
            try:
                json_content = json.loads(uploaded_json.read().decode('utf-8'))
                
                # Validate basic structure
                required_keys = ["Level3", "Level2", "Level1"]
                if all(key in json_content for key in required_keys):
                    st.session_state.hlg_data = json_content
                    st.session_state.processing_complete = True
                    
                    st.success(f"✅ Successfully loaded: {uploaded_json.name}")
                    
                    # Show preview of loaded data
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Level 3 Nodes", len(json_content.get("Level3", [])))
                    with col2:
                        st.metric("Level 2 Nodes", len(json_content.get("Level2", [])))
                    with col3:
                        st.metric("Level 1 Nodes", len(json_content.get("Level1", [])))
                    
                    st.info("💡 Go to the 'Visualization' tab to see the interactive graph!")
                    
                    # Show quick preview
                    with st.expander("👁️ Preview Loaded Data"):
                        st.json(json_content)
                else:
                    st.error("❌ Invalid JSON format. Missing required keys: Level3, Level2, or Level1")
                    st.info("💡 Make sure you're uploading a file exported from this application's 'Export' tab.")
                    
            except json.JSONDecodeError as e:
                st.error(f"❌ Invalid JSON file: {str(e)}")
            except Exception as e:
                st.error(f"❌ Error loading JSON: {str(e)}")
        else:
            st.info("👆 Upload a JSON file to get started, or go to 'Upload PDF' tab to analyze a new paper")
    
    # Tab 2: Upload PDF
    with tab2:
        st.header("📄 Upload Research Paper")
        st.caption("Start from scratch by uploading a PDF and running LLM analysis")
        
        uploaded_file = st.file_uploader(
            "Choose a PDF file",
            type=['pdf'],
            help="Upload a research paper in PDF format"
        )
        
        if uploaded_file is not None:
            st.success(f"✅ File uploaded: {uploaded_file.name}")
            
            col1, col2 = st.columns([1, 1])
            
            with col1:
                if st.button("🔍 Extract Text from PDF"):
                    with st.spinner("Extracting text from PDF (section-aware)..."):
                        try:
                            # Extract text with section-aware prioritization
                            pdf_bytes = uploaded_file.read()
                            text, full_length = extract_text_from_pdf_bytes(
                                pdf_bytes,
                                section_aware=True,
                                max_chars=st.session_state.max_chars
                            )
                            st.session_state.extracted_text = text
                            st.session_state.full_text_length = full_length
                            
                            # Reset analysis when new text is extracted
                            st.session_state.hlg_data = None
                            st.session_state.graph_html = None
                            st.session_state.processing_complete = False
                            
                            # Reset to beginning for metadata extraction
                            uploaded_file.seek(0)
                            
                            # Show extraction info with full length comparison
                            extracted_len = len(text)
                            if full_length > extracted_len:
                                st.success(f"✅ Extracted {extracted_len:,} characters (from {full_length:,} total)")
                                st.info(f"ℹ️ Text truncated to priority sections (limit: {st.session_state.max_chars:,} chars). Full paper has {full_length:,} characters.")
                            else:
                                st.success(f"✅ Extracted {extracted_len:,} characters (full paper)")
                            st.info("ℹ️ New text extracted - please run analysis again")
                            
                            # Show preview
                            with st.expander("📖 Text Preview (first 1000 characters)"):
                                st.text(text[:1000] + "..." if len(text) > 1000 else text)
                        
                        except Exception as e:
                            st.error(f"❌ Error extracting text: {str(e)}")
            
            with col2:
                if st.session_state.extracted_text:
                    extracted_len = len(st.session_state.extracted_text)
                    full_len = st.session_state.get('full_text_length', extracted_len)
                    if full_len > extracted_len:
                        st.info(f"📊 Extracted: {extracted_len:,} characters (from {full_len:,} total, limit: {st.session_state.max_chars:,})")
                    else:
                        st.info(f"📊 Text Length: {extracted_len:,} characters (full paper)")
        
        else:
            st.info("👆 Please upload a PDF file to begin")
    
    # Tab 3: Analysis
    with tab3:
        st.header("🔍 LLM Analysis")
        
        if not st.session_state.extracted_text:
            st.warning("⚠️ Please upload and extract text from a PDF first (Tab: Upload)")
        else:
            st.markdown(f"""
            <div class="info-box">
            <strong>Ready for Analysis</strong><br>
            Text length: {len(st.session_state.extracted_text)} characters<br>
            Model: {st.session_state.model}<br>
            Pass 3 (Inference): {"✅ Enabled" if st.session_state.get('enable_inference', False) else "❌ Disabled"}
            </div>
            """, unsafe_allow_html=True)
            
            if st.button("🚀 Analyze Paper with LLM"):
                with st.spinner("🧠 Analyzing paper structure with LLM... This may take a minute..."):
                    try:
                        # Initialize parser
                        parser = LLMParser(model=st.session_state.model)
                        
                        # Parse the paper (with optional Pass 3)
                        hlg_data = parser.parse_paper(
                            st.session_state.extracted_text,
                            max_chars=st.session_state.max_chars,
                            enable_inference=st.session_state.get('enable_inference', False)
                        )
                        
                        st.session_state.hlg_data = hlg_data
                        st.session_state.processing_complete = True
                        
                        st.success("✅ Analysis complete!")
                        
                        # Automatically run deep evaluation
                        with st.spinner("🔍 Running quality evaluation..."):
                            try:
                                eval_result = parser.deep_evaluate_hlg(
                                    hlg_data,
                                    st.session_state.extracted_text
                                )
                                st.session_state.eval_result = eval_result
                                
                                # Display evaluation summary
                                overall_score = eval_result.get("overall_score", 0)
                                score_color = "#50C878" if overall_score >= 8 else "#FFD700" if overall_score >= 6 else "#FFA500" if overall_score >= 4 else "#E85D75"
                                
                                st.markdown(f"""
                                <div style="background: linear-gradient(135deg, {score_color}30 0%, {score_color}10 100%); 
                                            padding: 15px; border-radius: 10px; border-left: 5px solid {score_color}; margin: 15px 0;">
                                    <h3 style="margin: 0; color: {score_color}; font-size: 1.2em;">📊 Quality Assessment: {overall_score}/10</h3>
                                    <p style="margin: 8px 0 0 0; font-size: 0.95em;">{eval_result.get('overall_assessment', '')}</p>
                                    <p style="margin: 5px 0 0 0; font-size: 0.85em; opacity: 0.7;">
                                        ✓ Correctness: {eval_result.get('correctness', {}).get('score', 0)}/10 | 
                                        ⚡ Conciseness: {eval_result.get('conciseness', {}).get('score', 0)}/10 | 
                                        💡 Insightfulness: {eval_result.get('insightfulness', {}).get('score', 0)}/10
                                    </p>
                                </div>
                                """, unsafe_allow_html=True)
                                
                                st.info("💡 See the 'Self-Evaluation' tab for detailed feedback and improvement suggestions")
                                
                            except Exception as e:
                                st.warning(f"⚠️ Evaluation could not be completed: {str(e)}")
                                st.info("💡 You can run evaluation manually in the 'Self-Evaluation' tab")
                        
                        # Display token usage (with Pass 3 if enabled)
                        if "_token_usage" in hlg_data:
                            usage = hlg_data["_token_usage"]
                            has_pass3 = 'pass3_prompt_tokens' in usage
                            
                            st.markdown(f"### 🔢 Token Usage ({('Three' if has_pass3 else 'Two')}-Pass Analysis)")
                            
                            # Total tokens
                            col_t1, col_t2, col_t3 = st.columns(3)
                            col_t1.metric("📝 Total Prompt Tokens", f"{usage['prompt_tokens']:,}")
                            col_t2.metric("💬 Total Completion Tokens", f"{usage['completion_tokens']:,}")
                            col_t3.metric("🔢 Total Tokens", f"{usage['total_tokens']:,}")
                            
                            # Pass breakdown
                            with st.expander("📊 Pass-by-Pass Breakdown"):
                                if has_pass3:
                                    col_p1, col_p2, col_p3 = st.columns(3)
                                else:
                                    col_p1, col_p2 = st.columns(2)
                                
                                with col_p1:
                                    st.markdown("**Pass 1: Node Extraction**")
                                    st.write(f"Prompt: {usage.get('pass1_prompt_tokens', 0):,}")
                                    st.write(f"Completion: {usage.get('pass1_completion_tokens', 0):,}")
                                    st.write(f"Subtotal: {usage.get('pass1_prompt_tokens', 0) + usage.get('pass1_completion_tokens', 0):,}")
                                
                                with col_p2:
                                    st.markdown("**Pass 2: Relation Finding**")
                                    st.write(f"Prompt: {usage.get('pass2_prompt_tokens', 0):,}")
                                    st.write(f"Completion: {usage.get('pass2_completion_tokens', 0):,}")
                                    st.write(f"Subtotal: {usage.get('pass2_prompt_tokens', 0) + usage.get('pass2_completion_tokens', 0):,}")
                                
                                if has_pass3:
                                    with col_p3:
                                        st.markdown("**Pass 3: Contextual Inference**")
                                        st.write(f"Prompt: {usage.get('pass3_prompt_tokens', 0):,}")
                                        st.write(f"Completion: {usage.get('pass3_completion_tokens', 0):,}")
                                        st.write(f"Subtotal: {usage.get('pass3_prompt_tokens', 0) + usage.get('pass3_completion_tokens', 0):,}")
                        
                        # Display overall confidence
                        if "overall_confidence" in hlg_data:
                            st.markdown(f"""
                            <div class="info-box">
                            <strong>🎯 Overall Analysis Confidence: {hlg_data['overall_confidence']}/10</strong><br>
                            {hlg_data.get('overall_explanation', 'N/A')}
                            </div>
                            """, unsafe_allow_html=True)
                        
                        st.markdown("---")
                        
                        # Display results
                        st.subheader("📊 Extracted Logic Graph")
                        
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.markdown("### 🔵 Level 3: Problems")
                            st.caption("Research field problems & challenges")
                            for item in hlg_data.get("Level3", []):
                                st.markdown(f"- {item}")
                        
                        with col2:
                            st.markdown("### 🟣 Level 2: Frameworks")
                            st.caption("Mathematical/conceptual frameworks")
                            for item in hlg_data.get("Level2", []):
                                st.markdown(f"- {item}")
                        
                        with col3:
                            st.markdown("### ⚫ Level 1: Solutions")
                            st.caption("Technical implementations & algorithms")
                            for item in hlg_data.get("Level1", []):
                                st.markdown(f"- {item}")
                        
                        # Relations with confidence scores (PAPER-BASED)
                        st.subheader("🔗 Relations from Paper")
                        relations = hlg_data.get("Relations", [])
                        if relations:
                            for i, rel in enumerate(relations, 1):
                                confidence = rel.get('confidence', 'N/A')
                                explanation = rel.get('explanation', '')
                                source = rel.get('source', '')
                                target = rel.get('target', '')
                                
                                # Get level badges for source and target
                                source_badge = get_node_level_badge(source, hlg_data)
                                target_badge = get_node_level_badge(target, hlg_data)
                                confidence_badge = render_confidence_badge(confidence)
                                
                                st.markdown(f"""
                                **[{i}]** {source_badge} **{source}** → *{rel.get('relation')}* → {target_badge} **{target}** {confidence_badge}
                                """, unsafe_allow_html=True)
                                
                                if explanation:
                                    st.caption(f"💡 {explanation}")
                                
                                st.markdown("")  # Spacing
                        
                        # Display inferred nodes and relations (if Pass 3 was enabled)
                        if "InferredNodes" in hlg_data and hlg_data["InferredNodes"]:
                            st.markdown("---")
                            st.subheader("🔮 Inferred Context (Pass 3)")
                            
                            # Inference confidence
                            if "inference_confidence" in hlg_data:
                                st.markdown(f"""
                                <div class="info-box" style="border-left: 4px solid #9B59B6;">
                                <strong>🎯 Inference Quality: {hlg_data['inference_confidence']}/10</strong><br>
                                {hlg_data.get('inference_explanation', 'N/A')}
                                </div>
                                """, unsafe_allow_html=True)
                            
                            # Inferred Nodes
                            inferred_nodes = hlg_data.get("InferredNodes", [])
                            if inferred_nodes:
                                st.markdown("### 🔮 Inferred Nodes")
                                st.caption("Contextual concepts not explicitly in paper but relevant to understanding")
                                
                                for i, node in enumerate(inferred_nodes, 1):
                                    node_name = node.get('node', 'N/A')
                                    level = node.get('level', 'N/A')
                                    confidence = node.get('confidence', 'N/A')
                                    explanation = node.get('explanation', '')
                                    
                                    # Color code confidence
                                    if isinstance(confidence, (int, float)):
                                        if confidence >= 8:
                                            confidence_color = "#9B59B6"  # Purple
                                        elif confidence >= 6:
                                            confidence_color = "#BB79C6"  # Light purple
                                        elif confidence >= 4:
                                            confidence_color = "#CDA5D6"  # Lighter purple
                                        else:
                                            confidence_color = "#DDB9E6"  # Very light purple
                                        confidence_badge = f'<span style="background-color: {confidence_color}; color: white; padding: 2px 8px; border-radius: 4px; font-weight: bold;">{confidence}/10</span>'
                                    else:
                                        confidence_badge = f'<span style="background-color: #999; color: white; padding: 2px 8px; border-radius: 4px;">N/A</span>'
                                    
                                    st.markdown(f"""
                                    **[{i}]** **{node_name}** ({level}) {confidence_badge}
                                    """, unsafe_allow_html=True)
                                    
                                    if explanation:
                                        st.caption(f"💡 {explanation}")
                                    
                                    st.markdown("")
                            
                            # Inferred Relations
                            inferred_relations = hlg_data.get("InferredRelations", [])
                            if inferred_relations:
                                st.markdown("### 🔮 Inferred Relations")
                                st.caption("Logical connections and transitive relations inferred from graph structure")
                                
                                for i, rel in enumerate(inferred_relations, 1):
                                    confidence = rel.get('confidence', 'N/A')
                                    explanation = rel.get('explanation', '')
                                    source = rel.get('source', '')
                                    target = rel.get('target', '')
                                    
                                    # Get level badges for source and target
                                    source_badge = get_node_level_badge(source, hlg_data)
                                    target_badge = get_node_level_badge(target, hlg_data)
                                    
                                    # Color code confidence (purple theme for inferred)
                                    if isinstance(confidence, (int, float)):
                                        if confidence >= 8:
                                            confidence_color = "#9B59B6"  # Purple
                                        elif confidence >= 6:
                                            confidence_color = "#BB79C6"
                                        elif confidence >= 4:
                                            confidence_color = "#CDA5D6"
                                        else:
                                            confidence_color = "#DDB9E6"
                                        confidence_badge = f'<span style="background-color: {confidence_color}; color: white; padding: 2px 8px; border-radius: 4px; font-weight: bold;">{confidence}/10</span>'
                                    else:
                                        confidence_badge = f'<span style="background-color: #999; color: white; padding: 2px 8px; border-radius: 4px;">N/A</span>'
                                    
                                    st.markdown(f"""
                                    **[{i}]** {source_badge} **{source}** → *{rel.get('relation')}* → {target_badge} **{target}** {confidence_badge}
                                    """, unsafe_allow_html=True)
                                    
                                    if explanation:
                                        st.caption(f"💡 {explanation}")
                                    
                                    st.markdown("")
                        
                    except Exception as e:
                        st.error(f"❌ Error during analysis: {str(e)}")
                        import traceback
                        with st.expander("🐛 Error Details"):
                            st.code(traceback.format_exc())
    
    # Tab 4: Visualization
    with tab4:
        st.header("🎨 Interactive Graph Visualization")
        
        # Show status and clear button
        col_status, col_clear = st.columns([3, 1])
        with col_status:
            if st.session_state.hlg_data:
                st.success("✅ Analysis data loaded - Visualization ready!")
        with col_clear:
            if st.session_state.hlg_data:
                if st.button("🗑️ Clear Data", key="clear_viz_data", help="Clear current analysis data"):
                    st.session_state.hlg_data = None
                    st.session_state.graph_html = None
                    st.session_state.processing_complete = False
                    st.experimental_rerun()
        
        if not st.session_state.hlg_data:
            st.warning("⚠️ No analysis data available")
            
            # Show helpful status
            if st.session_state.extracted_text:
                st.info("💡 Text extracted but not analyzed yet. Go to 'Analysis' tab and click 'Analyze Paper with LLM'")
            else:
                st.info("💡 No data yet. Go to 'Load JSON' tab to upload a previous analysis, or 'Upload PDF' tab to start a new analysis")
        else:
            try:
                # Layout selection
                layout_option = st.radio(
                    "📐 Layout Style:",
                    ["Linear (Horizontal Lines)", "Circular (Concentric Circles)"],
                    horizontal=True,
                    help="Choose how nodes are arranged: Linear = horizontal lines by level, Circular = concentric circles"
                )
                layout = "circular" if layout_option == "Circular (Concentric Circles)" else "linear"
                
                # Build graph with evaluation data if available
                builder = GraphBuilder(layout=layout)
                eval_data = st.session_state.get('eval_result')
                G = builder.build_graph(st.session_state.hlg_data, eval_data=eval_data)
                
                # Show evaluation indicators legend if evaluation data exists
                if eval_data:
                    st.info("""
                    **📊 Evaluation Feedback Integrated:**
                    - 🔴 **Red borders** on nodes indicate evaluation issues (wrong level, hallucination, redundancy)
                    - 🔴 **Red edges** indicate problematic relations (inaccurate, hallucination)
                    - Hover over nodes/edges to see detailed evaluation feedback in tooltips
                    """)
                
                # Display statistics
                stats = builder.get_statistics()
                
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Total Nodes", stats['total_nodes'])
                col2.metric("Total Edges", stats['total_edges'])
                col3.metric("Level 3", stats['level3_nodes'])
                col4.metric("Level 2", stats['level2_nodes'])
                
                st.markdown("---")
                
                # Generate visualization
                with st.spinner("Generating interactive graph..."):
                    net = builder.to_pyvis(height="700px", width="100%")
                    
                    # Save to temporary file
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.html', mode='w', encoding='utf-8') as f:
                        net.save_graph(f.name)
                        st.session_state.graph_html = f.name
                        
                        # Read and display
                        with open(f.name, 'r', encoding='utf-8') as html_file:
                            html_content = html_file.read()
                            components.html(html_content, height=750, scrolling=True)
                
                st.info("💡 **Tip**: Clear hierarchical layout! Level 3 (theory) at top, Level 2 (problems/methods) in middle, Level 1 (techniques) at bottom. Inferred nodes have dashed borders, inferred relations have dashed lines. You can drag nodes and zoom in/out!")
                
            except Exception as e:
                st.error(f"❌ Error creating visualization: {str(e)}")
                import traceback
                with st.expander("🐛 Error Details"):
                    st.code(traceback.format_exc())
    
    # Tab 5: Self-Evaluation
    with tab5:
        st.header("🔍 Self-Evaluation")
        st.caption("Assess how well the HLG represents your paper")
        
        if not st.session_state.hlg_data or not st.session_state.extracted_text:
            st.warning("⚠️ No analysis data available to evaluate")
            
            # Show helpful status
            if st.session_state.extracted_text and not st.session_state.hlg_data:
                st.info("💡 Text extracted but not analyzed yet. Go to 'Analysis' tab and click 'Analyze Paper with LLM'")
            else:
                st.info("💡 No data yet. Go to 'Load JSON' tab to upload a previous analysis, or 'Upload PDF' tab to start a new analysis")
        else:
            st.markdown("""
            Evaluate your Hierarchical Logic Graph across three dimensions:
            - **✓ Correctness**: Factual accuracy and proper grounding
            - **⚡ Conciseness**: Signal-to-noise ratio and clarity
            - **💡 Insightfulness**: Understanding value and narrative quality
            """)
            
            st.markdown("---")
            
            # Two evaluation options
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("⚡ Quick Evaluation")
                st.caption("Instant • Free • Rule-based heuristics")
                st.markdown("""
                **What it checks:**
                - Node connectivity and isolation
                - Level balance (L3/L2/L1 distribution)
                - Density (nodes per 1000 words)
                - Cross-level connections
                - Label length and clarity
                
                **Best for:** Fast quality check
                """)
                
                if st.button("Run Quick Evaluation", key="quick_eval_btn"):
                    with st.spinner("🔍 Running quick heuristic evaluation..."):
                        try:
                            parser = LLMParser(model=st.session_state.model)
                            eval_result = parser.quick_evaluate_hlg(
                                st.session_state.hlg_data,
                                st.session_state.extracted_text
                            )
                            st.session_state.eval_result = eval_result
                            st.success("✅ Quick evaluation complete!")
                        except Exception as e:
                            st.error(f"❌ Error during evaluation: {str(e)}")
            
            with col2:
                st.subheader("🧠 Deep Evaluation")
                st.caption("~30s • Uses tokens • LLM semantic analysis")
                st.markdown("""
                **What it checks:**
                - Semantic accuracy vs paper
                - Missing critical concepts
                - Hallucinations or errors
                - Insightfulness and narrative
                - Specific improvement suggestions
                
                **Best for:** Comprehensive quality assessment
                """)
                
                if st.button("Run Deep Evaluation", key="deep_eval_btn"):
                    with st.spinner("🧠 Running deep LLM evaluation... This may take ~30 seconds..."):
                        try:
                            parser = LLMParser(model=st.session_state.model)
                            eval_result = parser.deep_evaluate_hlg(
                                st.session_state.hlg_data,
                                st.session_state.extracted_text
                            )
                            st.session_state.eval_result = eval_result
                            st.success("✅ Deep evaluation complete!")
                            
                            # Show token usage
                            if "_token_usage" in eval_result:
                                usage = eval_result["_token_usage"]
                                with st.expander("🔢 Token Usage"):
                                    st.write(f"**Prompt tokens:** {usage['prompt_tokens']:,}")
                                    st.write(f"**Completion tokens:** {usage['completion_tokens']:,}")
                                    st.write(f"**Total tokens:** {usage['total_tokens']:,}")
                        except Exception as e:
                            st.error(f"❌ Error during evaluation: {str(e)}")
                            import traceback
                            with st.expander("🐛 Error Details"):
                                st.code(traceback.format_exc())
            
            # Display evaluation results
            if 'eval_result' in st.session_state and st.session_state.eval_result:
                st.markdown("---")
                eval_result = st.session_state.eval_result
                eval_type = eval_result.get("evaluation_type", "unknown")
                
                # Overall score banner
                overall_score = eval_result.get("overall_score", 0)
                score_color = "#50C878" if overall_score >= 8 else "#FFD700" if overall_score >= 6 else "#FFA500" if overall_score >= 4 else "#E85D75"
                
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, {score_color}30 0%, {score_color}10 100%); 
                            padding: 20px; border-radius: 10px; border-left: 5px solid {score_color}; margin: 20px 0;">
                    <h2 style="margin: 0; color: {score_color};">📊 Overall Quality: {overall_score}/10</h2>
                    <p style="margin: 10px 0 0 0; font-size: 1.1em;">{eval_result.get('overall_assessment', '')}</p>
                    <p style="margin: 5px 0 0 0; font-size: 0.9em; opacity: 0.8;">
                        {'⚡ Quick Heuristic Evaluation' if eval_type == 'quick_heuristic' else '🧠 Deep LLM Evaluation'}
                    </p>
                </div>
                """, unsafe_allow_html=True)
                
                # Three dimensions
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    correctness = eval_result.get("correctness", {})
                    score = correctness.get("score", 0)
                    st.markdown(f"### ✓ Correctness: {score}/10")
                    st.caption(correctness.get("explanation", ""))
                    
                    if correctness.get("strengths"):
                        with st.expander("✓ Strengths"):
                            for strength in correctness["strengths"]:
                                st.markdown(f"- {strength}")
                    
                    if correctness.get("issues"):
                        with st.expander("⚠ Issues Found", expanded=True):
                            for issue in correctness["issues"]:
                                st.markdown(f"**{issue.get('type', 'Issue')}**: {issue.get('description', '')}")
                
                with col2:
                    conciseness = eval_result.get("conciseness", {})
                    score = conciseness.get("score", 0)
                    st.markdown(f"### ⚡ Conciseness: {score}/10")
                    st.caption(conciseness.get("explanation", ""))
                    
                    if conciseness.get("suggestions"):
                        with st.expander("💡 Suggestions", expanded=True):
                            for suggestion in conciseness["suggestions"]:
                                st.markdown(f"- {suggestion}")
                    
                    if conciseness.get("issues"):
                        with st.expander("⚠ Issues Found"):
                            for issue in conciseness["issues"]:
                                st.markdown(f"**{issue.get('type', 'Issue')}**: {issue.get('description', '')}")
                
                with col3:
                    insightfulness = eval_result.get("insightfulness", {})
                    score = insightfulness.get("score", 0)
                    st.markdown(f"### 💡 Insightfulness: {score}/10")
                    st.caption(insightfulness.get("explanation", ""))
                    
                    if insightfulness.get("strengths"):
                        with st.expander("✓ Strengths"):
                            for strength in insightfulness["strengths"]:
                                st.markdown(f"- {strength}")
                    
                    if insightfulness.get("missing_insights"):
                        with st.expander("💭 Could Add", expanded=True):
                            for insight in insightfulness["missing_insights"]:
                                st.markdown(f"- {insight}")
                
                # Improvement suggestions
                if eval_result.get("improvement_suggestions"):
                    st.markdown("---")
                    st.markdown("### 🎯 Prioritized Improvement Suggestions")
                    for i, suggestion in enumerate(eval_result["improvement_suggestions"], 1):
                        st.markdown(f"{i}. {suggestion}")
    
    # Tab 6: Export
    with tab6:
        st.header("💾 Export Results")
        
        # Show status at top of tab
        if st.session_state.hlg_data:
            st.success("✅ Analysis data loaded - Export options ready!")
        
        if not st.session_state.hlg_data:
            st.warning("⚠️ No analysis data available to export")
            
            # Show helpful status
            if st.session_state.extracted_text:
                st.info("💡 Text extracted but not analyzed yet. Go to 'Analysis' tab and click 'Analyze Paper with LLM'")
            else:
                st.info("💡 No data yet. Go to 'Load JSON' tab to upload a previous analysis, or 'Upload PDF' tab to start a new analysis")
        else:
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("📄 Download JSON")
                json_str = json.dumps(st.session_state.hlg_data, indent=2, ensure_ascii=False)
                st.download_button(
                    label="⬇️ Download HLG JSON",
                    data=json_str,
                    file_name="hierarchical_logic_graph.json",
                    mime="application/json"
                )
                
                with st.expander("👁️ Preview JSON"):
                    st.json(st.session_state.hlg_data)
            
            with col2:
                st.subheader("🌐 Download Graph HTML")
                
                # Layout selection for HTML export
                export_layout_option = st.radio(
                    "📐 Layout for Export:",
                    ["Linear (Horizontal Lines)", "Circular (Concentric Circles)"],
                    horizontal=True,
                    help="Choose layout style for the exported HTML graph"
                )
                export_layout = "circular" if export_layout_option == "Circular (Concentric Circles)" else "linear"
                
                # Generate HTML with selected layout
                try:
                    builder = GraphBuilder(layout=export_layout)
                    eval_data = st.session_state.get('eval_result')
                    builder.build_graph(st.session_state.hlg_data, eval_data=eval_data)
                    
                    # Generate HTML
                    net = builder.to_pyvis(height="700px", width="100%")
                    
                    # Save to temporary file to get HTML content
                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.html', mode='w', encoding='utf-8')
                    temp_path = temp_file.name
                    temp_file.close()  # Close immediately after getting path
                    
                    net.save_graph(temp_path)
                    
                    # Read the HTML content
                    with open(temp_path, 'r', encoding='utf-8') as html_file:
                        html_content = html_file.read()
                    
                    # Clean up temp file (close file first, then delete)
                    try:
                        os.unlink(temp_path)
                    except:
                        pass  # Ignore errors if file is still locked
                    
                    layout_suffix = "circular" if export_layout == "circular" else "linear"
                    st.download_button(
                        label=f"⬇️ Download Interactive Graph ({export_layout_option})",
                        data=html_content,
                        file_name=f"logic_graph_{layout_suffix}.html",
                        mime="text/html"
                    )
                except Exception as e:
                    st.error(f"❌ Error generating HTML: {str(e)}")
                    st.info("📊 Make sure analysis data is available")
            
            st.markdown("---")
            
            # Export graph structure JSON
            st.subheader("🔗 Download Graph Structure")
            try:
                builder = GraphBuilder()
                builder.build_graph(st.session_state.hlg_data)
                graph_json = builder.to_json()
                
                st.download_button(
                    label="⬇️ Download Graph Structure JSON",
                    data=graph_json,
                    file_name="graph_structure.json",
                    mime="application/json"
                )
            except Exception as e:
                st.error(f"❌ Error generating graph structure: {str(e)}")


def render_confidence_badge(confidence):
    """Helper function to render confidence badge with color coding."""
    if isinstance(confidence, (int, float)):
        if confidence >= 8:
            confidence_color = "#50C878"  # Green
        elif confidence >= 6:
            confidence_color = "#FFD700"  # Yellow
        elif confidence >= 4:
            confidence_color = "#FFA500"  # Orange
        else:
            confidence_color = "#E85D75"  # Red
        return f'<span style="background-color: {confidence_color}; color: white; padding: 2px 8px; border-radius: 4px; font-weight: bold;">{confidence}/10</span>'
    else:
        return f'<span style="background-color: #999; color: white; padding: 2px 8px; border-radius: 4px;">N/A</span>'


def get_node_level_badge(node_name, hlg_data):
    """Helper function to get level badge for a node based on HLG data."""
    # Check Level 3
    if node_name in hlg_data.get("Level3", []):
        return '<span style="background-color: #4A90E2; color: white; padding: 1px 6px; border-radius: 3px; font-size: 0.85em; font-weight: bold;">L3</span>'
    
    # Check Level 2
    if node_name in hlg_data.get("Level2", []):
        return '<span style="background-color: #9B59B6; color: white; padding: 1px 6px; border-radius: 3px; font-size: 0.85em; font-weight: bold;">L2</span>'
    
    # Check Level 1
    if node_name in hlg_data.get("Level1", []):
        return '<span style="background-color: #9B9B9B; color: white; padding: 1px 6px; border-radius: 3px; font-size: 0.85em; font-weight: bold;">L1</span>'
    
    # Check Inferred Nodes
    for inferred_node in hlg_data.get("InferredNodes", []):
        if inferred_node.get("node") == node_name:
            level = inferred_node.get("level", "")
            if level == "Level3":
                return '<span style="background-color: #4A90E2; color: white; padding: 1px 6px; border-radius: 3px; font-size: 0.85em; font-weight: bold; border: 1px dashed white;">L3*</span>'
            elif level == "Level2":
                return '<span style="background-color: #9B59B6; color: white; padding: 1px 6px; border-radius: 3px; font-size: 0.85em; font-weight: bold; border: 1px dashed white;">L2*</span>'
            elif level == "Level1":
                return '<span style="background-color: #9B9B9B; color: white; padding: 1px 6px; border-radius: 3px; font-size: 0.85em; font-weight: bold; border: 1px dashed white;">L1*</span>'
    
    # Unknown level
    return '<span style="background-color: #666; color: white; padding: 1px 6px; border-radius: 3px; font-size: 0.85em;">?</span>'


def hsl_to_hex(h, s, l):
    """Convert HSL color to hex format.
    
    Args:
        h: Hue (0-360)
        s: Saturation (0-100)
        l: Lightness (0-100)
    
    Returns:
        Hex color string (e.g., "#FF0000")
    """
    r, g, b = colorsys.hls_to_rgb(h / 360.0, l / 100.0, s / 100.0)
    return f"#{int(r * 255):02X}{int(g * 255):02X}{int(b * 255):02X}"


def generate_paper_color(index, base_colors):
    """Generate a distinct color for a paper.
    
    Args:
        index: Paper index (0-based)
        base_colors: List of base color dictionaries
        
    Returns:
        Color dictionary with name, hex, and level colors
    """
    # Use predefined colors for first 5 papers
    if index < len(base_colors):
        return base_colors[index]
    
    # Generate distinct colors for papers beyond 5 using HSL color space
    # Distribute colors evenly around the color wheel
    num_extra = index - len(base_colors)
    total_extra = num_extra + 1  # How many extra colors we need
    
    # Use golden angle for even distribution (137.5 degrees)
    hue_step = 137.5
    hue = (len(base_colors) * hue_step + num_extra * hue_step) % 360
    
    # Use medium saturation and lightness for good visibility
    saturation = 70
    lightness = 50
    
    # Generate main color
    hex_color = hsl_to_hex(hue, saturation, lightness)
    
    # Generate level-specific colors (slightly adjusted)
    l3_color = hsl_to_hex(hue, saturation, lightness)
    l2p_color = hsl_to_hex((hue + 30) % 360, saturation - 10, lightness + 10)
    l2m_color = hsl_to_hex((hue + 60) % 360, saturation - 5, lightness + 15)
    l1_color = hsl_to_hex(hue, saturation - 40, lightness + 30)
    
    # Generate color name based on hue
    color_names = {
        (0, 30): "Red", (30, 60): "Orange", (60, 90): "Yellow",
        (90, 150): "Green", (150, 210): "Cyan", (210, 270): "Blue",
        (270, 300): "Indigo", (300, 330): "Violet", (330, 360): "Magenta"
    }
    color_name = "Custom"
    for (start, end), name in color_names.items():
        if start <= hue < end:
            color_name = name
            break
    
    return {
        "name": f"{color_name} {index + 1}",
        "hex": hex_color,
        "l3": l3_color,
        "l2p": l2p_color,
        "l2m": l2m_color,
        "l1": l1_color
    }


def render_cross_researcher_mode():
    """Render the cross-researcher analysis mode."""
    st.header("👥 Cross-Researcher Analysis Mode")
    st.markdown("Compare two researchers' hierarchical logic graphs to find cross-researcher relations.")
    
    # Initialize session state
    if 'cross_researcher_data' not in st.session_state:
        st.session_state.cross_researcher_data = None
    if 'researcher_1_hlg' not in st.session_state:
        st.session_state.researcher_1_hlg = None
    if 'researcher_2_hlg' not in st.session_state:
        st.session_state.researcher_2_hlg = None
    
    tab1, tab2, tab3, tab4 = st.tabs(["📁 Load HLGs", "🔍 Analysis", "🎨 Visualization", "💾 Export"])
    
    # Tab 1: Load HLGs
    with tab1:
        st.markdown("### Load Researcher HLGs")
        st.caption("Upload two HLG JSON files exported from Multi-Paper Mode (one for each researcher)")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### Researcher 1 (R1)")
            r1_file = st.file_uploader(
                "Upload R1 HLG JSON",
                type=['json'],
                key="r1_hlg_upload",
                help="Upload the HLG JSON file for Researcher 1"
            )
            
            if r1_file is not None:
                try:
                    r1_data = json.load(r1_file)
                    # Validate it's a multi-paper HLG structure
                    if 'papers' in r1_data and 'cross_paper_relations' in r1_data:
                        st.session_state.researcher_1_hlg = r1_data
                        st.success(f"✅ R1 HLG loaded: {len(r1_data.get('papers', []))} papers")
                    else:
                        st.error("❌ Invalid HLG format. Please upload a JSON file exported from Multi-Paper Mode.")
                except json.JSONDecodeError:
                    st.error("❌ Invalid JSON file. Please check the file format.")
        
        with col2:
            st.markdown("#### Researcher 2 (R2)")
            r2_file = st.file_uploader(
                "Upload R2 HLG JSON",
                type=['json'],
                key="r2_hlg_upload",
                help="Upload the HLG JSON file for Researcher 2"
            )
            
            if r2_file is not None:
                try:
                    r2_data = json.load(r2_file)
                    # Validate it's a multi-paper HLG structure
                    if 'papers' in r2_data and 'cross_paper_relations' in r2_data:
                        st.session_state.researcher_2_hlg = r2_data
                        st.success(f"✅ R2 HLG loaded: {len(r2_data.get('papers', []))} papers")
                    else:
                        st.error("❌ Invalid HLG format. Please upload a JSON file exported from Multi-Paper Mode.")
                except json.JSONDecodeError:
                    st.error("❌ Invalid JSON file. Please check the file format.")
        
        # Show loaded HLG summaries
        if st.session_state.researcher_1_hlg and st.session_state.researcher_2_hlg:
            st.markdown("---")
            st.markdown("### HLG Summaries")
            
            col1, col2 = st.columns(2)
            
            with col1:
                r1_hlg = st.session_state.researcher_1_hlg
                r1_papers = r1_hlg.get('papers', [])
                total_r1_nodes = sum(
                    len(p.get('hlg_data', {}).get('Level3', [])) +
                    len(p.get('hlg_data', {}).get('Level2', [])) +
                    len(p.get('hlg_data', {}).get('Level1', []))
                    for p in r1_papers
                )
                st.markdown(f"**Researcher 1 (R1):**")
                st.markdown(f"- Papers: {len(r1_papers)}")
                st.markdown(f"- Total Nodes: {total_r1_nodes}")
                st.markdown(f"- Cross-Paper Relations: {len(r1_hlg.get('cross_paper_relations', []))}")
            
            with col2:
                r2_hlg = st.session_state.researcher_2_hlg
                r2_papers = r2_hlg.get('papers', [])
                total_r2_nodes = sum(
                    len(p.get('hlg_data', {}).get('Level3', [])) +
                    len(p.get('hlg_data', {}).get('Level2', [])) +
                    len(p.get('hlg_data', {}).get('Level1', []))
                    for p in r2_papers
                )
                st.markdown(f"**Researcher 2 (R2):**")
                st.markdown(f"- Papers: {len(r2_papers)}")
                st.markdown(f"- Total Nodes: {total_r2_nodes}")
                st.markdown(f"- Cross-Paper Relations: {len(r2_hlg.get('cross_paper_relations', []))}")
    
    # Tab 2: Analysis
    with tab2:
        st.markdown("### Cross-Researcher Relation Analysis")
        
        if not st.session_state.researcher_1_hlg or not st.session_state.researcher_2_hlg:
            st.warning("⚠️ Please load both HLG files in the 'Load HLGs' tab first.")
        else:
            if st.button("🔍 Find Cross-Researcher Relations"):
                with st.spinner("Analyzing cross-researcher relations..."):
                    try:
                        parser = LLMParser(model=st.session_state.model)
                        
                        # Combine all papers from each researcher into a single HLG structure
                        def combine_researcher_hlg(multi_paper_data):
                            """Combine multiple papers into a single HLG structure."""
                            combined = {
                                "Level3": [],
                                "Level2": [],
                                "Level1": [],
                                "Relations": []
                            }
                            
                            for paper in multi_paper_data.get('papers', []):
                                hlg = paper.get('hlg_data', {})
                                # Collect unique nodes (avoid duplicates)
                                for level in ["Level3", "Level2", "Level1"]:
                                    for node in hlg.get(level, []):
                                        if node not in combined[level]:
                                            combined[level].append(node)
                                
                                # Collect intra-paper relations
                                for rel in hlg.get("Relations", []):
                                    combined["Relations"].append(rel)
                            
                            return combined
                        
                        r1_combined_hlg = combine_researcher_hlg(st.session_state.researcher_1_hlg)
                        r2_combined_hlg = combine_researcher_hlg(st.session_state.researcher_2_hlg)
                        
                        # Find cross-researcher relations
                        cross_researcher_result = parser.find_cross_researcher_relations(
                            r1_combined_hlg,
                            r2_combined_hlg
                        )
                        
                        # Store results
                        st.session_state.cross_researcher_data = {
                            "researcher_1": {
                                "name": "R1",
                                "hlg_data": r1_combined_hlg,
                                "original_data": st.session_state.researcher_1_hlg
                            },
                            "researcher_2": {
                                "name": "R2",
                                "hlg_data": r2_combined_hlg,
                                "original_data": st.session_state.researcher_2_hlg
                            },
                            "cross_researcher_relations": cross_researcher_result.get("relations", []),
                            "overall_confidence": cross_researcher_result.get("overall_confidence", 0),
                            "overall_explanation": cross_researcher_result.get("overall_explanation", ""),
                            "_token_usage": cross_researcher_result.get("_token_usage", {})
                        }
                        
                        st.success(f"✅ Cross-Researcher Analysis Complete!")
                        st.experimental_rerun()
                        
                    except Exception as e:
                        st.error(f"❌ Error during analysis: {str(e)}")
                        import traceback
                        st.code(traceback.format_exc())
            
            # Display results if available
            if st.session_state.cross_researcher_data:
                st.markdown("---")
                st.markdown("### Analysis Results")
                
                relations = st.session_state.cross_researcher_data.get("cross_researcher_relations", [])
                overall_confidence = st.session_state.cross_researcher_data.get("overall_confidence", 0)
                overall_explanation = st.session_state.cross_researcher_data.get("overall_explanation", "")
                
                col1, col2 = st.columns(2)
                col1.metric("Cross-Researcher Relations", len(relations))
                col2.metric("Overall Confidence", f"{overall_confidence}/10")
                
                if overall_explanation:
                    st.info(f"💡 {overall_explanation}")
                
                if relations:
                    st.markdown("#### Cross-Researcher Relations")
                    for i, rel in enumerate(relations, 1):
                        source = rel.get("source", "N/A")
                        source_researcher = rel.get("source_researcher", "N/A")
                        target = rel.get("target", "N/A")
                        target_researcher = rel.get("target_researcher", "N/A")
                        rel_type = rel.get("relation", "N/A")
                        confidence = rel.get("confidence", "N/A")
                        explanation = rel.get("explanation", "")
                        
                        st.markdown(f"**[{i}] [{source_researcher}] {source} → *{rel_type}* → [{target_researcher}] {target}** (Confidence: {confidence}/10)")
                        if explanation:
                            st.caption(f"💡 {explanation}")
                        st.markdown("")
                else:
                    st.info("ℹ️ No cross-researcher relations found.")
    
    # Tab 3: Visualization
    with tab3:
        st.markdown("### Cross-Researcher Graph Visualization")
        
        if not st.session_state.cross_researcher_data:
            st.warning("⚠️ Please run analysis in the 'Analysis' tab first.")
        else:
            # Layout selection
            layout_option = st.radio(
                "📐 Layout Style:",
                ["Linear (Horizontal Lines)", "Circular (Concentric Circles)"],
                horizontal=True,
                help="Choose how nodes are arranged"
            )
            layout = "circular" if layout_option == "Circular (Concentric Circles)" else "linear"
            
            try:
                builder = GraphBuilder(layout=layout)
                G = builder.build_cross_researcher_graph(st.session_state.cross_researcher_data)
                
                # Display statistics
                stats = builder.get_statistics()
                col1, col2, col3 = st.columns(3)
                col1.metric("Total Nodes", stats['total_nodes'])
                col2.metric("Total Edges", stats['total_edges'])
                col3.metric("Cross-Researcher Relations", len(st.session_state.cross_researcher_data.get('cross_researcher_relations', [])))
                
                st.markdown("---")
                
                # Generate visualization
                with st.spinner("Generating interactive graph..."):
                    net = builder.to_pyvis(height="700px", width="100%")
                    
                    # Save to temporary file
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.html', mode='w', encoding='utf-8') as f:
                        net.save_graph(f.name)
                        st.session_state.cross_researcher_graph_html = f.name
                        
                        # Read and display
                        with open(f.name, 'r', encoding='utf-8') as html_file:
                            html_content = html_file.read()
                            components.html(html_content, height=750, scrolling=True)
                
            except Exception as e:
                st.error(f"❌ Error generating visualization: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
    
    # Tab 4: Export
    with tab4:
        st.markdown("### Export Results")
        
        if not st.session_state.cross_researcher_data:
            st.warning("⚠️ No cross-researcher analysis data available to export.")
        else:
            # Export JSON
            json_str = json.dumps(st.session_state.cross_researcher_data, indent=2, ensure_ascii=False)
            st.download_button(
                label="📥 Download Cross-Researcher Analysis (JSON)",
                data=json_str,
                file_name="cross_researcher_analysis.json",
                mime="application/json"
            )
            
            # Export HTML graph if available
            if 'cross_researcher_graph_html' in st.session_state:
                with open(st.session_state.cross_researcher_graph_html, 'r', encoding='utf-8') as f:
                    html_content = f.read()
                    st.download_button(
                        label="📥 Download Interactive Graph (HTML)",
                        data=html_content,
                        file_name="cross_researcher_graph.html",
                        mime="text/html"
                    )


def render_multi_paper_mode():
    """Render the multi-paper analysis mode."""
    # Define paper colors for visualization
    PAPER_COLORS = [
        {"name": "Blue", "hex": "#4A90E2", "l3": "#4A90E2", "l2p": "#9B59B6", "l2m": "#50C878", "l1": "#9B9B9B"},
        {"name": "Red", "hex": "#E74C3C", "l3": "#E74C3C", "l2p": "#E67E22", "l2m": "#F39C12", "l1": "#BDC3C7"},
        {"name": "Green", "hex": "#27AE60", "l3": "#27AE60", "l2p": "#16A085", "l2m": "#1ABC9C", "l1": "#95A5A6"},
        {"name": "Purple", "hex": "#8E44AD", "l3": "#8E44AD", "l2p": "#9B59B6", "l2m": "#BB79C6", "l1": "#A9AEAF"},
        {"name": "Orange", "hex": "#D35400", "l3": "#D35400", "l2p": "#E67E22", "l2m": "#F39C12", "l1": "#BDC3C7"}
    ]
    
    st.header("📚 Multi-Paper Comparison Mode")
    st.markdown("Upload and compare multiple research papers to find cross-paper relations and insights.")
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📁 Load JSON", "📄 Upload Papers", "🔍 Analysis", "🎨 Visualization", "💾 Export"])
    
    # Tab 1: Load JSON
    with tab1:
        st.header("📁 Load Multi-Paper Analysis from JSON")
        
        st.markdown("""
        **Quick Start: Upload Previously Exported Multi-Paper Analysis**
        
        Skip the PDF extraction and LLM analysis steps by uploading a JSON file that was exported from a previous multi-paper analysis.
        
        **Benefits:**
        - ✅ Instant visualization without LLM API costs
        - 📊 Share analysis results with collaborators
        - 💾 Review past comparative analyses offline
        - ⚡ No waiting for expensive multi-paper API calls
        - 🎨 Includes all papers and cross-paper relations
        
        **Compatible Files:**
        - Files exported from 'Export' tab → 'Download Multi-Paper Analysis JSON'
        - Any valid multi-paper analysis JSON with 'papers' array structure
        """)
        
        st.markdown("---")
        
        uploaded_json = st.file_uploader(
            "Choose a multi-paper JSON file",
            type=['json'],
            key="multi_json_upload_tab",
            help="Upload a multi-paper analysis JSON file exported from a previous analysis"
        )
        
        if uploaded_json is not None:
            try:
                json_content = json.loads(uploaded_json.read().decode('utf-8'))
                
                # Validate multi-paper structure
                if "papers" in json_content and isinstance(json_content.get("papers"), list):
                    # Ensure papers have color info
                    for idx, paper in enumerate(json_content["papers"]):
                        if "color" not in paper or not paper["color"]:
                            paper["color"] = generate_paper_color(idx, PAPER_COLORS)
                    
                    st.session_state.multi_graph_data = json_content
                    st.session_state.multi_papers = json_content["papers"]
                    st.session_state.multi_processing_complete = True
                    
                    st.success(f"✅ Successfully loaded: {uploaded_json.name}")
                    
                    # Show preview of loaded data
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Papers Loaded", len(json_content["papers"]))
                    with col2:
                        total_relations = sum(
                            len(p.get('hlg_data', {}).get('Relations', []))
                            for p in json_content["papers"]
                        )
                        st.metric("Intra-Paper Relations", total_relations)
                    with col3:
                        cross_relations = len(json_content.get('cross_paper_relations', []))
                        st.metric("Cross-Paper Relations", cross_relations)
                    
                    st.info("💡 Go to the 'Visualization' tab to see the interactive multi-paper graph!")
                    
                    # Show papers list
                    st.markdown("### 📚 Loaded Papers:")
                    for idx, paper in enumerate(json_content["papers"]):
                        color = paper.get('color', PAPER_COLORS[0])
                        st.markdown(f"**{idx+1}.** {paper.get('name', 'Unknown')} - <span style='background-color: {color['hex']}; color: white; padding: 2px 8px; border-radius: 4px;'>{color['name']}</span>", unsafe_allow_html=True)
                    
                    # Show quick preview
                    with st.expander("👁️ Preview Loaded Data"):
                        # Don't show full text to keep it manageable
                        preview_data = json_content.copy()
                        for paper in preview_data.get("papers", []):
                            if "text" in paper:
                                paper["text"] = f"{paper['text'][:200]}... (truncated)"
                        st.json(preview_data)
                else:
                    st.error("❌ Invalid multi-paper JSON format. Missing 'papers' array")
                    st.info("💡 Make sure you're uploading a file exported from this application's 'Export' tab in Multi-Paper mode.")
                    
            except json.JSONDecodeError as e:
                st.error(f"❌ Invalid JSON file: {str(e)}")
            except Exception as e:
                st.error(f"❌ Error loading JSON: {str(e)}")
        else:
            st.info("👆 Upload a multi-paper JSON file to get started, or go to 'Upload Papers' tab to analyze new papers")
    
    # Tab 2: Upload Papers
    with tab2:
        st.header("📄 Upload Research Papers")
        st.markdown("Upload 2-5 papers for comparative analysis")
        st.caption("Start from scratch by uploading PDFs and running multi-paper LLM analysis")
        
        # File uploader for multiple files
        uploaded_files = st.file_uploader(
            "Choose PDF files",
            type=['pdf'],
            accept_multiple_files=True,
            help="Upload 2-5 research papers in PDF format"
        )
        
        if uploaded_files:
            st.success(f"✅ {len(uploaded_files)} file(s) uploaded")
            
            # Display uploaded papers
            st.subheader("📋 Uploaded Papers")
            
            for idx, uploaded_file in enumerate(uploaded_files):
                color = generate_paper_color(idx, PAPER_COLORS)
                
                col1, col2, col3 = st.columns([3, 2, 1])
                
                with col1:
                    st.markdown(f"**Paper {idx+1}:** {uploaded_file.name}")
                    st.markdown(f"<span style='background-color: {color['hex']}; color: white; padding: 2px 8px; border-radius: 4px;'>{color['name']}</span>", unsafe_allow_html=True)
                
                with col2:
                    # Check if already extracted
                    existing_paper = next((p for p in st.session_state.multi_papers if p['name'] == uploaded_file.name), None)
                    if existing_paper and existing_paper.get('text'):
                        st.success(f"✓ Extracted ({len(existing_paper['text'])} chars)")
                    else:
                        st.info("⏳ Not extracted")
                
                with col3:
                    if st.button(f"🗑️", key=f"remove_{idx}"):
                        st.session_state.multi_papers = [p for p in st.session_state.multi_papers if p['name'] != uploaded_file.name]
                        st.experimental_rerun()
            
            st.markdown("---")
            
            # Extract all papers button
            if st.button("🔍 Extract Text from All Papers"):
                with st.spinner("Extracting text from all papers..."):
                    try:
                        st.session_state.multi_papers = []
                        
                        for idx, uploaded_file in enumerate(uploaded_files):
                            color = generate_paper_color(idx, PAPER_COLORS)
                            
                            # Extract text
                            pdf_bytes = uploaded_file.read()
                            text, full_length = extract_text_from_pdf_bytes(
                                pdf_bytes,
                                section_aware=True,
                                max_chars=st.session_state.max_chars
                            )
                            
                            # Store paper data
                            paper_data = {
                                'id': f"paper_{idx+1}",
                                'name': uploaded_file.name,
                                'text': text,
                                'full_text_length': full_length,
                                'color': color,
                                'hlg_data': None
                            }
                            st.session_state.multi_papers.append(paper_data)
                            
                            # Reset to beginning for next iteration
                            uploaded_file.seek(0)
                        
                        st.success(f"✅ Extracted text from {len(st.session_state.multi_papers)} papers!")
                        
                        # Show preview
                        with st.expander("📖 Preview Extracted Texts"):
                            for paper in st.session_state.multi_papers:
                                extracted_len = len(paper['text'])
                                full_len = paper.get('full_text_length', extracted_len)
                                if full_len > extracted_len:
                                    st.markdown(f"**{paper['name']}** - Extracted: {extracted_len:,} chars (from {full_len:,} total)")
                                else:
                                    st.markdown(f"**{paper['name']}** - {extracted_len:,} chars (full paper)")
                                st.text(paper['text'][:500] + "..." if len(paper['text']) > 500 else paper['text'])
                                st.markdown("---")
                    
                    except Exception as e:
                        st.error(f"❌ Error extracting text: {str(e)}")
        
        else:
            st.info("👆 Please upload 2 or more PDF files to begin")
        
        # Display current papers in session
        if st.session_state.multi_papers:
            st.markdown("---")
            st.subheader("✅ Papers Ready for Analysis")
            for paper in st.session_state.multi_papers:
                st.markdown(f"- **{paper['name']}** ({len(paper['text'])} chars) - {paper['color']['name']}")
    
    # Tab 3: Analysis
    with tab3:
        st.header("🔍 Multi-Paper Analysis")
        
        if not st.session_state.multi_papers or len(st.session_state.multi_papers) < 2:
            st.warning("⚠️ Please upload and extract text from at least 2 papers (Tab: Upload Papers)")
        else:
            st.markdown(f"""
            <div class="info-box">
            <strong>Ready for Analysis</strong><br>
            Papers: {len(st.session_state.multi_papers)}<br>
            Model: {st.session_state.model}<br>
            Pass 3 (Inference): {"✅ Enabled" if st.session_state.get('enable_inference', False) else "❌ Disabled"}
            </div>
            """, unsafe_allow_html=True)
            
            if st.button("🚀 Analyze All Papers & Find Cross-Paper Relations"):
                with st.spinner("🧠 Analyzing papers... This may take a few minutes..."):
                    try:
                        parser = LLMParser(model=st.session_state.model)
                        
                        # Phase 1: Analyze each paper individually
                        st.markdown("### Phase 1: Analyzing Individual Papers")
                        progress_bar = st.progress(0)
                        
                        for idx, paper in enumerate(st.session_state.multi_papers):
                            st.write(f"📄 Analyzing {paper['name']}...")
                            
                            hlg_data = parser.parse_paper(
                                paper['text'],
                                max_chars=st.session_state.max_chars,
                                enable_inference=st.session_state.get('enable_inference', False)
                            )
                            
                            paper['hlg_data'] = hlg_data
                            progress_bar.progress((idx + 1) / len(st.session_state.multi_papers))
                        
                        st.success("✅ Phase 1 Complete: All papers analyzed individually")
                        
                        # Phase 2: Find cross-paper relations
                        st.markdown("### Phase 2: Finding Cross-Paper Relations")
                        
                        cross_paper_data = parser.find_cross_paper_relations(
                            st.session_state.multi_papers
                        )
                        
                        st.session_state.multi_graph_data = {
                            'papers': st.session_state.multi_papers,
                            'cross_paper_relations': cross_paper_data.get('relations', []),
                            'cross_paper_confidence': cross_paper_data.get('overall_confidence', 'N/A'),
                            'cross_paper_explanation': cross_paper_data.get('overall_explanation', ''),
                            '_cross_paper_token_usage': cross_paper_data.get('_token_usage', {})
                        }
                        
                        st.session_state.multi_processing_complete = True
                        st.success("✅ Phase 2 Complete: Cross-paper relations identified!")
                        
                        # Display results
                        st.markdown("---")
                        st.subheader("📊 Analysis Results")
                        
                        # Display per-paper relations in separate blocks
                        for paper in st.session_state.multi_papers:
                            hlg = paper['hlg_data']
                            paper_color = paper['color']['hex']
                            
                            st.markdown("---")
                            
                            # Paper header with color
                            st.markdown(f"""
                            <div style="background-color: {paper_color}; color: white; padding: 15px; border-radius: 8px; margin-bottom: 10px;">
                                <h3 style="margin: 0;">📄 {paper['name']}</h3>
                                <p style="margin: 5px 0 0 0; opacity: 0.9; font-size: 0.9em;">Intra-Paper Relations</p>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            # Statistics
                            col1, col2, col3, col4 = st.columns(4)
                            with col1:
                                st.metric("Level 3 Nodes", len(hlg.get('Level3', [])))
                            with col2:
                                st.metric("Level 2 Nodes", len(hlg.get('Level2', [])))
                            with col3:
                                st.metric("Level 1 Nodes", len(hlg.get('Level1', [])))
                            with col4:
                                st.metric("Relations", len(hlg.get('Relations', [])))
                            
                            # Display relations with confidence scores and explanations
                            relations = hlg.get('Relations', [])
                            if relations:
                                st.markdown(f"#### 🔗 {len(relations)} Relations Found")
                                
                                for i, rel in enumerate(relations, 1):
                                    confidence = rel.get('confidence', 'N/A')
                                    explanation = rel.get('explanation', '')
                                    source = rel.get('source', '')
                                    target = rel.get('target', '')
                                    
                                    # Get level badges for source and target
                                    source_badge = get_node_level_badge(source, hlg)
                                    target_badge = get_node_level_badge(target, hlg)
                                    confidence_badge = render_confidence_badge(confidence)
                                    
                                    st.markdown(f"""
                                    **[{i}]** {source_badge} **{source}** → *{rel.get('relation')}* → {target_badge} **{target}** {confidence_badge}
                                    """, unsafe_allow_html=True)
                                    
                                    if explanation:
                                        st.caption(f"💡 {explanation}")
                                    
                                    st.markdown("")  # Spacing
                            else:
                                st.info("No intra-paper relations found.")
                            
                            # Show token usage in expander
                            if "_token_usage" in hlg:
                                with st.expander(f"🔢 Token Usage for {paper['name'][:30]}..."):
                                    usage = hlg["_token_usage"]
                                    col1, col2, col3 = st.columns(3)
                                    col1.metric("Prompt", f"{usage.get('prompt_tokens', 0):,}")
                                    col2.metric("Completion", f"{usage.get('completion_tokens', 0):,}")
                                    col3.metric("Total", f"{usage.get('total_tokens', 0):,}")
                        
                        # Cross-paper relations (separate block)
                        st.markdown("---")
                        
                        st.markdown("""
                        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 15px; border-radius: 8px; margin-bottom: 10px;">
                            <h3 style="margin: 0;">🔗 Cross-Paper Relations</h3>
                            <p style="margin: 5px 0 0 0; opacity: 0.9; font-size: 0.9em;">Relations between concepts from different papers</p>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        cross_paper_relations = st.session_state.multi_graph_data.get('cross_paper_relations', [])
                        
                        if cross_paper_relations:
                            # Overall confidence
                            st.markdown(f"""
                            <div class="info-box">
                            <strong>🎯 Cross-Paper Analysis Confidence: {st.session_state.multi_graph_data['cross_paper_confidence']}/10</strong><br>
                            {st.session_state.multi_graph_data['cross_paper_explanation']}
                            </div>
                            """, unsafe_allow_html=True)
                            
                            st.markdown(f"#### 🔗 {len(cross_paper_relations)} Cross-Paper Relations Found")
                            
                            for i, rel in enumerate(cross_paper_relations, 1):
                                confidence = rel.get('confidence', 'N/A')
                                explanation = rel.get('explanation', '')
                                source_paper_id = rel.get('source_paper', 'Unknown')
                                target_paper_id = rel.get('target_paper', 'Unknown')
                                source = rel.get('source', '')
                                target = rel.get('target', '')
                                
                                # Find paper colors and names
                                source_paper_data = next((p for p in st.session_state.multi_papers if p['id'] == source_paper_id), None)
                                target_paper_data = next((p for p in st.session_state.multi_papers if p['id'] == target_paper_id), None)
                                
                                source_color = source_paper_data['color']['hex'] if source_paper_data else '#666'
                                target_color = target_paper_data['color']['hex'] if target_paper_data else '#666'
                                source_name = source_paper_data['name'][:25] if source_paper_data else source_paper_id
                                target_name = target_paper_data['name'][:25] if target_paper_data else target_paper_id
                                
                                # Get level badges from respective papers
                                source_level_badge = get_node_level_badge(source, source_paper_data['hlg_data']) if source_paper_data else ''
                                target_level_badge = get_node_level_badge(target, target_paper_data['hlg_data']) if target_paper_data else ''
                                
                                confidence_badge = render_confidence_badge(confidence)
                                
                                st.markdown(f"""
                                **[{i}]** <span style="background-color: {source_color}; color: white; padding: 2px 6px; border-radius: 3px;" title="{source_paper_data['name'] if source_paper_data else source_paper_id}">{source_name}</span> 
                                {source_level_badge} **{source}** → *{rel.get('relation')}* → 
                                <span style="background-color: {target_color}; color: white; padding: 2px 6px; border-radius: 3px;" title="{target_paper_data['name'] if target_paper_data else target_paper_id}">{target_name}</span> 
                                {target_level_badge} **{target}** {confidence_badge}
                                """, unsafe_allow_html=True)
                                
                                if explanation:
                                    st.caption(f"💡 {explanation}")
                                
                                st.markdown("")  # Spacing
                        else:
                            st.info("ℹ️ No cross-paper relations found. This may indicate that the papers cover different topics or use different terminology.")
                        
                        # Overall Token usage summary
                        st.markdown("---")
                        with st.expander("🔢 Overall Token Usage Summary"):
                            st.markdown("#### Per-Paper Analysis (Phase 1)")
                            for paper in st.session_state.multi_papers:
                                if "_token_usage" in paper['hlg_data']:
                                    usage = paper['hlg_data']['_token_usage']
                                    st.markdown(f"**{paper['name'][:40]}...**: {usage.get('total_tokens', 0):,} tokens")
                            
                            st.markdown("#### Cross-Paper Analysis (Phase 2)")
                            if '_cross_paper_token_usage' in st.session_state.multi_graph_data:
                                usage = st.session_state.multi_graph_data['_cross_paper_token_usage']
                                st.markdown(f"**Cross-Paper Relations**: {usage.get('total_tokens', 0):,} tokens")
                            
                            st.markdown("#### Grand Total")
                            total_tokens = sum(
                                p['hlg_data'].get('_token_usage', {}).get('total_tokens', 0) 
                                for p in st.session_state.multi_papers
                            )
                            if '_cross_paper_token_usage' in st.session_state.multi_graph_data:
                                total_tokens += st.session_state.multi_graph_data['_cross_paper_token_usage'].get('total_tokens', 0)
                            st.markdown(f"**🎯 Total Tokens Used**: {total_tokens:,}")
                        
                    except Exception as e:
                        st.error(f"❌ Error during analysis: {str(e)}")
                        import traceback
                        with st.expander("🐛 Error Details"):
                            st.code(traceback.format_exc())
    
    # Tab 4: Visualization
    with tab4:
        st.header("🎨 Multi-Paper Graph Visualization")
        
        # Show status and clear button
        col_status, col_clear = st.columns([3, 1])
        with col_status:
            if st.session_state.multi_graph_data:
                st.success(f"✅ Multi-paper analysis data loaded - Visualization ready! ({len(st.session_state.multi_papers)} papers)")
        with col_clear:
            if st.session_state.multi_graph_data:
                if st.button("🗑️ Clear Data", key="clear_multi_viz_data", help="Clear current multi-paper analysis data"):
                    st.session_state.multi_graph_data = None
                    st.session_state.multi_graph_html = None
                    st.session_state.multi_papers = []
                    st.session_state.multi_processing_complete = False
                    st.experimental_rerun()
        
        if not st.session_state.multi_graph_data:
            st.warning("⚠️ No multi-paper analysis data available")
            
            # Show helpful status
            if st.session_state.multi_papers:
                st.info(f"💡 {len(st.session_state.multi_papers)} paper(s) ready but not analyzed yet. Go to 'Analysis' tab and click 'Analyze All Papers'")
            else:
                st.info("💡 No data yet. Go to 'Load JSON' tab to upload a previous analysis, or 'Upload Papers' tab to start a new analysis")
        else:
            try:
                # Layout selection
                layout_option = st.radio(
                    "📐 Layout Style:",
                    ["Linear (Horizontal Lines)", "Circular (Concentric Circles)"],
                    horizontal=True,
                    help="Choose how nodes are arranged: Linear = horizontal lines by level, Circular = concentric circles"
                )
                layout = "circular" if layout_option == "Circular (Concentric Circles)" else "linear"
                
                st.markdown("---")
                
                # Paper Filter Toggles
                st.markdown("### 🔘 Paper Filters")
                st.caption("Toggle papers on/off to focus on specific papers or see the complete graph")
                
                active_papers = []
                
                for idx, paper in enumerate(st.session_state.multi_papers):
                    # Create a row with checkbox and colored block containing paper name
                    row_cols = st.columns([1, 11])
                    
                    with row_cols[0]:
                        # Use paper name as part of key to make it unique
                        is_active = st.checkbox(
                            "",
                            value=True,  # All papers active by default
                            key=f"filter_{paper['id']}",
                            help=f"Show/hide {paper['name']}"
                        )
                    
                    with row_cols[1]:
                        # Display paper name inside colored block
                        st.markdown(f"""
                        <div style="background-color: {paper['color']['hex']}; color: white; padding: 8px; border-radius: 5px; text-align: left;">
                        <strong>📄 {paper['name']}</strong>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    if is_active:
                        active_papers.append(paper['id'])
                
                st.markdown("---")
                
                # Validate at least one paper is active
                if not active_papers:
                    st.warning("⚠️ Please select at least one paper to visualize")
                else:
                    # Filter graph data based on active papers
                    filtered_graph_data = {
                        'papers': [p for p in st.session_state.multi_graph_data['papers'] if p['id'] in active_papers],
                        'cross_paper_relations': [
                            rel for rel in st.session_state.multi_graph_data.get('cross_paper_relations', [])
                            if rel.get('source_paper') in active_papers and rel.get('target_paper') in active_papers
                        ]
                    }
                    
                    # Build filtered multi-paper graph
                    builder = GraphBuilder(layout=layout)
                    G = builder.build_multi_paper_graph(filtered_graph_data)
                    
                    # Display statistics
                    stats = builder.get_statistics()
                    
                    col1, col2, col3, col4 = st.columns(4)
                    col1.metric("Total Nodes", stats['total_nodes'])
                    col2.metric("Total Edges", stats['total_edges'])
                    col3.metric("Active Papers", len(active_papers))
                    col4.metric("Cross-Paper Relations", len(filtered_graph_data.get('cross_paper_relations', [])))
                    
                    st.markdown("---")
                    
                    # Generate visualization with filtered data
                    with st.spinner("Generating interactive graph..."):
                        net = builder.to_pyvis(height="700px", width="100%")
                        
                        # Save to temporary file
                        with tempfile.NamedTemporaryFile(delete=False, suffix='.html', mode='w', encoding='utf-8') as f:
                            net.save_graph(f.name)
                            st.session_state.multi_graph_html = f.name
                            
                            # Read and display
                            with open(f.name, 'r', encoding='utf-8') as html_file:
                                html_content = html_file.read()
                                components.html(html_content, height=750, scrolling=True)
                    
                    # Dynamic tip based on number of active papers
                    if len(active_papers) == 1:
                        st.info("💡 **Tip**: Viewing single paper mode. Toggle other papers on to see cross-paper relations!")
                    else:
                        st.info("💡 **Tip**: Papers are color-coded! Cross-paper relations shown with thick magenta dashed lines. Toggle papers on/off to focus. You can drag nodes and zoom in/out!")
                
            except Exception as e:
                st.error(f"❌ Error creating visualization: {str(e)}")
                import traceback
                with st.expander("🐛 Error Details"):
                    st.code(traceback.format_exc())
    
    # Tab 5: Export
    with tab5:
        st.header("💾 Export Multi-Paper Results")
        
        # Show status at top of tab
        if st.session_state.multi_graph_data:
            st.success(f"✅ Multi-paper analysis data loaded - Export options ready! ({len(st.session_state.multi_papers)} papers)")
        
        if not st.session_state.multi_graph_data:
            st.warning("⚠️ No multi-paper analysis data available to export")
            
            # Show helpful status
            if st.session_state.multi_papers:
                st.info(f"💡 {len(st.session_state.multi_papers)} paper(s) ready but not analyzed yet. Go to 'Analysis' tab and click 'Analyze All Papers'")
            else:
                st.info("💡 No data yet. Go to 'Load JSON' tab to upload a previous analysis, or 'Upload Papers' tab to start a new analysis")
        else:
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("📄 Download JSON")
                json_str = json.dumps(st.session_state.multi_graph_data, indent=2, ensure_ascii=False)
                st.download_button(
                    label="⬇️ Download Multi-Paper Analysis JSON",
                    data=json_str,
                    file_name="multi_paper_analysis.json",
                    mime="application/json"
                )
                
                with st.expander("👁️ Preview JSON"):
                    st.json(st.session_state.multi_graph_data)
            
            with col2:
                st.subheader("🌐 Download Graph HTML")
                
                # Layout selection for HTML export
                export_layout_option = st.radio(
                    "📐 Layout for Export:",
                    ["Linear (Horizontal Lines)", "Circular (Concentric Circles)"],
                    horizontal=True,
                    help="Choose layout style for the exported HTML graph"
                )
                export_layout = "circular" if export_layout_option == "Circular (Concentric Circles)" else "linear"
                
                # Generate HTML with selected layout
                try:
                    # Filter graph data based on active papers (use all papers for export)
                    filtered_graph_data = {
                        'papers': st.session_state.multi_graph_data['papers'],
                        'cross_paper_relations': st.session_state.multi_graph_data.get('cross_paper_relations', [])
                    }
                    
                    builder = GraphBuilder(layout=export_layout)
                    builder.build_multi_paper_graph(filtered_graph_data)
                    
                    # Generate HTML
                    net = builder.to_pyvis(height="700px", width="100%")
                    
                    # Save to temporary file to get HTML content
                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.html', mode='w', encoding='utf-8')
                    temp_path = temp_file.name
                    temp_file.close()  # Close immediately after getting path
                    
                    net.save_graph(temp_path)
                    
                    # Read the HTML content
                    with open(temp_path, 'r', encoding='utf-8') as html_file:
                        html_content = html_file.read()
                    
                    # Clean up temp file (close file first, then delete)
                    try:
                        os.unlink(temp_path)
                    except:
                        pass  # Ignore errors if file is still locked
                    
                    layout_suffix = "circular" if export_layout == "circular" else "linear"
                    st.download_button(
                        label=f"⬇️ Download Interactive Graph ({export_layout_option})",
                        data=html_content,
                        file_name=f"multi_paper_graph_{layout_suffix}.html",
                        mime="text/html"
                    )
                except Exception as e:
                    st.error(f"❌ Error generating HTML: {str(e)}")
                    st.info("📊 Make sure analysis data is available")


if __name__ == "__main__":
    main()

