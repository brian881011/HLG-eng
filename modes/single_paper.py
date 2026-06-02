"""
Render Single Paper Mode
"""

import streamlit as st
import json
import tempfile
import os
import io
import streamlit.components.v1 as components
from docx import Document
from pdf_extractor import extract_text_from_pdf_bytes, get_pdf_metadata
from llm_parser import LLMParser
from graph_builder import GraphBuilder
from utils import render_confidence_badge, get_node_level_badge, render_prompt_customization_ui
from mongo_store import (
    mongodb_configured,
    save_single_paper_hlg,
    list_single_paper_summaries,
    load_single_paper_document,
    format_summary_label,
)

def render_single_paper_mode():
    """Render the single paper analysis mode."""
    def _extract_guideline_text(uploaded_guideline_file):
        """Extract plain text from uploaded guideline file."""
        if uploaded_guideline_file is None:
            return None

        file_name = uploaded_guideline_file.name or ""
        ext = file_name.lower().rsplit(".", 1)[-1] if "." in file_name else ""
        file_bytes = uploaded_guideline_file.read()

        if not file_bytes:
            raise ValueError("Uploaded guideline file is empty.")

        if ext in ["txt", "md"]:
            for encoding in ["utf-8", "utf-8-sig", "gb18030", "latin-1"]:
                try:
                    text = file_bytes.decode(encoding)
                    return text.strip()
                except UnicodeDecodeError:
                    continue
            raise ValueError("Could not decode text guideline file.")

        if ext == "pdf":
            text, _ = extract_text_from_pdf_bytes(
                file_bytes,
                section_aware=False,
                max_chars=50000
            )
            return (text or "").strip()

        if ext == "docx":
            doc = Document(io.BytesIO(file_bytes))
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
            return "\n".join(paragraphs).strip()

        raise ValueError("Unsupported guideline format.")

    # Initialize session state for hierarchy schema
    if 'hierarchy_schema' not in st.session_state:
        st.session_state.hierarchy_schema = None
    
    # Main content
    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(["📁 Load JSON", "📄 Upload PDF", "🔍 Analysis", "🎨 Visualization", "💾 Export", "📝 Proposal", "✏️ Customize Prompts"])
    
    # Tab 1: Load JSON
    with tab1:
        st.header("📁 Load Analysis from JSON")
        
        st.markdown("""
        **Quick Start: Upload Previously Exported Analysis or Hierarchy Schema**
        
        You can upload two types of JSON files:
        1. **HLG Analysis JSON**: Previously exported analysis results (instant visualization)
        2. **Hierarchy Schema JSON**: Schema from Hierarchy Discovery Mode (use for new analysis)
        
        **Benefits:**
        - ✅ Instant visualization without LLM API costs
        - 📊 Share analysis results with collaborators
        - 💾 Review past analyses offline
        - ⚡ No waiting for API calls
        - 🔍 Use custom hierarchy schemas for domain-specific analysis
        """)
        
        st.markdown("---")
        
        # Two file uploaders: one for HLG, one for hierarchy schema
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📊 Load HLG Analysis")
            uploaded_json = st.file_uploader(
                "Choose an HLG JSON file",
                type=['json'],
                key="json_upload_tab",
                help="Upload a hierarchical logic graph JSON file exported from a previous analysis"
            )
        
        with col2:
            st.subheader("🔍 Load Hierarchy Schema")
            uploaded_schema = st.file_uploader(
                "Choose a Hierarchy Schema JSON",
                type=['json'],
                key="schema_upload_tab",
                help="Upload a hierarchy schema JSON exported from Hierarchy Discovery Mode"
            )
        
        # Handle HLG JSON upload
        if uploaded_json is not None:
            try:
                json_content = json.loads(uploaded_json.read().decode('utf-8'))
                
                # Check if it's an HLG analysis (has Level keys) or hierarchy discovery export
                has_levels = any(key.startswith("Level") and key[5:].isdigit() for key in json_content.keys())
                has_schema = "hierarchy_schema" in json_content
                
                if has_levels:
                    # It's an HLG analysis JSON
                    st.session_state.hlg_data = json_content
                    st.session_state.processing_complete = True
                    
                    st.success(f"✅ Successfully loaded HLG analysis: {uploaded_json.name}")
                    
                    # Count nodes by level dynamically
                    level_counts = {}
                    for key in json_content.keys():
                        if key.startswith("Level") and key[5:].isdigit():
                            level_counts[key] = len(json_content.get(key, []))
                    
                    # Display metrics
                    cols = st.columns(min(len(level_counts), 4))
                    for idx, (level, count) in enumerate(sorted(level_counts.items(), reverse=True)):
                        if idx < len(cols):
                            with cols[idx]:
                                st.metric(f"{level} Nodes", count)
                    
                    st.info("💡 Go to the 'Visualization' tab to see the interactive graph!")
                    
                    # Show quick preview
                    with st.expander("👁️ Preview Loaded Data"):
                        st.json(json_content)
                elif has_schema:
                    # It's a hierarchy discovery export - extract just the schema
                    st.session_state.hierarchy_schema = json_content["hierarchy_schema"]
                    st.success(f"✅ Successfully loaded hierarchy schema from: {uploaded_json.name}")
                    
                    # Show schema info
                    levels = json_content["hierarchy_schema"].get("hierarchy_levels", [])
                    st.info(f"💡 Loaded schema with {len(levels)} levels. Go to 'Upload PDF' and 'Analysis' tabs to use it!")
                    
                    with st.expander("👁️ Preview Hierarchy Schema"):
                        st.json(json_content["hierarchy_schema"])
                else:
                    st.error("❌ Invalid JSON format. Expected HLG analysis or hierarchy schema.")
                    st.info("💡 Make sure you're uploading a file exported from this application.")
                    
            except json.JSONDecodeError as e:
                st.error(f"❌ Invalid JSON file: {str(e)}")
            except Exception as e:
                st.error(f"❌ Error loading JSON: {str(e)}")
        
        # Handle hierarchy schema upload (separate uploader)
        if uploaded_schema is not None:
            try:
                schema_content = json.loads(uploaded_schema.read().decode('utf-8'))
                
                # Check if it's a hierarchy discovery export or just schema
                if "hierarchy_schema" in schema_content:
                    st.session_state.hierarchy_schema = schema_content["hierarchy_schema"]
                    st.success(f"✅ Successfully loaded hierarchy schema: {uploaded_schema.name}")
                elif "hierarchy_levels" in schema_content:
                    # It's just the schema itself
                    st.session_state.hierarchy_schema = schema_content
                    st.success(f"✅ Successfully loaded hierarchy schema: {uploaded_schema.name}")
                else:
                    st.error("❌ Invalid hierarchy schema format. Missing 'hierarchy_schema' or 'hierarchy_levels' key.")
                    return
                
                # Show schema info
                levels = st.session_state.hierarchy_schema.get("hierarchy_levels", [])
                levels.sort(key=lambda x: x.get("level", 0))
                
                st.info(f"💡 Loaded schema with {len(levels)} levels. Go to 'Upload PDF' and 'Analysis' tabs to use it!")
                
                # Display level information
                st.markdown("### 📊 Schema Levels:")
                for level_info in levels:
                    level_num = level_info.get("level", 0)
                    level_name = level_info.get("name", f"Level {level_num}")
                    with st.expander(f"**Level {level_num}: {level_name}**"):
                        st.markdown(level_info.get("description", ""))
                
                with st.expander("👁️ Full Schema JSON"):
                    st.json(st.session_state.hierarchy_schema)
                    
            except json.JSONDecodeError as e:
                st.error(f"❌ Invalid JSON file: {str(e)}")
            except Exception as e:
                st.error(f"❌ Error loading schema: {str(e)}")
        
        # Show current status
        if not uploaded_json and not uploaded_schema:
            st.info("👆 Upload an HLG JSON file to visualize, or a hierarchy schema to use for new analysis")

        st.markdown("---")
        st.subheader("🍃 Load from MongoDB")
        if not mongodb_configured():
            st.caption(
                "Set `MONGODB_URI` (and optionally `MONGODB_DB`) in `.env` or Streamlit secrets to load saved HLGs."
            )
        else:
            try:
                summaries = list_single_paper_summaries(40)
            except Exception as e:
                st.error(f"Could not list MongoDB saves: {e}")
                summaries = []
            if not summaries:
                st.info("No single-paper HLG documents in the database yet. Save one from the Export tab.")
            else:
                labels = [format_summary_label(d) for d in summaries]
                selected_label = st.selectbox("Recent saves", labels, key="mongo_load_select_single")
                if st.button("📥 Load selected from MongoDB", key="mongo_load_btn_single"):
                    try:
                        idx = labels.index(selected_label)
                        doc_id = summaries[idx]["_id"]
                        full = load_single_paper_document(doc_id)
                        if full and full.get("hlg_data"):
                            st.session_state.hlg_data = full["hlg_data"]
                            st.session_state.processing_complete = True
                            if full.get("eval_result") is not None:
                                st.session_state.eval_result = full["eval_result"]
                            else:
                                st.session_state.eval_result = None
                            st.success("Loaded HLG from MongoDB. Open the Visualization tab to view the graph.")
                        else:
                            st.error("Could not load that document.")
                    except Exception as ex:
                        st.error(f"MongoDB error: {ex}")
        
        # Display current schema status
        if st.session_state.hierarchy_schema:
            st.markdown("---")
            st.success("✅ **Hierarchy Schema Loaded** - Will be used for next analysis")
            levels = st.session_state.hierarchy_schema.get("hierarchy_levels", [])
            st.caption(f"Schema has {len(levels)} levels. Upload a PDF and run analysis to use this schema.")
    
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
            # Show schema status if loaded
            schema_status = ""
            if st.session_state.hierarchy_schema:
                levels = st.session_state.hierarchy_schema.get("hierarchy_levels", [])
                levels.sort(key=lambda x: x.get("level", 0))
                level_names = [f"Level {l.get('level')} ({l.get('name')})" for l in levels]
                schema_status = f"<br>🔍 Using Custom Schema: {', '.join(level_names)}"
            else:
                schema_status = "<br>📋 Using Default Schema: Level 3 (Problems) → Level 2 (Frameworks) → Level 1 (Solutions)"
            
            st.markdown(f"""
            <div class="info-box">
            <strong>Ready for Analysis</strong><br>
            Text length: {len(st.session_state.extracted_text)} characters<br>
            Model: {st.session_state.model}<br>
            Pass 3 (Inference): {"✅ Enabled" if st.session_state.get('enable_inference', False) else "❌ Disabled"}
            {schema_status}
            </div>
            """, unsafe_allow_html=True)
            
            if st.button("🚀 Analyze Paper with LLM"):
                with st.spinner("🧠 Analyzing paper structure with LLM... This may take a minute..."):
                    try:
                        # Initialize parser
                        parser = LLMParser(model=st.session_state.model)
                        
                        # Use schema-based parsing if schema is loaded, otherwise use default
                        if st.session_state.hierarchy_schema:
                            hlg_data = parser.parse_document_with_schema(
                                st.session_state.extracted_text,
                                st.session_state.hierarchy_schema,
                                max_chars=st.session_state.max_chars,
                                enable_inference=st.session_state.get('enable_inference', False)
                            )
                        else:
                            # Parse the paper with default 3-level hierarchy (with optional Pass 3)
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
                        
                        # Display results - handle dynamic levels
                        st.subheader("📊 Extracted Logic Graph")
                        
                        # Get all level keys dynamically
                        level_keys = [key for key in hlg_data.keys() if key.startswith("Level") and key[5:].isdigit()]
                        level_keys.sort(key=lambda x: int(x[5:]), reverse=True)  # Sort by level number, highest first
                        
                        # Get level names from schema if available
                        level_names = {}
                        if st.session_state.hierarchy_schema:
                            for level_info in st.session_state.hierarchy_schema.get("hierarchy_levels", []):
                                level_num = level_info.get("level", 0)
                                level_key = f"Level{level_num}"
                                level_names[level_key] = {
                                    "name": level_info.get("name", f"Level {level_num}"),
                                    "description": level_info.get("description", "")
                                }
                        
                        # Default level names if no schema
                        default_names = {
                            "Level3": {"name": "Problems", "description": "Research field problems & challenges"},
                            "Level2": {"name": "Frameworks", "description": "Mathematical/conceptual frameworks"},
                            "Level1": {"name": "Solutions", "description": "Technical implementations & algorithms"}
                        }
                        
                        # Display levels in columns (up to 3 columns)
                        num_levels = len(level_keys)
                        if num_levels > 0:
                            cols = st.columns(min(num_levels, 3))
                            
                            for idx, level_key in enumerate(level_keys):
                                col_idx = idx % 3
                                with cols[col_idx]:
                                    # Get level info
                                    if level_key in level_names:
                                        level_info = level_names[level_key]
                                        level_title = f"Level {level_key[5:]}: {level_info['name']}"
                                        level_desc = level_info['description']
                                    else:
                                        level_info = default_names.get(level_key, {"name": level_key, "description": ""})
                                        level_title = f"{level_key}: {level_info['name']}"
                                        level_desc = level_info['description']
                                    
                                    st.markdown(f"### {level_title}")
                                    if level_desc:
                                        st.caption(level_desc)
                                    
                                    items = hlg_data.get(level_key, [])
                                    if items:
                                        for item in items:
                                            st.markdown(f"- {item}")
                                    else:
                                        st.caption("(No nodes extracted)")
                                    
                                    # If we have more than 3 levels, continue in new rows
                                    if idx > 0 and (idx + 1) % 3 == 0 and idx + 1 < num_levels:
                                        cols = st.columns(min(num_levels - idx - 1, 3))
                        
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
                
                # Get level counts dynamically
                level_counts = {}
                for key in st.session_state.hlg_data.keys():
                    if key.startswith("Level") and key[5:].isdigit():
                        level_counts[key] = len(st.session_state.hlg_data.get(key, []))
                
                # Display metrics
                num_cols = min(len(level_counts) + 2, 6)  # Total nodes, edges, and level counts
                cols = st.columns(num_cols)
                
                with cols[0]:
                    st.metric("Total Nodes", stats['total_nodes'])
                with cols[1]:
                    st.metric("Total Edges", stats['total_edges'])
                
                # Display level counts
                for idx, (level_key, count) in enumerate(sorted(level_counts.items(), key=lambda x: int(x[0][5:]), reverse=True)):
                    if idx + 2 < num_cols:
                        with cols[idx + 2]:
                            st.metric(level_key, count)
                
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
                
                # Get level info for tip message
                level_keys = [key for key in st.session_state.hlg_data.keys() if key.startswith("Level") and key[5:].isdigit()]
                level_keys.sort(key=lambda x: int(x[5:]), reverse=True)
                
                if st.session_state.hierarchy_schema:
                    levels_info = []
                    for level_key in level_keys:
                        level_num = int(level_key[5:])
                        for level_info in st.session_state.hierarchy_schema.get("hierarchy_levels", []):
                            if level_info.get("level") == level_num:
                                levels_info.append(f"{level_key} ({level_info.get('name')})")
                                break
                        else:
                            levels_info.append(level_key)
                    levels_text = " → ".join(levels_info) if levels_info else " → ".join(level_keys)
                else:
                    levels_text = " → ".join(level_keys) if level_keys else "Level 3 → Level 2 → Level 1"
                
                st.info(f"💡 **Tip**: Clear hierarchical layout! {levels_text}. Inferred nodes have dashed borders, inferred relations have dashed lines. You can drag nodes and zoom in/out!")
                
            except Exception as e:
                st.error(f"❌ Error creating visualization: {str(e)}")
                import traceback
                with st.expander("🐛 Error Details"):
                    st.code(traceback.format_exc())
    
    # Tab 5: Export
    with tab5:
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

            st.markdown("---")
            st.subheader("🍃 Save to MongoDB")
            if not mongodb_configured():
                st.caption(
                    "Set `MONGODB_URI` and optionally `MONGODB_DB` in `.env` or Streamlit secrets to enable saving."
                )
            else:
                mongo_title = st.text_input(
                    "Label (optional)",
                    placeholder="e.g. paper title or note",
                    key="mongo_save_title_single",
                )
                if st.button("💾 Save HLG to MongoDB", key="mongo_save_btn_single"):
                    try:
                        doc_id = save_single_paper_hlg(
                            st.session_state.hlg_data,
                            title=mongo_title or None,
                            model=st.session_state.get("model"),
                            eval_result=st.session_state.get("eval_result"),
                        )
                        st.success(f"Saved to MongoDB. Document id: `{doc_id}`")
                    except Exception as e:
                        st.error(f"❌ MongoDB error: {e}")
    
    # Tab 6: Proposal
    with tab6:
        st.header("📝 Research Proposal Generation")
        st.markdown("""
        Generate a research proposal based on your HLG analysis.
        
        **How it works:**
        1. The system uses your extracted HLG (hierarchical logic graph) to generate a comprehensive research proposal
        2. The proposal follows a typical research proposal structure (Introduction & Problem Statement, Research Objectives, Significance, Methodology, Expected Outcomes, etc.)
        3. All research ideas from the HLG are incorporated into the proposal
        4. You can choose the output language (English or Mandarin)
        
        **Note:** The proposal will be written at a high level, using future-oriented language to describe proposed concepts and approaches without detailed mathematical equations or specific numerical data.
        """)
        
        # Initialize session state
        if 'generated_summary' not in st.session_state:
            st.session_state.generated_summary = None
        if 'summary_language' not in st.session_state:
            st.session_state.summary_language = "English"
        
        # Check if HLG data is available
        if not st.session_state.hlg_data:
            st.warning("⚠️ No HLG analysis data available. Please complete analysis first (Tab: Analysis)")
            st.info("💡 Go to 'Analysis' tab to analyze a paper and extract its hierarchical logic graph")
        else:
            st.success("✅ HLG data available - Ready to generate proposal")
            
            st.markdown("---")
            st.subheader("⚙️ Proposal Settings")
            
            # Language selection
            summary_language = st.selectbox(
                "Output Language:",
                ["English", "Mandarin"],
                index=0 if st.session_state.summary_language == "English" else 1,
                key="summary_lang_select",
                help="Choose the language for the generated proposal"
            )
            st.session_state.summary_language = summary_language

            st.markdown("### 📎 Optional Writing Guideline")
            guideline_file = st.file_uploader(
                "Upload writing guideline (optional)",
                type=["md", "txt", "pdf", "docx"],
                key="proposal_guideline_upload",
                help="Accepted formats: .md, .txt, .pdf, .docx"
            )

            guideline_text = None
            if guideline_file is not None:
                try:
                    guideline_text = _extract_guideline_text(guideline_file)
                    if guideline_text:
                        st.success(f"✅ Guideline loaded: {guideline_file.name}")
                        st.caption(f"Guideline length: {len(guideline_text):,} characters")
                        with st.expander("👁️ Preview Guideline (first 1500 chars)"):
                            st.text(guideline_text[:1500] + ("..." if len(guideline_text) > 1500 else ""))
                    else:
                        st.warning("⚠️ Guideline file loaded, but no readable text was found. It will be ignored.")
                except Exception as e:
                    st.error(f"❌ Failed to read guideline file: {str(e)}")
                    guideline_text = None
            
            # Generate proposal section
            st.markdown("---")
            st.subheader("🚀 Generate Research Proposal")
            
            # Count nodes
            node_count = sum(len(st.session_state.hlg_data.get(key, [])) for key in st.session_state.hlg_data.keys() if key.startswith('Level'))
            
            # Default model for proposal generation (Gemini)
            proposal_model = "google/gemini-2.5-pro"
            
            st.markdown(f"""
            <div class="info-box">
            <strong>Ready to Generate Proposal</strong><br>
            HLG Nodes: {node_count}<br>
            Output Language: {summary_language}<br>
            Model: {proposal_model} (Gemini - optimized for proposal generation)
            </div>
            """, unsafe_allow_html=True)
            
            if st.button("🚀 Generate Research Proposal"):
                with st.spinner("🧠 Generating research proposal... This may take 2-3 minutes..."):
                    try:
                        parser = LLMParser(model=proposal_model)
                        
                        # Generate proposal
                        summary = parser.generate_research_proposal_from_hlg(
                            st.session_state.hlg_data,
                            output_language=summary_language,
                            max_chars=st.session_state.max_chars,
                            writing_guideline=guideline_text
                        )
                        
                        st.session_state.generated_summary = summary
                        st.success("✅ Research proposal generated successfully!")
                        
                    except Exception as e:
                        st.error(f"❌ Error generating proposal: {str(e)}")
                        import traceback
                        with st.expander("🐛 Error Details"):
                            st.code(traceback.format_exc())
            
            # Display generated proposal
            if st.session_state.generated_summary:
                st.markdown("---")
                st.subheader("📝 Generated Research Proposal")
                
                summary_text = st.session_state.generated_summary.get("summary_text", "")
                token_usage = st.session_state.generated_summary.get("_token_usage", {})
                
                # Display proposal
                st.markdown("### Proposal Content:")
                st.markdown(summary_text)
                
                # Token usage
                if token_usage:
                    with st.expander("🔢 Token Usage"):
                        st.write(f"**Prompt tokens:** {token_usage.get('prompt_tokens', 0):,}")
                        st.write(f"**Completion tokens:** {token_usage.get('completion_tokens', 0):,}")
                        st.write(f"**Total tokens:** {token_usage.get('total_tokens', 0):,}")
                
                # Download options
                st.markdown("---")
                st.subheader("💾 Download Proposal")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # Download as Markdown
                    st.download_button(
                        label="📥 Download as Markdown",
                        data=summary_text,
                        file_name="research_proposal.md",
                        mime="text/markdown"
                    )
                
                with col2:
                    # Download as Text
                    st.download_button(
                        label="📥 Download as Text",
                        data=summary_text,
                        file_name="research_proposal.txt",
                        mime="text/plain"
                    )
    
    # Tab 7: Customize Prompts
    with tab7:
        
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



