"""
Research Logic Graph Extractor - Streamlit Application
Main application for extracting and visualizing hierarchical logic graphs from research papers
"""

import streamlit as st
import os
import json
import tempfile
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
    if 'extracted_text' not in st.session_state:
        st.session_state.extracted_text = None
    if 'hlg_data' not in st.session_state:
        st.session_state.hlg_data = None
    if 'graph_html' not in st.session_state:
        st.session_state.graph_html = None
    if 'processing_complete' not in st.session_state:
        st.session_state.processing_complete = False


def main():
    """Main application function."""
    load_custom_css()
    initialize_session_state()
    
    # Header
    st.markdown('<div class="main-header">🧠 Research Logic Graph Extractor</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">建立論文的三層分層邏輯圖 (Hierarchical Logic Graph)</div>', unsafe_allow_html=True)
    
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
        
        **Three Levels:**
        - 🔵 **Level 3**: Abstract theoretical concepts
        - 🔴 **Level 2**: Problems (pink) & Methods (green)
        - ⚫ **Level 1**: Concrete techniques
        
        **Relation Types:**
        
        *Problem Flow:* causes, motivates
        
        *Solution:* mitigates, improves, extends, conflicts
        
        *Structure:* is-part-of, implements
        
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
    
    # Main content
    tab1, tab2, tab3, tab4 = st.tabs(["📄 Upload", "🔍 Analysis", "🎨 Visualization", "💾 Export"])
    
    # Tab 1: Upload
    with tab1:
        st.header("📄 Upload Research Paper")
        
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
                            text = extract_text_from_pdf_bytes(
                                pdf_bytes,
                                section_aware=True,
                                max_chars=st.session_state.max_chars
                            )
                            st.session_state.extracted_text = text
                            
                            # Reset to beginning for metadata extraction
                            uploaded_file.seek(0)
                            
                            st.success(f"✅ Extracted {len(text)} characters (priority sections)")
                            
                            # Show preview
                            with st.expander("📖 Text Preview (first 1000 characters)"):
                                st.text(text[:1000] + "..." if len(text) > 1000 else text)
                        
                        except Exception as e:
                            st.error(f"❌ Error extracting text: {str(e)}")
            
            with col2:
                if st.session_state.extracted_text:
                    st.info(f"📊 Text Length: {len(st.session_state.extracted_text)} characters")
        
        else:
            st.info("👆 Please upload a PDF file to begin")
    
    # Tab 2: Analysis
    with tab2:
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
                            st.markdown("### 🔵 Level 3: Theory")
                            for item in hlg_data.get("Level3", []):
                                st.markdown(f"- {item}")
                        
                        with col2:
                            st.markdown("### 🔴 Level 2: Problems")
                            for item in hlg_data.get("Level2", {}).get("Problem", []):
                                st.markdown(f"- {item}")
                            
                            st.markdown("### 🟢 Level 2: Methods")
                            for item in hlg_data.get("Level2", {}).get("Method", []):
                                st.markdown(f"- {item}")
                        
                        with col3:
                            st.markdown("### ⚫ Level 1: Techniques")
                            for item in hlg_data.get("Level1", []):
                                st.markdown(f"- {item}")
                        
                        # Relations with confidence scores (PAPER-BASED)
                        st.subheader("🔗 Relations from Paper")
                        relations = hlg_data.get("Level2", {}).get("Relations", [])
                        if relations:
                            for i, rel in enumerate(relations, 1):
                                confidence = rel.get('confidence', 'N/A')
                                explanation = rel.get('explanation', '')
                                
                                # Color code confidence
                                if isinstance(confidence, (int, float)):
                                    if confidence >= 8:
                                        confidence_color = "#50C878"  # Green
                                    elif confidence >= 6:
                                        confidence_color = "#FFD700"  # Yellow
                                    elif confidence >= 4:
                                        confidence_color = "#FFA500"  # Orange
                                    else:
                                        confidence_color = "#E85D75"  # Red
                                    confidence_badge = f'<span style="background-color: {confidence_color}; color: white; padding: 2px 8px; border-radius: 4px; font-weight: bold;">{confidence}/10</span>'
                                else:
                                    confidence_badge = f'<span style="background-color: #999; color: white; padding: 2px 8px; border-radius: 4px;">N/A</span>'
                                
                                st.markdown(f"""
                                **[{i}]** **{rel.get('source')}** → *{rel.get('relation')}* → **{rel.get('target')}** {confidence_badge}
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
                                    **[{i}]** **{rel.get('source')}** → *{rel.get('relation')}* → **{rel.get('target')}** {confidence_badge}
                                    """, unsafe_allow_html=True)
                                    
                                    if explanation:
                                        st.caption(f"💡 {explanation}")
                                    
                                    st.markdown("")
                        
                    except Exception as e:
                        st.error(f"❌ Error during analysis: {str(e)}")
                        import traceback
                        with st.expander("🐛 Error Details"):
                            st.code(traceback.format_exc())
    
    # Tab 3: Visualization
    with tab3:
        st.header("🎨 Interactive Graph Visualization")
        
        if not st.session_state.hlg_data:
            st.warning("⚠️ Please complete the analysis first (Tab: Analysis)")
        else:
            try:
                # Build graph
                builder = GraphBuilder()
                G = builder.build_graph(st.session_state.hlg_data)
                
                # Display statistics
                stats = builder.get_statistics()
                
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Total Nodes", stats['total_nodes'])
                col2.metric("Total Edges", stats['total_edges'])
                col3.metric("Level 3", stats['level3_nodes'])
                col4.metric("Level 2", stats['level2_problem_nodes'] + stats['level2_method_nodes'])
                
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
    
    # Tab 4: Export
    with tab4:
        st.header("💾 Export Results")
        
        if not st.session_state.hlg_data:
            st.warning("⚠️ Please complete the analysis first (Tab: Analysis)")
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
                if st.session_state.graph_html and os.path.exists(st.session_state.graph_html):
                    with open(st.session_state.graph_html, 'r', encoding='utf-8') as f:
                        html_content = f.read()
                    
                    st.download_button(
                        label="⬇️ Download Interactive Graph",
                        data=html_content,
                        file_name="logic_graph.html",
                        mime="text/html"
                    )
                else:
                    st.info("📊 Generate visualization first (Tab: Visualization)")
            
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


if __name__ == "__main__":
    main()

