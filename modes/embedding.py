"""
Render Embedding Mode
"""

import streamlit as st
import json
import numpy as np
import streamlit.components.v1 as components
from sklearn.decomposition import PCA
from llm_parser import LLMParser
from visualizations import generate_2d_networkx_visualization
from utils import generate_paper_color, hsl_to_hex

def render_embedding_mode():
    """Render the embedding visualization mode."""
    
    st.header("🌐 Embedding Mode - Multi-Researcher Visualization")
    st.markdown("Generate embeddings of Level 3 nodes from multiple researchers and visualize their semantic relationships. Each researcher's nodes are colored the same.")
    
    tab1, tab2 = st.tabs(["📁 Load JSON & Generate Embeddings", "🎨 2D Visualization"])
    
    # Tab 1: Load JSON and generate embeddings
    with tab1:
        st.markdown("### Upload Researcher JSON Files")
        st.caption("Upload multiple JSON files, one for each researcher. You can customize researcher names after uploading. Default names: R1, R2, etc.")
        
        uploaded_jsons = st.file_uploader(
            "Choose JSON files (one per researcher)",
            type=['json'],
            accept_multiple_files=True,
            key="embedding_json_upload",
            help="Upload JSON files exported from Single-Paper or Multi-Paper Mode. Each file represents one researcher."
        )
        
        if uploaded_jsons and len(uploaded_jsons) > 0:
            try:
                # Initialize session state for custom researcher names if not exists
                if 'embedding_researcher_names' not in st.session_state:
                    st.session_state.embedding_researcher_names = {}
                
                # Generate distinct colors for researchers
                # Use hue range 0.0 to 0.45 (red to yellow-green spectrum) to avoid conflicts with clusters
                import colorsys
                researcher_colors = {}
                default_researcher_ids = []
                for idx, uploaded_json in enumerate(uploaded_jsons):
                    default_id = f"R{idx + 1}"
                    default_researcher_ids.append(default_id)
                    # Generate distinct colors using HSV color space
                    # Map to hue range 0.0-0.45 (red to yellow-green) to separate from clusters (0.55-1.0)
                    if len(uploaded_jsons) > 1:
                        hue = 0.0 + (idx / max(len(uploaded_jsons) - 1, 1)) * 0.45
                    else:
                        hue = 0.225  # Middle of researcher range for single researcher
                    rgb = colorsys.hsv_to_rgb(hue, 0.8, 0.9)
                    color_hex = f"#{int(rgb[0]*255):02x}{int(rgb[1]*255):02x}{int(rgb[2]*255):02x}"
                    researcher_colors[default_id] = color_hex
                
                # Allow customization of researcher names
                st.markdown("#### ✏️ Customize Researcher Names (Optional)")
                st.caption("You can customize the researcher names. Leave blank to use default names (R1, R2, etc.)")
                
                custom_names = {}
                name_cols = st.columns(min(len(uploaded_jsons), 3))
                for idx, uploaded_json in enumerate(uploaded_jsons):
                    default_id = default_researcher_ids[idx]
                    col_idx = idx % 3
                    with name_cols[col_idx]:
                        # Get existing custom name or default
                        existing_name = st.session_state.embedding_researcher_names.get(default_id, default_id)
                        if existing_name == default_id:
                            existing_name = ""  # Show empty for default names
                        
                        custom_name = st.text_input(
                            f"Researcher {idx + 1}",
                            value=existing_name,
                            key=f"researcher_name_{idx}",
                            placeholder=default_id,
                            help=f"Custom name for {uploaded_json.name} (default: {default_id})"
                        )
                        
                        # Use custom name if provided, otherwise use default
                        if custom_name and custom_name.strip():
                            custom_names[default_id] = custom_name.strip()
                            st.session_state.embedding_researcher_names[default_id] = custom_name.strip()
                        else:
                            custom_names[default_id] = default_id
                            # Keep default in session state
                            if default_id not in st.session_state.embedding_researcher_names:
                                st.session_state.embedding_researcher_names[default_id] = default_id
                
                # Create mapping from default IDs to custom names
                researcher_id_mapping = {}  # Maps default_id -> custom_name
                for default_id in default_researcher_ids:
                    custom_name = custom_names.get(default_id, default_id)
                    researcher_id_mapping[default_id] = custom_name
                    # Update colors dictionary with custom name
                    if custom_name != default_id:
                        researcher_colors[custom_name] = researcher_colors[default_id]
                        # Keep default for backward compatibility
                        if default_id in researcher_colors:
                            del researcher_colors[default_id]
                
                # Store mapping in session state for use during embedding generation
                st.session_state.embedding_researcher_id_mapping = researcher_id_mapping
                st.session_state.embedding_researcher_colors = researcher_colors
                
                # Process each JSON file
                nodes_data = []  # List of {node_name, paper_id, paper_name, paper_color, researcher_id, researcher_color}
                all_papers = {}  # Track all papers across researchers
                
                # Store JSON contents to avoid re-reading files
                json_contents = []
                for uploaded_json in uploaded_jsons:
                    # Reset file pointer and read content
                    uploaded_json.seek(0)
                    json_contents.append(json.loads(uploaded_json.read().decode('utf-8')))
                
                for idx, json_content in enumerate(json_contents):
                    default_id = default_researcher_ids[idx]
                    researcher_id = researcher_id_mapping.get(default_id, default_id)  # Use custom name if available
                    # Get color - check both custom name and default ID
                    researcher_color = researcher_colors.get(researcher_id, researcher_colors.get(default_id, '#4A90E2'))
                    
                    # Check if it's a multi-paper JSON or single-paper JSON
                    if "papers" in json_content and isinstance(json_content.get("papers"), list):
                        # Multi-paper JSON format
                        for paper in json_content["papers"]:
                            paper_id = paper.get('id', f'unknown_{researcher_id}')
                            paper_name = paper.get('name', 'Unknown')
                            paper_color = paper.get('color', {})
                            color_hex = paper_color.get('hex', '#4A90E2') if isinstance(paper_color, dict) else '#4A90E2'
                            
                            # Store paper info
                            full_paper_id = f"{researcher_id}_{paper_id}"
                            all_papers[full_paper_id] = {
                                'paper_id': paper_id,
                                'paper_name': paper_name,
                                'paper_color': color_hex,
                                'researcher_id': researcher_id,
                                'researcher_color': researcher_color
                            }
                            
                            hlg_data = paper.get('hlg_data', {})
                            level3_nodes = hlg_data.get('Level3', [])
                            
                            for node_name in level3_nodes:
                                nodes_data.append({
                                    'node_name': node_name,
                                    'paper_id': full_paper_id,
                                    'paper_name': paper_name,
                                    'paper_color': color_hex,
                                    'researcher_id': researcher_id,
                                    'researcher_color': researcher_color
                                })
                    else:
                        # Single-paper JSON format
                        # Get filename from the original uploaded file
                        original_file = uploaded_jsons[idx]
                        paper_name = original_file.name.replace('.json', '')
                        paper_id = f'paper_{researcher_id}'
                        full_paper_id = f"{researcher_id}_{paper_id}"
                        
                        all_papers[full_paper_id] = {
                            'paper_id': paper_id,
                            'paper_name': paper_name,
                            'paper_color': researcher_color,  # Use researcher color for single papers
                            'researcher_id': researcher_id,
                            'researcher_color': researcher_color
                        }
                        
                        level3_nodes = json_content.get('Level3', [])
                        for node_name in level3_nodes:
                            nodes_data.append({
                                'node_name': node_name,
                                'paper_id': full_paper_id,
                                'paper_name': paper_name,
                                'paper_color': researcher_color,
                                'researcher_id': researcher_id,
                                'researcher_color': researcher_color
                            })
                
                if len(nodes_data) == 0:
                    st.warning("⚠️ No Level 3 nodes found in the uploaded JSON files. Make sure the papers have been analyzed.")
                else:
                    # Count nodes by researcher
                    researcher_counts = {}
                    for node in nodes_data:
                        researcher_id = node['researcher_id']
                        researcher_counts[researcher_id] = researcher_counts.get(researcher_id, 0) + 1
                    
                    st.success(f"✅ Successfully loaded {len(uploaded_jsons)} researcher file(s)")
                    st.info(f"📊 Found {len(nodes_data)} Level 3 nodes from {len(uploaded_jsons)} researcher(s)")
                    
                    # Show node breakdown by researcher
                    with st.expander("📋 Node Breakdown by Researcher"):
                        for researcher_id in sorted(researcher_counts.keys()):
                            count = researcher_counts[researcher_id]
                            # Get color - check both custom name and default ID
                            color = researcher_colors.get(researcher_id, '#4A90E2')
                            st.markdown(
                                f'<div style="display: flex; align-items: center; margin: 5px 0;">'
                                f'<div style="width: 20px; height: 20px; background-color: {color}; '
                                f'border-radius: 50%; border: 1px solid #ccc; margin-right: 8px;"></div>'
                                f'<span><strong>{researcher_id}</strong>: {count} Level 3 nodes</span>'
                                f'</div>',
                                unsafe_allow_html=True
                            )
                        
                        # Generate embeddings button
                        if st.button("🚀 Generate Embeddings & Create 3D Visualization"):
                            with st.spinner("Generating embeddings for Level 3 nodes..."):
                                try:
                                    # Initialize parser for embeddings
                                    parser = LLMParser(model=st.session_state.get('model', 'anthropic/claude-3.5-sonnet'))
                                    
                                    # Extract node names
                                    node_names = [node['node_name'] for node in nodes_data]
                                    
                                    # Generate embeddings using SciBERT
                                    embeddings = parser.generate_embeddings(
                                        texts=node_names,
                                        model="scibert"
                                    )
                                    
                                    # Convert to numpy array
                                    embeddings_array = np.array(embeddings)
                                    
                                    # Apply PCA to reduce to 3D
                                    if embeddings_array.shape[1] > 3:
                                        pca = PCA(n_components=3)
                                        embeddings_3d = pca.fit_transform(embeddings_array)
                                        
                                        # Show explained variance
                                        explained_variance = sum(pca.explained_variance_ratio_)
                                        st.info(f"📊 PCA: {explained_variance:.1%} of variance explained by first 3 components")
                                    else:
                                        embeddings_3d = embeddings_array
                                        explained_variance = 1.0
                                    
                                    # Extract L3→L3 relations from all uploaded JSONs
                                    edges = []
                                    
                                    # Process each uploaded JSON to extract relations
                                    # Re-read JSON files for edge extraction (reset file pointers)
                                    # Get researcher mapping from session state
                                    edge_researcher_mapping = st.session_state.get('embedding_researcher_id_mapping', researcher_id_mapping)
                                    for idx, uploaded_json in enumerate(uploaded_jsons):
                                        default_id = default_researcher_ids[idx]
                                        researcher_id = edge_researcher_mapping.get(default_id, default_id)  # Use custom name
                                        uploaded_json.seek(0)  # Reset file pointer
                                        json_content = json.loads(uploaded_json.read().decode('utf-8'))
                                        
                                        # Check if it's a multi-paper JSON or single-paper JSON
                                        if "papers" in json_content and isinstance(json_content.get("papers"), list):
                                            # Multi-paper JSON format
                                            for paper in json_content["papers"]:
                                                paper_id = paper.get('id', 'unknown')
                                                full_paper_id = f"{researcher_id}_{paper_id}"
                                                hlg_data = paper.get('hlg_data', {})
                                                relations = hlg_data.get('Relations', [])
                                                level3_nodes = set(hlg_data.get('Level3', []))
                                                
                                                for rel in relations:
                                                    source = rel.get('source')
                                                    target = rel.get('target')
                                                    
                                                    # Check if both are Level 3 nodes
                                                    if source in level3_nodes and target in level3_nodes:
                                                        edges.append({
                                                            'source': source,
                                                            'target': target,
                                                            'source_paper': full_paper_id,
                                                            'target_paper': full_paper_id,
                                                            'relation': rel.get('relation', 'related-to'),
                                                            'confidence': rel.get('confidence', 5)
                                                        })
                                            
                                            # Cross-paper relations within the same researcher
                                            cross_paper_relations = json_content.get('cross_paper_relations', [])
                                            for rel in cross_paper_relations:
                                                source = rel.get('source')
                                                target = rel.get('target')
                                                source_paper = rel.get('source_paper')
                                                target_paper = rel.get('target_paper')
                                                
                                                # Check if both are Level 3 nodes
                                                source_is_l3 = False
                                                target_is_l3 = False
                                                
                                                for paper in json_content["papers"]:
                                                    if paper.get('id') == source_paper:
                                                        if source in paper.get('hlg_data', {}).get('Level3', []):
                                                            source_is_l3 = True
                                                    if paper.get('id') == target_paper:
                                                        if target in paper.get('hlg_data', {}).get('Level3', []):
                                                            target_is_l3 = True
                                                
                                                if source_is_l3 and target_is_l3:
                                                    edges.append({
                                                        'source': source,
                                                        'target': target,
                                                        'source_paper': f"{researcher_id}_{source_paper}",
                                                        'target_paper': f"{researcher_id}_{target_paper}",
                                                        'relation': rel.get('relation', 'related-to'),
                                                        'confidence': rel.get('confidence', 5)
                                                    })
                                        else:
                                            # Single-paper JSON format
                                            full_paper_id = f"{researcher_id}_paper_{researcher_id}"
                                            relations = json_content.get('Relations', [])
                                            level3_nodes = set(json_content.get('Level3', []))
                                            
                                            for rel in relations:
                                                source = rel.get('source')
                                                target = rel.get('target')
                                                
                                                # Check if both are Level 3 nodes
                                                if source in level3_nodes and target in level3_nodes:
                                                    edges.append({
                                                        'source': source,
                                                        'target': target,
                                                        'source_paper': full_paper_id,
                                                        'target_paper': full_paper_id,
                                                        'relation': rel.get('relation', 'related-to'),
                                                        'confidence': rel.get('confidence', 5)
                                                    })
                                    
                                    # Store in session state
                                    st.session_state.embedding_data = {
                                        'nodes_data': nodes_data,
                                        'embeddings_3d': embeddings_3d.tolist(),
                                        'edges': edges,
                                        'researcher_colors': researcher_colors,
                                        'all_papers': all_papers,
                                        'pca_explained_variance': explained_variance
                                    }
                                    
                                    st.success(f"✅ Generated embeddings and found {len(edges)} L3→L3 relations!")
                                    st.info("💡 Go to the '3D Visualization' tab to see the interactive plot!")
                                    
                                except Exception as e:
                                    st.error(f"❌ Error generating embeddings: {str(e)}")
                                    import traceback
                                    st.code(traceback.format_exc())
            
            except json.JSONDecodeError as e:
                st.error(f"❌ Invalid JSON file: {str(e)}")
            except Exception as e:
                st.error(f"❌ Error loading JSON: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
        else:
            st.info("👆 Upload JSON file(s) to get started. Each file represents one researcher (R1, R2, etc.)")
    
    # Tab 2: 2D Visualization
    with tab2:
        st.markdown("### 2D Embedding Visualization")
        st.caption("Interactive network graph showing semantic relationships between Level 3 nodes")
        
        if not st.session_state.embedding_data:
            st.warning("⚠️ No embedding data available. Please load a JSON file and generate embeddings in the first tab.")
        else:
            embedding_data = st.session_state.embedding_data
            
            # Validate embedding data structure
            required_keys = ['nodes_data', 'embeddings_3d', 'edges']
            missing_keys = [key for key in required_keys if key not in embedding_data]
            if missing_keys:
                st.error(f"❌ Invalid embedding data structure. Missing keys: {missing_keys}")
                st.info("💡 Please regenerate embeddings in the first tab.")
                return
            
            nodes_data = embedding_data['nodes_data']
            embeddings_3d = np.array(embedding_data['embeddings_3d'])
            edges = embedding_data['edges']
            researcher_colors = embedding_data.get('researcher_colors', {})
            all_papers = embedding_data.get('all_papers', {})
            
            # Validate data
            if not nodes_data or len(nodes_data) == 0:
                st.error("❌ No nodes found in embedding data.")
                st.info("💡 Please regenerate embeddings in the first tab.")
                return
            
            if embeddings_3d.shape[0] != len(nodes_data):
                st.error(f"❌ Mismatch: {len(nodes_data)} nodes but {embeddings_3d.shape[0]} embeddings.")
                st.info("💡 Please regenerate embeddings in the first tab.")
                return
            
            # Group nodes by researcher for coloring and filtering
            nodes_by_researcher = {}
            nodes_by_paper = {}  # Keep for compatibility
            for i, node in enumerate(nodes_data):
                if not isinstance(node, dict) or 'paper_id' not in node:
                    st.error(f"❌ Invalid node structure at index {i}: {node}")
                    return
                
                researcher_id = node.get('researcher_id', 'Unknown')
                researcher_color = node.get('researcher_color', '#4A90E2')
                paper_id = node['paper_id']
                
                # Group by researcher
                if researcher_id not in nodes_by_researcher:
                    nodes_by_researcher[researcher_id] = {
                        'indices': [],
                        'names': [],
                        'colors': [],
                        'researcher_color': researcher_color
                    }
                nodes_by_researcher[researcher_id]['indices'].append(i)
                nodes_by_researcher[researcher_id]['names'].append(node.get('node_name', f'Node_{i}'))
                nodes_by_researcher[researcher_id]['colors'].append(researcher_color)
                
                # Also group by paper for compatibility
                if paper_id not in nodes_by_paper:
                    nodes_by_paper[paper_id] = {
                        'indices': [],
                        'names': [],
                        'colors': [],
                        'paper_name': node.get('paper_name', 'Unknown'),
                        'researcher_id': researcher_id,
                        'researcher_color': researcher_color
                    }
                nodes_by_paper[paper_id]['indices'].append(i)
                nodes_by_paper[paper_id]['names'].append(node.get('node_name', f'Node_{i}'))
                nodes_by_paper[paper_id]['colors'].append(researcher_color)  # Use researcher color
            
            # Debug information (collapsible)
            with st.expander("🔍 Debug Information", expanded=False):
                # Calculate coordinate ranges
                all_x = embeddings_3d[:, 0]
                all_y = embeddings_3d[:, 1]
                all_z = embeddings_3d[:, 2]
                
                debug_info = {
                    "total_nodes": len(nodes_data),
                    "embeddings_shape": embeddings_3d.shape,
                    "total_edges": len(edges),
                    "papers_found": len(nodes_by_paper),
                    "paper_ids": list(nodes_by_paper.keys()),
                    "coordinate_ranges": {
                        "x": {"min": float(np.min(all_x)), "max": float(np.max(all_x)), "range": float(np.max(all_x) - np.min(all_x))},
                        "y": {"min": float(np.min(all_y)), "max": float(np.max(all_y)), "range": float(np.max(all_y) - np.min(all_y))},
                        "z": {"min": float(np.min(all_z)), "max": float(np.max(all_z)), "range": float(np.max(all_z) - np.min(all_z))}
                    },
                    "has_nan": bool(np.any(np.isnan(embeddings_3d))),
                    "has_inf": bool(np.any(np.isinf(embeddings_3d))),
                    "sample_node": nodes_data[0] if nodes_data else None
                }
                st.json(debug_info)
                
                # Warn if coordinates are problematic
                if debug_info["has_nan"]:
                    st.error("❌ Embeddings contain NaN values!")
                if debug_info["has_inf"]:
                    st.error("❌ Embeddings contain infinite values!")
                if debug_info["coordinate_ranges"]["x"]["range"] < 1e-6:
                    st.warning("⚠️ X coordinates have very small range - nodes may be clustered at one point")
                if debug_info["coordinate_ranges"]["y"]["range"] < 1e-6:
                    st.warning("⚠️ Y coordinates have very small range - nodes may be clustered at one point")
                if debug_info["coordinate_ranges"]["z"]["range"] < 1e-6:
                    st.warning("⚠️ Z coordinates have very small range - nodes may be clustered at one point")
            
            # Visualization controls
            st.markdown("#### 🎛️ Display Controls")
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                node_size = st.slider("Node Size", min_value=6, max_value=20, value=10, step=1,
                                     help="Adjust the size of node markers (labels appear outside nodes)")
            
            with col2:
                show_labels = st.checkbox("Show Node Names", value=False,
                                        help="Display node names as text labels")
            
            with col3:
                show_cluster_labels = st.checkbox("Show Cluster Labels", value=False,
                                                 help="Display cluster names on nodes (overrides node names)")
            
            with col4:
                show_edges = st.checkbox("Show Edges", value=True,
                                       help="Display connections between related nodes")
            
            with col5:
                min_confidence = st.slider("Min Edge Confidence", min_value=1, max_value=10, value=5, step=1,
                                          help="Only show edges with confidence >= this value")
            
            # Plot height in a new row
            col_height = st.columns(1)
            with col_height[0]:
                plot_height = st.slider("Plot Height", min_value=600, max_value=1200, value=900, step=50,
                                      help="Adjust the height of the visualization")
            
            # Researcher and Paper filtering
            st.markdown("#### 📚 Filter by Researchers/Papers")
            
            if not nodes_by_researcher:
                st.error("❌ No researchers found in the data. Please check your JSON file.")
                return
            
            # Researcher selection
            researcher_ids = sorted(nodes_by_researcher.keys())
            selected_researchers = st.multiselect(
                "👥 Select Researchers (leave empty to show all)",
                options=researcher_ids,
                default=researcher_ids,
                help="Filter visualization to show only selected researchers. Nodes from the same researcher share the same color."
            )
            
            # Paper selection (optional)
            paper_names = [nodes_by_paper[pid]['paper_name'] for pid in nodes_by_paper.keys()]
            selected_papers = st.multiselect(
                "📄 Select Papers (optional, leave empty to show all)",
                options=paper_names,
                default=[],
                help="Optionally filter by specific papers"
            )
            
            # Filter nodes based on selected researchers and papers
            if not selected_researchers and not selected_papers:
                selected_paper_ids = set(nodes_by_paper.keys())  # Show all if nothing selected
                st.info("💡 Showing all researchers and papers")
            else:
                selected_paper_ids = set()
                
                # Filter by researchers
                if selected_researchers:
                    for pid, data in nodes_by_paper.items():
                        if data.get('researcher_id') in selected_researchers:
                            selected_paper_ids.add(pid)
                else:
                    # If no researchers selected but papers are, start with all
                    selected_paper_ids = set(nodes_by_paper.keys())
                
                # Further filter by papers if specified
                if selected_papers:
                    paper_filtered = {pid for pid, data in nodes_by_paper.items() 
                                     if data['paper_name'] in selected_papers}
                    selected_paper_ids = selected_paper_ids & paper_filtered
            
            # Filter selected_paper_ids to only include papers that exist in nodes_by_paper
            valid_selected_paper_ids = {pid for pid in selected_paper_ids if pid in nodes_by_paper}
            
            if len(valid_selected_paper_ids) < len(selected_paper_ids):
                missing = selected_paper_ids - valid_selected_paper_ids
                st.warning(f"⚠️ Some selected papers not found in data: {missing}")
            
            if not valid_selected_paper_ids:
                st.warning("⚠️ No valid papers selected. Please select at least one paper.")
                return
            
            # Update selected_paper_ids to only valid ones
            selected_paper_ids = valid_selected_paper_ids
            
            # Check if we have any nodes to display after filtering
            total_visible_nodes = sum(len(nodes_by_paper[pid]['indices']) for pid in selected_paper_ids)
            if total_visible_nodes == 0:
                st.warning("⚠️ No nodes to display. Please select at least one paper.")
                return
            
            # Generate 2D NetworkX visualization
            with st.spinner("🔄 Clustering nodes and generating visualization..."):
                html_content, cluster_info = generate_2d_networkx_visualization(
                    nodes_data, embeddings_3d, edges, nodes_by_paper, 
                    selected_paper_ids, show_labels, node_size, plot_height, min_confidence, show_cluster_labels
                )
            
            # Display researcher legend with shapes
            if nodes_by_researcher:
                st.markdown("#### 👥 Researchers (Node Shapes)")
                # Create shape mapping for legend (same as in visualization - using external label shapes)
                researcher_shapes = ['dot', 'square', 'triangle', 'triangleDown', 'diamond', 'star', 'hexagon']
                researcher_cols = st.columns(min(len(nodes_by_researcher), 4))
                for idx, (researcher_id, data) in enumerate(sorted(nodes_by_researcher.items())):
                    col_idx = idx % 4
                    with researcher_cols[col_idx]:
                        color = data['researcher_color']
                        count = len(data['indices'])
                        shape = researcher_shapes[idx % len(researcher_shapes)]
                        
                        # Create shape icon based on shape type
                        shape_icon = "●"  # Default dot
                        if shape == 'square':
                            shape_icon = "■"
                        elif shape == 'triangle':
                            shape_icon = "▲"
                        elif shape == 'triangleDown':
                            shape_icon = "▼"
                        elif shape == 'diamond':
                            shape_icon = "◆"
                        elif shape == 'star':
                            shape_icon = "★"
                        elif shape == 'hexagon':
                            shape_icon = "⬡"
                        
                        st.markdown(
                            f'<div style="display: flex; align-items: center; margin: 5px 0;">'
                            f'<div style="width: 24px; height: 24px; display: flex; align-items: center; justify-content: center; '
                            f'font-size: 18px; color: {color}; margin-right: 8px;" title="Shape: {shape}">{shape_icon}</div>'
                            f'<span><strong>{researcher_id}</strong>: {count} nodes</span>'
                            f'</div>',
                            unsafe_allow_html=True
                        )
            
            # Display cluster information and legend
            if cluster_info:
                st.markdown("#### 📊 Cluster Information")
                col_info1, col_info2, col_info3, col_info4 = st.columns(4)
                with col_info1:
                    st.info(f"🔵 **{cluster_info['n_clusters']} Clusters** detected")
                with col_info2:
                    st.caption(f"Method: {cluster_info['method']}")
                with col_info3:
                    if cluster_info['silhouette_score']:
                        st.caption(f"Quality Score: {cluster_info['silhouette_score']:.2f}")
                with col_info4:
                    # Prepare JSON export data
                    export_data = {
                        'clustering_info': {
                            'n_clusters': cluster_info['n_clusters'],
                            'method': cluster_info['method'],
                            'silhouette_score': cluster_info['silhouette_score'],
                            'total_nodes': total_visible_nodes
                        },
                        'clusters': []
                    }
                    
                    # Build cluster data for export
                    if cluster_info.get('cluster_nodes'):
                        sorted_clusters = sorted(cluster_info['cluster_nodes'].items(),
                                               key=lambda x: int(x[0].split()[-1]) if x[0].split()[-1].isdigit() else 999)
                        
                        for cluster_label, nodes in sorted_clusters:
                            cluster_color = cluster_info['cluster_color_map'].get(cluster_label, '#cccccc')
                            
                            # Group nodes by paper
                            nodes_by_paper = {}
                            # Group nodes by researcher
                            nodes_by_researcher = {}
                            # Detailed node list with researcher info
                            detailed_nodes = []
                            
                            for node_info in nodes:
                                paper = node_info['paper']
                                researcher_id = node_info.get('researcher_id', 'Unknown')
                                researcher_color = node_info.get('researcher_color', '#4A90E2')
                                
                                if paper not in nodes_by_paper:
                                    nodes_by_paper[paper] = []
                                nodes_by_paper[paper].append(node_info['name'])
                                
                                if researcher_id not in nodes_by_researcher:
                                    nodes_by_researcher[researcher_id] = []
                                nodes_by_researcher[researcher_id].append(node_info['name'])
                                
                                detailed_nodes.append({
                                    'name': node_info['name'],
                                    'paper': paper,
                                    'researcher_id': researcher_id,
                                    'researcher_color': researcher_color
                                })
                            
                            cluster_data = {
                                'cluster_label': cluster_label,
                                'cluster_color': cluster_color,
                                'node_count': len(nodes),
                                'nodes': sorted([node['name'] for node in nodes]),
                                'nodes_by_paper': {paper: sorted(node_names) for paper, node_names in nodes_by_paper.items()},
                                'nodes_by_researcher': {researcher_id: sorted(node_names) for researcher_id, node_names in nodes_by_researcher.items()},
                                'detailed_nodes': sorted(detailed_nodes, key=lambda x: x['name'])
                            }
                            export_data['clusters'].append(cluster_data)
                    
                    # Export button
                    json_str = json.dumps(export_data, indent=2, ensure_ascii=False)
                    st.download_button(
                        label="💾 Export Clusters JSON",
                        data=json_str,
                        file_name="cluster_analysis.json",
                        mime="application/json",
                        help="Download cluster information and node lists as JSON"
                    )
                
                # Cluster legend with counts
                st.markdown("##### 🎨 Cluster Legend")
                if cluster_info.get('cluster_counts'):
                    cluster_items = sorted(cluster_info['cluster_counts'].items(), 
                                         key=lambda x: int(x[0].split()[-1]) if x[0].split()[-1].isdigit() else 999)
                    
                    # Display clusters in columns
                    n_cols = 4
                    cluster_cols = st.columns(n_cols)
                    
                    for idx, (cluster_label, count) in enumerate(cluster_items):
                        col_idx = idx % n_cols
                        with cluster_cols[col_idx]:
                            cluster_color = cluster_info['cluster_color_map'].get(cluster_label, '#cccccc')
                            st.markdown(
                                f'<div style="display: flex; align-items: center; margin: 5px 0;">'
                                f'<div style="width: 20px; height: 20px; background-color: {cluster_color}; '
                                f'border-radius: 50%; border: 1px solid #ccc; margin-right: 8px;"></div>'
                                f'<span><strong>{cluster_label}</strong>: {count} nodes</span>'
                                f'</div>',
                                unsafe_allow_html=True
                            )
                
                # Cluster node lists - detailed breakdown
                # Make "Nodes by Cluster" section collapsible
                with st.expander("📋 Nodes by Cluster", expanded=False):
                    if cluster_info.get('cluster_nodes'):
                        # Sort clusters for display
                        sorted_clusters = sorted(cluster_info['cluster_nodes'].items(),
                                               key=lambda x: int(x[0].split()[-1]) if x[0].split()[-1].isdigit() else 999)
                        
                        # Create tabs for each cluster
                        cluster_tabs = st.tabs([f"{label} ({len(nodes)} nodes)" for label, nodes in sorted_clusters])
                        
                        for tab_idx, (cluster_label, nodes) in enumerate(sorted_clusters):
                            with cluster_tabs[tab_idx]:
                                # Group nodes by paper for better organization
                                nodes_by_paper_in_cluster = {}
                                for node_info in nodes:
                                    paper = node_info['paper']
                                    if paper not in nodes_by_paper_in_cluster:
                                        nodes_by_paper_in_cluster[paper] = []
                                    nodes_by_paper_in_cluster[paper].append(node_info['name'])
                                
                                st.markdown(f"**Total Nodes:** {len(nodes)}")
                                st.markdown("---")
                                
                                # Display nodes grouped by paper
                                st.markdown("**Nodes grouped by paper:**")
                                for paper, node_names in sorted(nodes_by_paper_in_cluster.items()):
                                    st.markdown(f"**📄 {paper}** ({len(node_names)} nodes):")
                                    for node_name in sorted(node_names):
                                        st.markdown(f"• {node_name}")
                                    st.markdown("")  # Add spacing between papers
                                
                                # Also show flat list option
                                st.markdown("---")
                                st.markdown("**All nodes in this cluster (alphabetical):**")
                                all_node_names = sorted([node['name'] for node in nodes])
                                # Display in columns for better readability
                                n_cols_display = 2
                                name_cols = st.columns(n_cols_display)
                                items_per_col = (len(all_node_names) + n_cols_display - 1) // n_cols_display
                                
                                for col_idx in range(n_cols_display):
                                    with name_cols[col_idx]:
                                        start_idx = col_idx * items_per_col
                                        end_idx = min((col_idx + 1) * items_per_col, len(all_node_names))
                                        for node_name in all_node_names[start_idx:end_idx]:
                                            st.markdown(f"• {node_name}")
            
            # Export HTML button
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown("#### 🎨 2D Network Visualization with Clustering")
                st.caption("Node fill colors = papers. Node borders = semantic clusters. Node shapes = researchers (R1=dot, R2=square, R3=triangle, etc.). Labels appear outside nodes. Positioned using t-SNE for better cluster separation.")
            with col2:
                st.download_button(
                    label="💾 Export HTML",
                    data=html_content,
                    file_name="2d_embedding_visualization.html",
                    mime="text/html",
                    help="Download the visualization as an HTML file to view in your browser"
                )
            
            # Display the visualization
            components.html(html_content, height=plot_height + 50, scrolling=False)
            
            # Track visible nodes for statistics (with safety check)
            visible_node_count = sum(len(nodes_by_paper[pid]['indices']) 
                                   for pid in selected_paper_ids 
                                   if pid in nodes_by_paper)
            
            # Count visible edges (with safety check)
            visible_node_names = set()
            for paper_id in selected_paper_ids:
                if paper_id in nodes_by_paper:
                    visible_node_names.update(nodes_by_paper[paper_id]['names'])
            
            edge_count = 0
            if show_edges:
                for edge in edges:
                    if (edge.get('source') in visible_node_names and 
                        edge.get('target') in visible_node_names):
                        edge_count += 1
            
            # Skip the rest of the old Plotly code
            return_early = True
            if return_early:
                # Show statistics
                st.markdown("---")
                col1, col2, col3, col4, col5 = st.columns(5)
                with col1:
                    st.metric("Visible Nodes", visible_node_count, delta=f"{len(nodes_data) - visible_node_count} hidden" if visible_node_count < len(nodes_data) else None)
                with col2:
                    st.metric("Visible Edges", edge_count)
                with col3:
                    st.metric("Papers Shown", len(selected_paper_ids), delta=f"{len(nodes_by_paper) - len(selected_paper_ids)} hidden" if len(selected_paper_ids) < len(nodes_by_paper) else None)
                with col4:
                    st.metric("Variance Explained", f"{embedding_data['pca_explained_variance']:.1%}")
                with col5:
                    st.metric("Node Size", node_size)
                return



