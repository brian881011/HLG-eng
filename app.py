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
        This tool uses LLMs to extract and visualize the logical structure of research papers.
        
        **Smart Extraction:**
        - 🎯 Prioritizes key sections (Abstract, Methods, Conclusions)
        - 🚫 Skips low-value content (References, Acknowledgments)
        - ⚡ Optimizes content for LLM analysis
        
        **Three Levels:**
        - 🔵 **Level 3**: Abstract theoretical concepts
        - 🔴 **Level 2**: Problems (pink) & Methods (green)
        - ⚫ **Level 1**: Concrete techniques
        
        **Enhanced Relations (12 types):**
        
        *Problem Flow:* causes, motivates
        
        *Solution:* mitigates, improves, extends, conflicts
        
        *Structure:* is-part-of, implements
        
        *Dependencies:* requires, enables
        
        *Validation:* validates, supports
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
        
        st.session_state.model = model
        st.session_state.max_chars = max_chars
    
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
            Model: {st.session_state.model}
            </div>
            """, unsafe_allow_html=True)
            
            if st.button("🚀 Analyze Paper with LLM"):
                with st.spinner("🧠 Analyzing paper structure with LLM... This may take a minute..."):
                    try:
                        # Initialize parser
                        parser = LLMParser(model=st.session_state.model)
                        
                        # Parse the paper
                        hlg_data = parser.parse_paper(
                            st.session_state.extracted_text,
                            max_chars=st.session_state.max_chars
                        )
                        
                        st.session_state.hlg_data = hlg_data
                        st.session_state.processing_complete = True
                        
                        st.success("✅ Analysis complete!")
                        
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
                        
                        # Relations
                        st.subheader("🔗 Relations")
                        relations = hlg_data.get("Level2", {}).get("Relations", [])
                        if relations:
                            for rel in relations:
                                st.markdown(f"**{rel.get('source')}** *{rel.get('relation')}* **{rel.get('target')}**")
                        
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
                
                st.info("💡 **Tip**: You can drag nodes, zoom in/out, and click on nodes to see details!")
                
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

