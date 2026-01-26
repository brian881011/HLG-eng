"""
Render HLG Search Mode
"""

import streamlit as st
import json
import tempfile
import streamlit.components.v1 as components
import networkx as nx
from graph_builder import GraphBuilder
from utils import semantic_search_nodes, extract_subgraph_with_connected_components, get_node_level_badge, generate_paper_color

def render_hlg_search_mode():
    """Render the HLG semantic search mode."""
    st.header("🔍 HLG Search Mode - Semantic Subgraph Search")
    st.markdown("Search for nodes by text and visualize their connected subgraph. Load a multi-paper analysis JSON file to begin searching.")
    
    tab1, tab2 = st.tabs(["📁 Load JSON", "🔍 Search & Visualize"])
    
    # Tab 1: Load JSON
    with tab1:
        st.markdown("### 📁 Load Multi-Paper Analysis JSON")
        st.markdown("""
        **Load a multi-paper analysis JSON file to enable semantic search**
        
        Upload a JSON file exported from Multi-Paper Mode to search for nodes and visualize subgraphs.
        """)
        
        uploaded_json = st.file_uploader(
            "Choose a multi-paper JSON file",
            type=['json'],
            key="hlg_mode_json_upload",
            help="Upload a multi-paper analysis JSON file exported from Multi-Paper Mode"
        )
        
        if uploaded_json is not None:
            try:
                json_content = json.loads(uploaded_json.read().decode('utf-8'))
                
                # Validate multi-paper structure
                if "papers" in json_content and isinstance(json_content.get("papers"), list):
                    # Ensure papers have color info
                    PAPER_COLORS = [
                        {"name": "Blue", "hex": "#4A90E2", "l3": "#4A90E2", "l2p": "#9B59B6", "l2m": "#50C878", "l1": "#9B9B9B"},
                        {"name": "Red", "hex": "#E74C3C", "l3": "#E74C3C", "l2p": "#E67E22", "l2m": "#F39C12", "l1": "#BDC3C7"},
                        {"name": "Green", "hex": "#27AE60", "l3": "#27AE60", "l2p": "#16A085", "l2m": "#1ABC9C", "l1": "#95A5A6"},
                        {"name": "Purple", "hex": "#8E44AD", "l3": "#8E44AD", "l2p": "#9B59B6", "l2m": "#BB79C6", "l1": "#A9AEAF"},
                        {"name": "Orange", "hex": "#D35400", "l3": "#D35400", "l2p": "#E67E22", "l2m": "#F39C12", "l1": "#BDC3C7"}
                    ]
                    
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
                    
                    st.info("💡 Go to the 'Search & Visualize' tab to search for nodes!")
                    
                    # Show papers list
                    st.markdown("### 📚 Loaded Papers:")
                    for idx, paper in enumerate(json_content["papers"]):
                        color = paper.get('color', PAPER_COLORS[0])
                        st.markdown(f"**{idx+1}.** {paper.get('name', 'Unknown')} - <span style='background-color: {color['hex']}; color: white; padding: 2px 8px; border-radius: 4px;'>{color['name']}</span>", unsafe_allow_html=True)
                    
                    # Show quick preview
                    with st.expander("👁️ Preview Loaded Data"):
                        preview_data = json_content.copy()
                        for paper in preview_data.get("papers", []):
                            if "text" in paper:
                                paper["text"] = f"{paper['text'][:200]}... (truncated)"
                        st.json(preview_data)
                else:
                    st.error("❌ Invalid multi-paper JSON format. Missing 'papers' array")
                    st.info("💡 Make sure you're uploading a file exported from Multi-Paper Mode.")
                    
            except json.JSONDecodeError as e:
                st.error(f"❌ Invalid JSON file: {str(e)}")
            except Exception as e:
                st.error(f"❌ Error loading JSON: {str(e)}")
        else:
            st.info("👆 Upload a multi-paper JSON file to get started")
    
    # Tab 2: Search & Visualize
    with tab2:
        st.markdown("### 🔍 Semantic Search & Subgraph Visualization")
        st.markdown("""
        **Search for nodes by text and visualize their connected subgraph**
        
        Enter text to search for nodes semantically. The system will find matching nodes and display
        all connected components (all nodes reachable from the found nodes).
        """)
        
        if not st.session_state.multi_graph_data:
            st.warning("⚠️ No multi-paper analysis data available")
            st.info("💡 Please load a multi-paper JSON file in the 'Load JSON' tab first.")
        else:
            # Search input
            st.markdown("### 🔎 Search for Nodes")
            search_text = st.text_input(
                "Enter text to search for nodes:",
                key="hlg_search_input",
                placeholder="e.g., 'machine learning', 'optimization', 'neural network'",
                help="Search for nodes by keywords or phrases. The system will find semantically similar nodes."
            )
            
            # Search threshold slider
            threshold = st.slider(
                "Similarity Threshold:",
                min_value=0.0,
                max_value=1.0,
                value=0.4,
                step=0.05,
                help="Lower threshold = more matches (may include less relevant results). Higher threshold = fewer but more precise matches."
            )
            
            if st.button("🔍 Search", key="hlg_search_button"):
                if not search_text or not search_text.strip():
                    st.warning("⚠️ Please enter search text")
                else:
                    with st.spinner("Searching for matching nodes..."):
                        # Perform semantic search
                        matches = semantic_search_nodes(
                            search_text,
                            st.session_state.multi_graph_data,
                            threshold=threshold
                        )
                        
                        if not matches:
                            st.info(f"ℹ️ No nodes found matching '{search_text}' with threshold {threshold:.2f}")
                            st.caption("💡 Try lowering the similarity threshold or using different keywords")
                        else:
                            st.success(f"✅ Found {len(matches)} matching node(s)")
                            
                            # Display matches
                            st.markdown("### 📋 Matching Nodes:")
                            matching_node_ids = []
                            
                            for idx, (node_id, node_name, paper_id, score) in enumerate(matches, 1):
                                # Find paper info
                                paper_info = next(
                                    (p for p in st.session_state.multi_papers if p['id'] == paper_id),
                                    None
                                )
                                paper_name = paper_info['name'] if paper_info else paper_id
                                paper_color = paper_info['color']['hex'] if paper_info else '#666'
                                
                                # Get level badge
                                hlg_data = paper_info.get('hlg_data', {}) if paper_info else {}
                                level_badge = get_node_level_badge(node_name, hlg_data)
                                
                                # Display match
                                st.markdown(f"""
                                **[{idx}]** {level_badge} **{node_name}** 
                                <span style="background-color: {paper_color}; color: white; padding: 2px 6px; border-radius: 3px;" title="{paper_name}">{paper_name[:20]}</span>
                                <span style="color: #666; font-size: 0.9em;">(Similarity: {score:.2f})</span>
                                """, unsafe_allow_html=True)
                                
                                matching_node_ids.append(node_id)
                            
                            # Store matching nodes in session state
                            st.session_state.hlg_matching_nodes = matching_node_ids
                            st.session_state.hlg_search_text = search_text
                            
                            st.markdown("---")
                            
                            # Extract and visualize subgraph
                            st.markdown("### 🎨 Subgraph Visualization")
                            
                            try:
                                # Build the full graph first
                                builder = GraphBuilder(layout="linear")
                                full_graph = builder.build_multi_paper_graph(st.session_state.multi_graph_data)
                                
                                # Extract subgraph with all connected components
                                subgraph = extract_subgraph_with_connected_components(full_graph, matching_node_ids)
                                
                                if subgraph.number_of_nodes() == 0:
                                    st.warning("⚠️ No connected components found. The matching nodes may be isolated.")
                                else:
                                    # Display subgraph statistics
                                    col1, col2, col3 = st.columns(3)
                                    col1.metric("Matching Nodes", len(matching_node_ids))
                                    col2.metric("Subgraph Nodes", subgraph.number_of_nodes())
                                    col3.metric("Subgraph Edges", subgraph.number_of_edges())
                                    
                                    st.markdown("---")
                                    
                                    # Layout selection for subgraph
                                    subgraph_layout_option = st.radio(
                                        "📐 Layout Style:",
                                        ["Linear (Horizontal Lines)", "Circular (Concentric Circles)"],
                                        horizontal=True,
                                        key="hlg_layout",
                                        help="Choose how nodes are arranged in the subgraph"
                                    )
                                    subgraph_layout = "circular" if subgraph_layout_option == "Circular (Concentric Circles)" else "linear"
                                    
                                    # Create a new GraphBuilder with the subgraph
                                    subgraph_builder = GraphBuilder(layout=subgraph_layout)
                                    subgraph_builder.G = subgraph
                                    
                                    # Generate visualization
                                    with st.spinner("Generating subgraph visualization..."):
                                        net = subgraph_builder.to_pyvis(height="700px", width="100%")
                                        
                                        # Save to temporary file
                                        with tempfile.NamedTemporaryFile(delete=False, suffix='.html', mode='w', encoding='utf-8') as f:
                                            net.save_graph(f.name)
                                            st.session_state.hlg_subgraph_html = f.name
                                            
                                            # Read and display
                                            with open(f.name, 'r', encoding='utf-8') as html_file:
                                                html_content = html_file.read()
                                                components.html(html_content, height=750, scrolling=True)
                                    
                                    st.info("💡 **Tip**: This subgraph shows all nodes reachable from the matching nodes. You can drag nodes and zoom in/out!")
                            
                            except Exception as e:
                                st.error(f"❌ Error creating subgraph visualization: {str(e)}")
                                import traceback
                                with st.expander("🐛 Error Details"):
                                    st.code(traceback.format_exc())
            
            # Show previous search results if available
            if st.session_state.get('hlg_matching_nodes') and st.session_state.get('hlg_search_text'):
                st.markdown("---")
                st.markdown("### 📌 Previous Search")
                st.caption(f"Last search: '{st.session_state.hlg_search_text}' - Found {len(st.session_state.hlg_matching_nodes)} node(s)")
                if st.button("🔄 Re-run Last Search", key="hlg_rerun_search"):
                    # Trigger re-run by setting search text
                    st.session_state.hlg_search_input = st.session_state.hlg_search_text
                    st.experimental_rerun()



