"""
Render Single Paper Mode
"""

import streamlit as st
import json
import tempfile
import streamlit.components.v1 as components
from pdf_extractor import extract_text_from_pdf_bytes, get_pdf_metadata
from llm_parser import LLMParser
from graph_builder import GraphBuilder
from utils import render_confidence_badge, get_node_level_badge, render_prompt_customization_ui

def render_single_paper_mode():
    """Render the single paper analysis mode."""
    # Main content
    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(["📁 Load JSON", "📄 Upload PDF", "🔍 Analysis", "🎨 Visualization", "🔍 Self-Evaluation", "💾 Export", "✏️ Customize Prompts"])
    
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
    
    # Tab 7: Customize Prompts
    with tab7:
        st.header("✏️ Customize Prompts")
        
        prompts_config = [
            {
                'name': 'Pass 1: Node Extraction',
                'key': 'custom_prompt_paper_to_logicgraph',
                'file_path': 'prompts/paper_to_logicgraph.txt',
                'description': 'Controls how the LLM extracts nodes (Level 3, Level 2, Level 1) from the paper. Use {paper_text} as placeholder.'
            },
            {
                'name': 'Pass 2: Relation Finding',
                'key': 'custom_prompt_find_relations',
                'file_path': 'prompts/find_relations.txt',
                'description': 'Controls how the LLM finds relations between nodes. Use {nodes} and {paper_text} as placeholders.'
            },
            {
                'name': 'Pass 3: Contextual Inference',
                'key': 'custom_prompt_infer_context',
                'file_path': 'prompts/infer_context.txt',
                'description': 'Controls how the LLM infers additional contextual nodes and relations. Use {graph_summary} as placeholder. Only used when Pass 3 is enabled.'
            },
            {
                'name': 'HLG Evaluation',
                'key': 'custom_prompt_evaluate_hlg',
                'file_path': 'prompts/evaluate_hlg.txt',
                'description': 'Controls how the LLM evaluates the quality of the extracted HLG. Use {hlg_summary} and {paper_text} as placeholders.'
            }
        ]
        
        render_prompt_customization_ui(prompts_config)



