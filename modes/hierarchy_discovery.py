"""
Render Hierarchy Discovery Mode
Discovers hierarchical structure from multiple documents and extracts graphs
"""

import streamlit as st
import json
import tempfile
import streamlit.components.v1 as components
from pdf_extractor import extract_text_from_pdf_bytes, get_pdf_metadata
from llm_parser import LLMParser
from graph_builder import GraphBuilder
from utils import render_confidence_badge, get_node_level_badge, render_prompt_customization_ui

def render_hierarchy_discovery_mode():
    """Render the hierarchy discovery mode."""
    st.header("🔍 Hierarchy Discovery Mode")
    st.markdown("""
    Upload multiple documents of similar type to discover their shared hierarchical structure 
    and extract knowledge graphs using the discovered schema.
    
    **How it works:**
    1. Upload 3-10 documents (PDFs or text files)
    2. Discover the shared hierarchical structure
    3. Extract graphs for each document using the discovered schema
    4. Visualize and compare the results
    """)
    
    # Initialize session state for this mode
    if 'hierarchy_schema' not in st.session_state:
        st.session_state.hierarchy_schema = None
    if 'discovered_documents' not in st.session_state:
        st.session_state.discovered_documents = []  # List of {name, text, hlg_data, color}
    if 'discovery_complete' not in st.session_state:
        st.session_state.discovery_complete = False
    if 'discovery_graph_html' not in st.session_state:
        st.session_state.discovery_graph_html = None
    
    # Document colors for visualization
    DOC_COLORS = [
        {"name": "Blue", "hex": "#4A90E2"},
        {"name": "Red", "hex": "#E74C3C"},
        {"name": "Green", "hex": "#27AE60"},
        {"name": "Purple", "hex": "#8E44AD"},
        {"name": "Orange", "hex": "#D35400"},
        {"name": "Teal", "hex": "#1ABC9C"},
        {"name": "Pink", "hex": "#E91E63"},
        {"name": "Brown", "hex": "#795548"},
        {"name": "Indigo", "hex": "#3F51B5"},
        {"name": "Cyan", "hex": "#00BCD4"}
    ]
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📄 Upload Documents", "🔍 Discover Hierarchy", 
        "📊 Extract Graphs", "🎨 Visualization", "💾 Export"
    ])
    
    # Tab 1: Upload Documents
    with tab1:
        st.header("📄 Upload Documents")
        st.markdown("Upload 3-10 documents (PDFs or text files) for hierarchy discovery")
        
        # File uploader
        uploaded_files = st.file_uploader(
            "Choose files",
            type=['pdf', 'txt'],
            accept_multiple_files=True,
            help="Upload 3-10 documents in PDF or text format"
        )
        
        if uploaded_files:
            if len(uploaded_files) < 3:
                st.warning("⚠️ Please upload at least 3 documents for reliable hierarchy discovery")
            elif len(uploaded_files) > 10:
                st.warning("⚠️ Too many documents. Using first 10 for analysis.")
                uploaded_files = uploaded_files[:10]
            
            st.success(f"✅ {len(uploaded_files)} file(s) uploaded")
            
            # Display uploaded files
            st.subheader("📋 Uploaded Documents")
            
            for idx, uploaded_file in enumerate(uploaded_files):
                color = DOC_COLORS[idx % len(DOC_COLORS)]
                
                col1, col2, col3 = st.columns([3, 2, 1])
                
                with col1:
                    st.markdown(f"**Document {idx+1}:** {uploaded_file.name}")
                    st.markdown(f"<span style='background-color: {color['hex']}; color: white; padding: 2px 8px; border-radius: 4px;'>{color['name']}</span>", unsafe_allow_html=True)
                
                with col2:
                    existing_doc = next((d for d in st.session_state.discovered_documents if d['name'] == uploaded_file.name), None)
                    if existing_doc and existing_doc.get('text'):
                        st.success(f"✓ Extracted ({len(existing_doc['text'])} chars)")
                    else:
                        st.info("⏳ Not extracted")
                
                with col3:
                    if st.button(f"🗑️", key=f"remove_doc_{idx}"):
                        st.session_state.discovered_documents = [d for d in st.session_state.discovered_documents if d['name'] != uploaded_file.name]
                        st.experimental_rerun()
            
            st.markdown("---")
            
            # Extract all documents button
            if st.button("🔍 Extract Text from All Documents"):
                with st.spinner("Extracting text from all documents..."):
                    try:
                        st.session_state.discovered_documents = []
                        
                        for idx, uploaded_file in enumerate(uploaded_files):
                            color = DOC_COLORS[idx % len(DOC_COLORS)]
                            
                            # Extract text based on file type
                            if uploaded_file.name.endswith('.pdf'):
                                pdf_bytes = uploaded_file.read()
                                text, full_length = extract_text_from_pdf_bytes(
                                    pdf_bytes,
                                    section_aware=True,
                                    max_chars=st.session_state.max_chars
                                )
                                uploaded_file.seek(0)
                            else:  # Text file
                                text = uploaded_file.read().decode('utf-8')
                                full_length = len(text)
                                uploaded_file.seek(0)
                            
                            # Store document data
                            doc_data = {
                                'id': f"doc_{idx+1}",
                                'name': uploaded_file.name,
                                'text': text,
                                'full_text_length': full_length,
                                'color': color,
                                'hlg_data': None
                            }
                            st.session_state.discovered_documents.append(doc_data)
                        
                        st.success(f"✅ Extracted text from {len(st.session_state.discovered_documents)} documents!")
                        
                        # Show preview
                        with st.expander("📖 Preview Extracted Texts"):
                            for doc in st.session_state.discovered_documents:
                                extracted_len = len(doc['text'])
                                full_len = doc.get('full_text_length', extracted_len)
                                if full_len > extracted_len:
                                    st.markdown(f"**{doc['name']}** - Extracted: {extracted_len:,} chars (from {full_len:,} total)")
                                else:
                                    st.markdown(f"**{doc['name']}** - {extracted_len:,} chars")
                                st.text(doc['text'][:500] + "..." if len(doc['text']) > 500 else doc['text'])
                                st.markdown("---")
                    
                    except Exception as e:
                        st.error(f"❌ Error extracting text: {str(e)}")
        
        else:
            st.info("👆 Please upload 3 or more documents to begin")
        
        # Display current documents in session
        if st.session_state.discovered_documents:
            st.markdown("---")
            st.subheader("✅ Documents Ready for Discovery")
            for doc in st.session_state.discovered_documents:
                st.markdown(f"- **{doc['name']}** ({len(doc['text'])} chars) - {doc['color']['name']}")
    
    # Tab 2: Discover Hierarchy
    with tab2:
        st.header("🔍 Discover Hierarchical Structure")
        
        if not st.session_state.discovered_documents or len(st.session_state.discovered_documents) < 3:
            st.warning("⚠️ Please upload and extract text from at least 3 documents first")
        else:
            st.markdown(f"""
            <div class="info-box">
            <strong>Ready for Hierarchy Discovery</strong><br>
            Documents: {len(st.session_state.discovered_documents)}<br>
            Model: {st.session_state.model}<br>
            </div>
            """, unsafe_allow_html=True)
            
            if st.button("🚀 Discover Hierarchy"):
                with st.spinner("🧠 Analyzing documents to discover shared hierarchy... This may take a minute..."):
                    try:
                        parser = LLMParser(model=st.session_state.model)
                        
                        # Prepare documents for discovery
                        doc_texts = [doc['text'] for doc in st.session_state.discovered_documents]
                        doc_names = [doc['name'] for doc in st.session_state.discovered_documents]
                        
                        # Discover hierarchy
                        schema = parser.discover_hierarchy(doc_texts, doc_names)
                        st.session_state.hierarchy_schema = schema
                        st.session_state.discovery_complete = True
                        
                        st.success("✅ Hierarchy discovery complete!")
                        
                        # Display discovered schema
                        st.subheader("📊 Discovered Hierarchical Structure")
                        
                        levels = schema.get("hierarchy_levels", [])
                        levels.sort(key=lambda x: x.get("level", 0))
                        
                        for level_info in levels:
                            level_num = level_info.get("level", 0)
                            level_name = level_info.get("name", f"Level {level_num}")
                            level_desc = level_info.get("description", "")
                            
                            with st.expander(f"**Level {level_num}: {level_name}**"):
                                st.markdown(level_desc)
                        
                        # Display relation types
                        st.subheader("🔗 Discovered Relation Types")
                        relation_types = schema.get("relation_types", [])
                        for rt in relation_types:
                            st.markdown(f"- {rt}")
                        
                        # Display confidence
                        confidence = schema.get("confidence", 0)
                        explanation = schema.get("explanation", "")
                        
                        st.markdown("---")
                        col1, col2 = st.columns([1, 3])
                        with col1:
                            st.markdown("**Discovery Confidence:**")
                            confidence_badge = render_confidence_badge(confidence)
                            st.markdown(confidence_badge, unsafe_allow_html=True)
                        with col2:
                            st.markdown(f"**Explanation:** {explanation}")
                        
                        # Token usage
                        token_usage = schema.get("_token_usage", {})
                        if token_usage:
                            with st.expander("📊 Token Usage"):
                                st.json(token_usage)
                    
                    except Exception as e:
                        st.error(f"❌ Error discovering hierarchy: {str(e)}")
                        import traceback
                        st.code(traceback.format_exc())
            
            # Show current schema if available
            if st.session_state.hierarchy_schema:
                st.markdown("---")
                st.subheader("📋 Current Schema")
                with st.expander("View Schema Details"):
                    st.json(st.session_state.hierarchy_schema)
                
                # Export button for schema
                st.markdown("---")
                st.subheader("💾 Export Hierarchy Schema")
                schema_json = json.dumps(st.session_state.hierarchy_schema, indent=2, ensure_ascii=False)
                st.download_button(
                    label="📥 Download Hierarchy Schema JSON",
                    data=schema_json,
                    file_name="hierarchy_schema.json",
                    mime="application/json",
                    help="Download the discovered hierarchical structure schema",
                    key="download_schema"
                )
    
    # Tab 3: Extract Graphs
    with tab3:
        st.header("📊 Extract Graphs Using Discovered Schema")
        
        if not st.session_state.hierarchy_schema:
            st.warning("⚠️ Please discover hierarchy first")
        elif not st.session_state.discovered_documents:
            st.warning("⚠️ Please upload documents first")
        else:
            st.markdown(f"""
            <div class="info-box">
            <strong>Ready for Graph Extraction</strong><br>
            Documents: {len(st.session_state.discovered_documents)}<br>
            Schema Levels: {len(st.session_state.hierarchy_schema.get('hierarchy_levels', []))}<br>
            Model: {st.session_state.model}<br>
            Pass 3 (Inference): {"✅ Enabled" if st.session_state.get('enable_inference', False) else "❌ Disabled"}
            </div>
            """, unsafe_allow_html=True)
            
            if st.button("🚀 Extract Graphs for All Documents"):
                with st.spinner("🧠 Extracting graphs from all documents... This may take several minutes..."):
                    try:
                        parser = LLMParser(model=st.session_state.model)
                        
                        progress_bar = st.progress(0)
                        total_docs = len(st.session_state.discovered_documents)
                        
                        for idx, doc in enumerate(st.session_state.discovered_documents):
                            st.write(f"📄 Extracting graph from {doc['name']}...")
                            
                            # Extract graph using discovered schema
                            hlg_data = parser.parse_document_with_schema(
                                doc['text'],
                                st.session_state.hierarchy_schema,
                                max_chars=st.session_state.max_chars,
                                enable_inference=st.session_state.get('enable_inference', False)
                            )
                            
                            doc['hlg_data'] = hlg_data
                            
                            progress_bar.progress((idx + 1) / total_docs)
                        
                        st.success(f"✅ Extracted graphs from {total_docs} documents!")
                        
                        # Show summary
                        st.subheader("📊 Extraction Summary")
                        for doc in st.session_state.discovered_documents:
                            hlg = doc.get('hlg_data', {})
                            if hlg:
                                # Count nodes by level
                                level_counts = {}
                                for key in hlg.keys():
                                    if key.startswith('Level') and isinstance(hlg[key], list):
                                        level_counts[key] = len(hlg[key])
                                
                                relations_count = len(hlg.get('Relations', []))
                                
                                with st.expander(f"**{doc['name']}**"):
                                    col1, col2 = st.columns(2)
                                    with col1:
                                        st.markdown("**Nodes by Level:**")
                                        for level, count in sorted(level_counts.items()):
                                            st.markdown(f"- {level}: {count}")
                                    with col2:
                                        st.metric("Relations", relations_count)
                                        if hlg.get('overall_confidence'):
                                            st.markdown("**Overall Confidence:**")
                                            confidence_badge = render_confidence_badge(hlg.get('overall_confidence'))
                                            st.markdown(confidence_badge, unsafe_allow_html=True)
                    
                    except Exception as e:
                        st.error(f"❌ Error extracting graphs: {str(e)}")
                        import traceback
                        st.code(traceback.format_exc())
            
            # Show extraction status
            if st.session_state.discovered_documents:
                st.markdown("---")
                st.subheader("📋 Extraction Status")
                for doc in st.session_state.discovered_documents:
                    status = "✅ Extracted" if doc.get('hlg_data') else "⏳ Pending"
                    st.markdown(f"- **{doc['name']}**: {status}")
    
    # Tab 4: Visualization
    with tab4:
        st.header("🎨 Interactive Visualization")
        
        if not st.session_state.discovered_documents:
            st.warning("⚠️ No documents available. Please upload documents first.")
        elif not any(doc.get('hlg_data') for doc in st.session_state.discovered_documents):
            st.warning("⚠️ No graphs extracted yet. Please extract graphs first (Tab: Extract Graphs)")
        else:
            # Build combined graph
            try:
                builder = GraphBuilder(layout="linear")
                
                # Get schema levels for dynamic level handling
                schema = st.session_state.hierarchy_schema
                if schema:
                    levels = schema.get("hierarchy_levels", [])
                    levels.sort(key=lambda x: x.get("level", 0))
                    
                    # Build level mapping
                    level_map = {}
                    for level_info in levels:
                        level_num = level_info.get("level", 0)
                        level_key = f"Level{level_num}"
                        level_map[level_key] = {
                            "name": level_info.get("name", f"Level {level_num}"),
                            "description": level_info.get("description", "")
                        }
                else:
                    # Fallback to default 3-level structure
                    level_map = {
                        "Level3": {"name": "Level 3", "description": ""},
                        "Level2": {"name": "Level 2", "description": ""},
                        "Level1": {"name": "Level 1", "description": ""}
                    }
                
                # Format data structure similar to multi-paper mode
                # Convert documents to paper-like structure
                papers_data = []
                for doc in st.session_state.discovered_documents:
                    hlg_data = doc.get('hlg_data')
                    if not hlg_data:
                        continue
                    
                    # Map dynamic levels to standard structure for visualization
                    # We'll use Level3, Level2, Level1 as placeholders but with dynamic content
                    mapped_hlg = {
                        "Level3": [],
                        "Level2": [],
                        "Level1": []
                    }
                    
                    # Map nodes to appropriate levels based on discovered schema
                    # Sort levels by number (highest to lowest for Level3->Level2->Level1 mapping)
                    sorted_levels = sorted(level_map.keys(), key=lambda x: int(x.replace('Level', '')), reverse=True)
                    
                    # Map to 3-level structure: highest -> Level3, middle -> Level2, lowest -> Level1
                    if len(sorted_levels) >= 3:
                        mapped_hlg["Level3"] = hlg_data.get(sorted_levels[0], [])
                        mapped_hlg["Level2"] = hlg_data.get(sorted_levels[1], [])
                        mapped_hlg["Level1"] = hlg_data.get(sorted_levels[2], [])
                        # Add any additional levels to Level1
                        for level_key in sorted_levels[3:]:
                            mapped_hlg["Level1"].extend(hlg_data.get(level_key, []))
                    elif len(sorted_levels) == 2:
                        mapped_hlg["Level3"] = hlg_data.get(sorted_levels[0], [])
                        mapped_hlg["Level2"] = hlg_data.get(sorted_levels[1], [])
                    elif len(sorted_levels) == 1:
                        mapped_hlg["Level3"] = hlg_data.get(sorted_levels[0], [])
                    
                    # Keep relations as-is (they reference node names, not level keys)
                    mapped_hlg["Relations"] = hlg_data.get("Relations", [])
                    
                    paper_data = {
                        "id": doc.get('id', 'doc_1'),
                        "name": doc.get('name', 'Unknown'),
                        "hlg_data": mapped_hlg,
                        "color": doc.get('color', DOC_COLORS[0])
                    }
                    papers_data.append(paper_data)
                
                # Build multi-paper graph
                multi_paper_data = {
                    "papers": papers_data,
                    "cross_paper_relations": []  # No cross-document relations for now
                }
                
                builder.build_multi_paper_graph(multi_paper_data)
                
                # Generate HTML
                net = builder.to_pyvis(height="700px", width="100%")
                
                # Save to temporary file to get HTML content
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.html', mode='w', encoding='utf-8')
                temp_path = temp_file.name
                temp_file.close()  # Close immediately after getting path
                
                net.save_graph(temp_path)
                
                # Read the HTML content
                with open(temp_path, 'r', encoding='utf-8') as html_file:
                    html = html_file.read()
                
                # Clean up temp file (close file first, then delete with error handling)
                try:
                    import os
                    os.unlink(temp_path)
                except (OSError, PermissionError) as e:
                    # File might be locked on Windows, ignore the error
                    # The temp file will be cleaned up by the OS eventually
                    pass
                
                st.session_state.discovery_graph_html = html
                
                # Display graph
                components.html(html, height=800, scrolling=True)
                
                # Document filter
                st.markdown("---")
                st.subheader("📋 Document Filter")
                doc_names = [doc['name'] for doc in st.session_state.discovered_documents if doc.get('hlg_data')]
                selected_docs = st.multiselect(
                    "Select documents to highlight",
                    doc_names,
                    default=doc_names
                )
                
                # Rebuild graph with filter (simplified - in production, would filter nodes/edges)
                if len(selected_docs) < len(doc_names):
                    st.info(f"💡 Showing {len(selected_docs)} of {len(doc_names)} documents. Full graph shown above.")
            
            except Exception as e:
                st.error(f"❌ Error building visualization: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
    
    # Tab 5: Export
    with tab5:
        st.header("💾 Export Results")
        
        if not st.session_state.discovery_complete:
            st.warning("⚠️ Please complete hierarchy discovery and graph extraction first")
        else:
            # Prepare export data
            export_data = {
                "hierarchy_schema": st.session_state.hierarchy_schema,
                "documents": [
                    {
                        "id": doc.get('id'),
                        "name": doc.get('name'),
                        "color": doc.get('color'),
                        "hlg_data": doc.get('hlg_data')
                    }
                    for doc in st.session_state.discovered_documents
                ],
                "metadata": {
                    "model": st.session_state.model,
                    "total_documents": len(st.session_state.discovered_documents),
                    "discovery_timestamp": None  # Could add timestamp
                }
            }
            
            # Export JSON
            st.subheader("📥 Download Results")
            
            json_str = json.dumps(export_data, indent=2, ensure_ascii=False)
            st.download_button(
                label="📥 Download Hierarchy Discovery JSON",
                data=json_str,
                file_name="hierarchy_discovery_analysis.json",
                mime="application/json"
            )
            
            # Export graph HTML
            if st.session_state.discovery_graph_html:
                st.download_button(
                    label="📥 Download Interactive Graph HTML",
                    data=st.session_state.discovery_graph_html,
                    file_name="hierarchy_discovery_graph.html",
                    mime="text/html"
                )
            
            # Preview
            with st.expander("👁️ Preview Export Data"):
                st.json(export_data)
