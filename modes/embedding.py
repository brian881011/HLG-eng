"""
Render Embedding Mode
"""

import streamlit as st
import json
import numpy as np
import streamlit.components.v1 as components
from sklearn.decomposition import PCA
from llm_parser import LLMParser
from visualizations import generate_2d_networkx_visualization, generate_3d_multilevel_visualization, find_similar_nodes_in_embedding_space
from utils import generate_paper_color, get_default_llm_model, hsl_to_hex

def render_embedding_mode():
    """Render the embedding visualization mode."""
    
    st.header("🌐 Embedding Mode - Multi-Researcher Visualization")
    st.markdown("Generate embeddings of Level 1, Level 2, and Level 3 nodes from multiple researchers and visualize their semantic relationships with clustering. Each researcher's nodes are colored the same.")
    
    tab1, tab2, tab3 = st.tabs(["📁 Load JSON & Generate Embeddings", "🎨 2D Visualization", "🌐 3D Multi-Level Visualization"])
    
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
                # Separate nodes by level
                nodes_data_l1 = []  # Level 1 nodes
                nodes_data_l2 = []  # Level 2 nodes
                nodes_data_l3 = []  # Level 3 nodes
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
                            level1_nodes = hlg_data.get('Level1', [])
                            level2_nodes = hlg_data.get('Level2', [])
                            level3_nodes = hlg_data.get('Level3', [])
                            
                            # Collect Level 1 nodes
                            for node_name in level1_nodes:
                                nodes_data_l1.append({
                                    'node_name': node_name,
                                    'paper_id': full_paper_id,
                                    'paper_name': paper_name,
                                    'paper_color': color_hex,
                                    'researcher_id': researcher_id,
                                    'researcher_color': researcher_color,
                                    'level': 1
                                })
                            
                            # Collect Level 2 nodes
                            for node_name in level2_nodes:
                                nodes_data_l2.append({
                                    'node_name': node_name,
                                    'paper_id': full_paper_id,
                                    'paper_name': paper_name,
                                    'paper_color': color_hex,
                                    'researcher_id': researcher_id,
                                    'researcher_color': researcher_color,
                                    'level': 2
                                })
                            
                            # Collect Level 3 nodes
                            for node_name in level3_nodes:
                                nodes_data_l3.append({
                                    'node_name': node_name,
                                    'paper_id': full_paper_id,
                                    'paper_name': paper_name,
                                    'paper_color': color_hex,
                                    'researcher_id': researcher_id,
                                    'researcher_color': researcher_color,
                                    'level': 3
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
                        
                        level1_nodes = json_content.get('Level1', [])
                        level2_nodes = json_content.get('Level2', [])
                        level3_nodes = json_content.get('Level3', [])
                        
                        # Collect Level 1 nodes
                        for node_name in level1_nodes:
                            nodes_data_l1.append({
                                'node_name': node_name,
                                'paper_id': full_paper_id,
                                'paper_name': paper_name,
                                'paper_color': researcher_color,
                                'researcher_id': researcher_id,
                                'researcher_color': researcher_color,
                                'level': 1
                            })
                        
                        # Collect Level 2 nodes
                        for node_name in level2_nodes:
                            nodes_data_l2.append({
                                'node_name': node_name,
                                'paper_id': full_paper_id,
                                'paper_name': paper_name,
                                'paper_color': researcher_color,
                                'researcher_id': researcher_id,
                                'researcher_color': researcher_color,
                                'level': 2
                            })
                        
                        # Collect Level 3 nodes
                        for node_name in level3_nodes:
                            nodes_data_l3.append({
                                'node_name': node_name,
                                'paper_id': full_paper_id,
                                'paper_name': paper_name,
                                'paper_color': researcher_color,
                                'researcher_id': researcher_id,
                                'researcher_color': researcher_color,
                                'level': 3
                            })
                
                total_nodes = len(nodes_data_l1) + len(nodes_data_l2) + len(nodes_data_l3)
                if total_nodes == 0:
                    st.warning("⚠️ No nodes found in the uploaded JSON files. Make sure the papers have been analyzed.")
                else:
                    # Count nodes by researcher and level
                    researcher_counts = {}
                    level_counts = {'Level 1': len(nodes_data_l1), 'Level 2': len(nodes_data_l2), 'Level 3': len(nodes_data_l3)}
                    
                    for node in nodes_data_l1 + nodes_data_l2 + nodes_data_l3:
                        researcher_id = node['researcher_id']
                        if researcher_id not in researcher_counts:
                            researcher_counts[researcher_id] = {'L1': 0, 'L2': 0, 'L3': 0}
                        level_key = f"L{node['level']}"
                        researcher_counts[researcher_id][level_key] = researcher_counts[researcher_id].get(level_key, 0) + 1
                    
                    st.success(f"✅ Successfully loaded {len(uploaded_jsons)} researcher file(s)")
                    st.info(f"📊 Found {len(nodes_data_l1)} Level 1, {len(nodes_data_l2)} Level 2, and {len(nodes_data_l3)} Level 3 nodes from {len(uploaded_jsons)} researcher(s)")
                    
                    # Show node breakdown by researcher and level
                    with st.expander("📋 Node Breakdown by Researcher"):
                        for researcher_id in sorted(researcher_counts.keys()):
                            counts = researcher_counts[researcher_id]
                            total_researcher = counts['L1'] + counts['L2'] + counts['L3']
                            # Get color - check both custom name and default ID
                            color = researcher_colors.get(researcher_id, '#4A90E2')
                            st.markdown(
                                f'<div style="display: flex; align-items: center; margin: 5px 0;">'
                                f'<div style="width: 20px; height: 20px; background-color: {color}; '
                                f'border-radius: 50%; border: 1px solid #ccc; margin-right: 8px;"></div>'
                                f'<span><strong>{researcher_id}</strong>: {counts["L1"]} L1, {counts["L2"]} L2, {counts["L3"]} L3 (Total: {total_researcher})</span>'
                                f'</div>',
                                unsafe_allow_html=True
                            )
                        
                        # Generate embeddings button
                        if st.button("🚀 Generate Embeddings for All Levels"):
                            with st.spinner("Generating embeddings for all levels..."):
                                try:
                                    # Initialize parser for embeddings
                                    parser = LLMParser(model=st.session_state.get('model', get_default_llm_model()))
                                    
                                    # Process each level separately
                                    level_data = {
                                        1: {'nodes': nodes_data_l1, 'name': 'Level 1'},
                                        2: {'nodes': nodes_data_l2, 'name': 'Level 2'},
                                        3: {'nodes': nodes_data_l3, 'name': 'Level 3'}
                                    }
                                    
                                    embeddings_by_level = {}
                                    pca_variance_by_level = {}
                                    
                                    for level, data in level_data.items():
                                        nodes = data['nodes']
                                        if len(nodes) == 0:
                                            continue
                                        
                                        st.write(f"📊 Processing {data['name']} ({len(nodes)} nodes)...")
                                        
                                        # Extract node names
                                        node_names = [node['node_name'] for node in nodes]
                                        
                                        # Generate embeddings using SciBERT
                                        embeddings = parser.generate_embeddings(
                                            texts=node_names,
                                            model="scibert"
                                        )
                                        
                                        # Convert to numpy array
                                        embeddings_array = np.array(embeddings)
                                        
                                        # Store original embeddings before PCA for similarity search
                                        embeddings_original = embeddings_array.tolist()
                                        
                                        # Apply PCA to reduce to 3D
                                        if embeddings_array.shape[1] > 3:
                                            pca = PCA(n_components=3)
                                            embeddings_3d = pca.fit_transform(embeddings_array)
                                            
                                            # Show explained variance
                                            explained_variance = sum(pca.explained_variance_ratio_)
                                            pca_variance_by_level[level] = explained_variance
                                            st.info(f"📊 {data['name']} PCA: {explained_variance:.1%} of variance explained")
                                        else:
                                            embeddings_3d = embeddings_array
                                            pca_variance_by_level[level] = 1.0
                                        
                                        # Store both original and 3D embeddings
                                        embeddings_by_level[level] = {
                                            'original': embeddings_original,
                                            '3d': embeddings_3d.tolist()
                                        }
                                    
                                    # Extract edges for each level (L1→L1, L2→L2, L3→L3) AND cross-level edges
                                    edges_by_level = {1: [], 2: [], 3: []}
                                    cross_level_edges = []  # Store cross-level edges separately
                                    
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
                                                level1_nodes = set(hlg_data.get('Level1', []))
                                                level2_nodes = set(hlg_data.get('Level2', []))
                                                level3_nodes = set(hlg_data.get('Level3', []))
                                                
                                                for rel in relations:
                                                    source = rel.get('source')
                                                    target = rel.get('target')
                                                    
                                                    # Determine source and target levels
                                                    source_level = None
                                                    target_level = None
                                                    
                                                    if source in level1_nodes:
                                                        source_level = 1
                                                    elif source in level2_nodes:
                                                        source_level = 2
                                                    elif source in level3_nodes:
                                                        source_level = 3
                                                    
                                                    if target in level1_nodes:
                                                        target_level = 1
                                                    elif target in level2_nodes:
                                                        target_level = 2
                                                    elif target in level3_nodes:
                                                        target_level = 3
                                                    
                                                    # Same-level edges
                                                    if source_level and target_level and source_level == target_level:
                                                        edges_by_level[source_level].append({
                                                            'source': source,
                                                            'target': target,
                                                            'source_paper': full_paper_id,
                                                            'target_paper': full_paper_id,
                                                            'relation': rel.get('relation', 'related-to'),
                                                            'confidence': rel.get('confidence', 5),
                                                            'source_level': source_level,
                                                            'target_level': target_level
                                                        })
                                                    # Cross-level edges
                                                    elif source_level and target_level and source_level != target_level:
                                                        cross_level_edges.append({
                                                            'source': source,
                                                            'target': target,
                                                            'source_paper': full_paper_id,
                                                            'target_paper': full_paper_id,
                                                            'relation': rel.get('relation', 'related-to'),
                                                            'confidence': rel.get('confidence', 5),
                                                            'source_level': source_level,
                                                            'target_level': target_level
                                                        })
                                            
                                            # Cross-paper relations within the same researcher
                                            cross_paper_relations = json_content.get('cross_paper_relations', [])
                                            for rel in cross_paper_relations:
                                                source = rel.get('source')
                                                target = rel.get('target')
                                                source_paper = rel.get('source_paper')
                                                target_paper = rel.get('target_paper')
                                                
                                                # Check which level both nodes belong to
                                                source_level = None
                                                target_level = None
                                                
                                                for paper in json_content["papers"]:
                                                    paper_hlg = paper.get('hlg_data', {})
                                                    if paper.get('id') == source_paper:
                                                        if source in paper_hlg.get('Level1', []):
                                                            source_level = 1
                                                        elif source in paper_hlg.get('Level2', []):
                                                            source_level = 2
                                                        elif source in paper_hlg.get('Level3', []):
                                                            source_level = 3
                                                    if paper.get('id') == target_paper:
                                                        if target in paper_hlg.get('Level1', []):
                                                            target_level = 1
                                                        elif target in paper_hlg.get('Level2', []):
                                                            target_level = 2
                                                        elif target in paper_hlg.get('Level3', []):
                                                            target_level = 3
                                                
                                                # Same-level edges
                                                if source_level and target_level and source_level == target_level:
                                                    edges_by_level[source_level].append({
                                                        'source': source,
                                                        'target': target,
                                                        'source_paper': f"{researcher_id}_{source_paper}",
                                                        'target_paper': f"{researcher_id}_{target_paper}",
                                                        'relation': rel.get('relation', 'related-to'),
                                                        'confidence': rel.get('confidence', 5),
                                                        'source_level': source_level,
                                                        'target_level': target_level
                                                    })
                                                # Cross-level edges
                                                elif source_level and target_level and source_level != target_level:
                                                    cross_level_edges.append({
                                                        'source': source,
                                                        'target': target,
                                                        'source_paper': f"{researcher_id}_{source_paper}",
                                                        'target_paper': f"{researcher_id}_{target_paper}",
                                                        'relation': rel.get('relation', 'related-to'),
                                                        'confidence': rel.get('confidence', 5),
                                                        'source_level': source_level,
                                                        'target_level': target_level
                                                    })
                                        else:
                                            # Single-paper JSON format
                                            full_paper_id = f"{researcher_id}_paper_{researcher_id}"
                                            relations = json_content.get('Relations', [])
                                            level1_nodes = set(json_content.get('Level1', []))
                                            level2_nodes = set(json_content.get('Level2', []))
                                            level3_nodes = set(json_content.get('Level3', []))
                                            
                                            for rel in relations:
                                                source = rel.get('source')
                                                target = rel.get('target')
                                                
                                                # Determine source and target levels
                                                source_level = None
                                                target_level = None
                                                
                                                if source in level1_nodes:
                                                    source_level = 1
                                                elif source in level2_nodes:
                                                    source_level = 2
                                                elif source in level3_nodes:
                                                    source_level = 3
                                                
                                                if target in level1_nodes:
                                                    target_level = 1
                                                elif target in level2_nodes:
                                                    target_level = 2
                                                elif target in level3_nodes:
                                                    target_level = 3
                                                
                                                # Same-level edges
                                                if source_level and target_level and source_level == target_level:
                                                    edges_by_level[source_level].append({
                                                        'source': source,
                                                        'target': target,
                                                        'source_paper': full_paper_id,
                                                        'target_paper': full_paper_id,
                                                        'relation': rel.get('relation', 'related-to'),
                                                        'confidence': rel.get('confidence', 5),
                                                        'source_level': source_level,
                                                        'target_level': target_level
                                                    })
                                                # Cross-level edges
                                                elif source_level and target_level and source_level != target_level:
                                                    cross_level_edges.append({
                                                        'source': source,
                                                        'target': target,
                                                        'source_paper': full_paper_id,
                                                        'target_paper': full_paper_id,
                                                        'relation': rel.get('relation', 'related-to'),
                                                        'confidence': rel.get('confidence', 5),
                                                        'source_level': source_level,
                                                        'target_level': target_level
                                                    })
                                    
                                    # Store in session state with all levels
                                    # Handle both old format (list) and new format (dict with original/3d)
                                    def get_embeddings_3d(level_emb):
                                        if isinstance(level_emb, dict):
                                            return level_emb.get('3d', [])
                                        return level_emb  # Old format
                                    
                                    def get_embeddings_original(level_emb):
                                        if isinstance(level_emb, dict):
                                            return level_emb.get('original', [])
                                        return level_emb  # Fallback to 3D if original not available
                                    
                                    st.session_state.embedding_data = {
                                        'level_1': {
                                            'nodes_data': nodes_data_l1,
                                            'embeddings_3d': get_embeddings_3d(embeddings_by_level.get(1, {})),
                                            'embeddings_original': get_embeddings_original(embeddings_by_level.get(1, {})),
                                            'edges': edges_by_level[1]
                                        },
                                        'level_2': {
                                            'nodes_data': nodes_data_l2,
                                            'embeddings_3d': get_embeddings_3d(embeddings_by_level.get(2, {})),
                                            'embeddings_original': get_embeddings_original(embeddings_by_level.get(2, {})),
                                            'edges': edges_by_level[2]
                                        },
                                        'level_3': {
                                            'nodes_data': nodes_data_l3,
                                            'embeddings_3d': get_embeddings_3d(embeddings_by_level.get(3, {})),
                                            'embeddings_original': get_embeddings_original(embeddings_by_level.get(3, {})),
                                            'edges': edges_by_level[3]
                                        },
                                        'cross_level_edges': cross_level_edges,
                                        'researcher_colors': researcher_colors,
                                        'all_papers': all_papers,
                                        'pca_explained_variance': pca_variance_by_level
                                    }
                                    
                                    total_edges = sum(len(edges_by_level[level]) for level in [1, 2, 3])
                                    st.success(f"✅ Generated embeddings for all levels!")
                                    st.info(f"📊 Found {len(edges_by_level[1])} L1→L1, {len(edges_by_level[2])} L2→L2, {len(edges_by_level[3])} L3→L3 relations (Total: {total_edges})")
                                    st.info(f"🔗 Found {len(cross_level_edges)} cross-level relations (L1↔L2, L2↔L3, L1↔L3)")
                                    st.info("💡 Go to the '2D Visualization' tab to see the interactive graphs, or '3D Multi-Level' tab for 3D view!")
                                    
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
        st.caption("Interactive network graphs showing semantic relationships and clustering for Level 1, Level 2, and Level 3 nodes")
        
        if not st.session_state.embedding_data:
            st.warning("⚠️ No embedding data available. Please load a JSON file and generate embeddings in the first tab.")
        else:
            embedding_data = st.session_state.embedding_data
            
            # Check if data is in new format (with levels) or old format (backward compatibility)
            if 'level_1' in embedding_data or 'level_2' in embedding_data or 'level_3' in embedding_data:
                # New format with separate levels
                levels_to_show = []
                if 'level_1' in embedding_data and len(embedding_data['level_1']['nodes_data']) > 0:
                    levels_to_show.append(('Level 1', 1, embedding_data['level_1']))
                if 'level_2' in embedding_data and len(embedding_data['level_2']['nodes_data']) > 0:
                    levels_to_show.append(('Level 2', 2, embedding_data['level_2']))
                if 'level_3' in embedding_data and len(embedding_data['level_3']['nodes_data']) > 0:
                    levels_to_show.append(('Level 3', 3, embedding_data['level_3']))
                
                if not levels_to_show:
                    st.warning("⚠️ No nodes found in any level. Please regenerate embeddings.")
                    return
                
                # Create tabs for each level
                level_tabs = st.tabs([f"📊 {level_name}" for level_name, _, _ in levels_to_show])
                
                researcher_colors = embedding_data.get('researcher_colors', {})
                all_papers = embedding_data.get('all_papers', {})
                pca_variance_by_level = embedding_data.get('pca_explained_variance', {})
                
                for tab_idx, (level_name, level_num, level_data) in enumerate(levels_to_show):
                    with level_tabs[tab_idx]:
                        _render_level_visualization(
                            level_name, level_num, level_data, 
                            researcher_colors, all_papers, 
                            pca_variance_by_level.get(level_num, 1.0)
                        )
            else:
                # Old format (backward compatibility - only Level 3)
                st.warning("⚠️ Old data format detected. Please regenerate embeddings to see all levels.")
                # Keep old visualization code for backward compatibility
                _render_old_visualization(embedding_data)
    
    # Tab 3: 3D Multi-Level Visualization
    with tab3:
        st.markdown("### 🌐 3D Multi-Level Visualization")
        st.caption("View all three levels together in 3D space with cross-level edges connecting nodes across levels")
        
        if not st.session_state.embedding_data:
            st.warning("⚠️ No embedding data available. Please load a JSON file and generate embeddings in the first tab.")
        else:
            embedding_data = st.session_state.embedding_data
            
            # Check if data is in new format (with levels)
            if 'level_1' in embedding_data or 'level_2' in embedding_data or 'level_3' in embedding_data:
                level_1_data = embedding_data.get('level_1', {})
                level_2_data = embedding_data.get('level_2', {})
                level_3_data = embedding_data.get('level_3', {})
                cross_level_edges = embedding_data.get('cross_level_edges', [])
                researcher_colors = embedding_data.get('researcher_colors', {})
                all_papers = embedding_data.get('all_papers', {})
                
                # Check if we have any nodes
                total_nodes = (len(level_1_data.get('nodes_data', [])) + 
                              len(level_2_data.get('nodes_data', [])) + 
                              len(level_3_data.get('nodes_data', [])))
                
                if total_nodes == 0:
                    st.warning("⚠️ No nodes found in any level. Please regenerate embeddings.")
                else:
                    # Display statistics
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Level 1 Nodes", len(level_1_data.get('nodes_data', [])))
                    with col2:
                        st.metric("Level 2 Nodes", len(level_2_data.get('nodes_data', [])))
                    with col3:
                        st.metric("Level 3 Nodes", len(level_3_data.get('nodes_data', [])))
                    with col4:
                        st.metric("Cross-Level Edges", len(cross_level_edges))
                    
                    st.markdown("---")
                    
                    # Visualization controls
                    st.markdown("#### 🎛️ Display Controls")
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        node_size = st.slider("Node Size", min_value=6, max_value=20, value=10, step=1, key="3d_node_size")
                    
                    with col2:
                        show_labels = st.checkbox("Show Node Names", value=False, key="3d_show_labels")
                    
                    with col3:
                        min_confidence = st.slider("Min Edge Confidence", min_value=1, max_value=10, value=5, step=1, key="3d_min_confidence")
                    
                    plot_height = st.slider("Plot Height", min_value=600, max_value=1200, value=900, step=50, key="3d_plot_height")
                    
                    # Generate 3D visualization
                    with st.spinner("🔄 Generating 3D multi-level visualization..."):
                        try:
                            html_3d = generate_3d_multilevel_visualization(
                                level_1_data=level_1_data,
                                level_2_data=level_2_data,
                                level_3_data=level_3_data,
                                cross_level_edges=cross_level_edges,
                                researcher_colors=researcher_colors,
                                all_papers=all_papers,
                                show_labels=show_labels,
                                node_size=node_size,
                                plot_height=plot_height,
                                min_confidence=min_confidence
                            )
                            
                            st.markdown("#### 🌐 3D Multi-Level Network Visualization")
                            st.caption("""
                            **Level Planes:**
                            - **Level 3 (Top, Blue)**: Problems & Challenges
                            - **Level 2 (Middle, Purple)**: Mathematical/Conceptual Frameworks  
                            - **Level 1 (Bottom, Gray)**: Techniques & Implementations
                            
                            **Edges:**
                            - Gray lines: Same-level connections (within each plane)
                            - Red lines: Cross-level connections (between planes)
                            
                            **Controls:** Left-click drag to rotate, Right-click drag to pan, Scroll to zoom
                            """)
                            
                            components.html(html_3d, height=plot_height + 50, scrolling=False)
                            
                            # Export button
                            st.download_button(
                                label="💾 Export 3D Visualization HTML",
                                data=html_3d,
                                file_name="3d_multilevel_embedding_visualization.html",
                                mime="text/html",
                                help="Download the 3D visualization as an HTML file"
                            )
                            
                        except Exception as e:
                            st.error(f"❌ Error generating 3D visualization: {str(e)}")
                            import traceback
                            with st.expander("🐛 Error Details"):
                                st.code(traceback.format_exc())
            else:
                st.warning("⚠️ Old data format detected. Please regenerate embeddings to see the 3D multi-level visualization.")


def _render_level_visualization(level_name, level_num, level_data, researcher_colors, all_papers, pca_variance):
    """Render visualization for a single level."""
    nodes_data = level_data['nodes_data']
    embeddings_3d = np.array(level_data['embeddings_3d'])
    edges = level_data['edges']
    
    if len(nodes_data) == 0:
        st.warning(f"⚠️ No {level_name} nodes found.")
        return
    
    if embeddings_3d.shape[0] != len(nodes_data):
        st.error(f"❌ Mismatch: {len(nodes_data)} nodes but {embeddings_3d.shape[0]} embeddings.")
        return
    
    # Get original embeddings for similarity search (fallback to 3D if not available)
    embeddings_original = level_data.get('embeddings_original', level_data.get('embeddings_3d', []))
    if not embeddings_original:
        embeddings_original = level_data.get('embeddings_3d', [])
    
    # Embedding space search section
    st.markdown(f"#### 🔍 Embedding Space Search")
    st.caption("Search for nodes semantically similar to your query in embedding space")
    
    search_col1, search_col2, search_col3 = st.columns([3, 1, 1])
    with search_col1:
        search_term = st.text_input(
            "Search term:",
            key=f"search_{level_num}",
            placeholder="e.g., 'machine learning', 'optimization', 'neural networks'",
            help="Enter a term to find semantically similar nodes"
        )
    
    with search_col2:
        similarity_threshold = st.slider(
            "Min Similarity",
            min_value=0.0,
            max_value=1.0,
            value=0.5,
            step=0.05,
            key=f"similarity_threshold_{level_num}",
            help="Minimum cosine similarity (0-1)"
        )
    
    with search_col3:
        top_k = st.number_input(
            "Top K",
            min_value=5,
            max_value=100,
            value=20,
            step=5,
            key=f"top_k_{level_num}",
            help="Maximum number of results"
        )
    
    similar_node_indices = None
    search_results = []
    
    if search_term and search_term.strip():
        if st.button(f"🔍 Search in {level_name}", key=f"search_button_{level_num}"):
            with st.spinner(f"Searching for nodes similar to '{search_term}'..."):
                try:
                    # Initialize parser for embeddings
                    parser = LLMParser(model=st.session_state.get('model', get_default_llm_model()))
                    
                    # Find similar nodes
                    search_results = find_similar_nodes_in_embedding_space(
                        search_term=search_term,
                        nodes_data=nodes_data,
                        embeddings_original=embeddings_original,
                        parser=parser,
                        similarity_threshold=similarity_threshold,
                        top_k=top_k
                    )
                    
                    if search_results:
                        similar_node_indices = {idx for idx, _, _ in search_results}
                        st.success(f"✅ Found {len(search_results)} similar nodes!")
                        
                        # Display results
                        with st.expander(f"📋 Search Results ({len(search_results)} nodes)", expanded=True):
                            for rank, (idx, node_name, similarity) in enumerate(search_results, 1):
                                st.markdown(f"**{rank}.** {node_name} (similarity: {similarity:.3f})")
                    else:
                        st.info("ℹ️ No nodes found above the similarity threshold. Try lowering the threshold or using a different search term.")
                        
                except Exception as e:
                    st.error(f"❌ Error during search: {str(e)}")
                    import traceback
                    with st.expander("🐛 Error Details"):
                        st.code(traceback.format_exc())
    
    st.markdown("---")
    
    # Group nodes by researcher and paper
    nodes_by_researcher = {}
    nodes_by_paper = {}
    for i, node in enumerate(nodes_data):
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
        
        # Group by paper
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
        nodes_by_paper[paper_id]['colors'].append(researcher_color)
    
    # Visualization controls
    st.markdown(f"#### 🎛️ {level_name} Display Controls")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        node_size = st.slider("Node Size", min_value=6, max_value=20, value=10, step=1, key=f"node_size_{level_num}")
    
    with col2:
        show_labels = st.checkbox("Show Node Names", value=False, key=f"show_labels_{level_num}")
    
    with col3:
        show_cluster_labels = st.checkbox("Show Cluster Labels", value=False, key=f"show_cluster_labels_{level_num}")
    
    with col4:
        show_edges = st.checkbox("Show Edges", value=True, key=f"show_edges_{level_num}")
    
    with col5:
        min_confidence = st.slider("Min Edge Confidence", min_value=1, max_value=10, value=5, step=1, key=f"min_confidence_{level_num}")
    
    plot_height = st.slider("Plot Height", min_value=600, max_value=1200, value=900, step=50, key=f"plot_height_{level_num}")
    
    # Filter by researchers/papers
    researcher_ids = sorted(nodes_by_researcher.keys())
    selected_researchers = st.multiselect(
        "👥 Select Researchers (leave empty to show all)",
        options=researcher_ids,
        default=researcher_ids,
        key=f"researchers_{level_num}"
    )
    
    paper_names = [nodes_by_paper[pid]['paper_name'] for pid in nodes_by_paper.keys()]
    selected_papers = st.multiselect(
        "📄 Select Papers (optional)",
        options=paper_names,
        default=[],
        key=f"papers_{level_num}"
    )
    
    # Filter nodes
    if not selected_researchers and not selected_papers:
        selected_paper_ids = set(nodes_by_paper.keys())
    else:
        selected_paper_ids = set()
        if selected_researchers:
            for pid, data in nodes_by_paper.items():
                if data.get('researcher_id') in selected_researchers:
                    selected_paper_ids.add(pid)
        else:
            selected_paper_ids = set(nodes_by_paper.keys())
        
        if selected_papers:
            paper_filtered = {pid for pid, data in nodes_by_paper.items() 
                             if data['paper_name'] in selected_papers}
            selected_paper_ids = selected_paper_ids & paper_filtered
    
    selected_paper_ids = {pid for pid in selected_paper_ids if pid in nodes_by_paper}
    
    if not selected_paper_ids:
        st.warning("⚠️ No valid papers selected.")
        return
    
    # Generate visualization
    with st.spinner(f"🔄 Clustering {level_name} nodes and generating visualization..."):
        html_content, cluster_info = generate_2d_networkx_visualization(
            nodes_data, embeddings_3d, edges, nodes_by_paper, 
            selected_paper_ids, show_labels, node_size, plot_height, min_confidence, show_cluster_labels,
            similar_node_indices=similar_node_indices  # Pass search results for highlighting
        )
    
    # Show search results info if available
    if similar_node_indices and len(similar_node_indices) > 0:
        st.info(f"🔍 **{len(similar_node_indices)} nodes highlighted** from search results (gold border, larger size)")
    
    # Display researcher legend
    if nodes_by_researcher:
        st.markdown("#### 👥 Researchers (Node Shapes)")
        researcher_shapes = ['dot', 'square', 'triangle', 'triangleDown', 'diamond', 'star', 'hexagon']
        researcher_cols = st.columns(min(len(nodes_by_researcher), 4))
        for idx, (researcher_id, data) in enumerate(sorted(nodes_by_researcher.items())):
            col_idx = idx % 4
            with researcher_cols[col_idx]:
                color = data['researcher_color']
                count = len(data['indices'])
                shape = researcher_shapes[idx % len(researcher_shapes)]
                shape_icon = {"dot": "●", "square": "■", "triangle": "▲", "triangleDown": "▼", 
                             "diamond": "◆", "star": "★", "hexagon": "⬡"}.get(shape, "●")
                st.markdown(
                    f'<div style="display: flex; align-items: center; margin: 5px 0;">'
                    f'<div style="width: 24px; height: 24px; display: flex; align-items: center; justify-content: center; '
                    f'font-size: 18px; color: {color}; margin-right: 8px;">{shape_icon}</div>'
                    f'<span><strong>{researcher_id}</strong>: {count} nodes</span>'
                    f'</div>',
                    unsafe_allow_html=True
                )
    
    # Display cluster information
    if cluster_info:
        st.markdown("#### 📊 Cluster Information")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.info(f"🔵 **{cluster_info['n_clusters']} Clusters** detected")
        with col2:
            st.caption(f"Method: {cluster_info['method']}")
        with col3:
            if cluster_info['silhouette_score']:
                st.caption(f"Quality Score: {cluster_info['silhouette_score']:.2f}")
        
        # Cluster legend
        if cluster_info.get('cluster_counts'):
            st.markdown("##### 🎨 Cluster Legend")
            cluster_items = sorted(cluster_info['cluster_counts'].items(), 
                                 key=lambda x: int(x[0].split()[-1]) if x[0].split()[-1].isdigit() else 999)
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
    
    # Display visualization
    st.markdown(f"#### 🎨 {level_name} Network Visualization with Clustering")
    st.caption("Node fill colors = papers. Node borders = semantic clusters. Node shapes = researchers.")
    
    components.html(html_content, height=plot_height + 50, scrolling=False)
    
    # Statistics
    visible_node_count = sum(len(nodes_by_paper[pid]['indices']) for pid in selected_paper_ids if pid in nodes_by_paper)
    visible_node_names = set()
    for paper_id in selected_paper_ids:
        if paper_id in nodes_by_paper:
            visible_node_names.update(nodes_by_paper[paper_id]['names'])
    
    edge_count = sum(1 for edge in edges 
                    if edge.get('source') in visible_node_names and edge.get('target') in visible_node_names)
    
    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Visible Nodes", visible_node_count)
    with col2:
        st.metric("Visible Edges", edge_count)
    with col3:
        st.metric("Papers Shown", len(selected_paper_ids))
    with col4:
        st.metric("Variance Explained", f"{pca_variance:.1%}")


def _render_old_visualization(embedding_data):
    """Render visualization for old data format (backward compatibility)."""
    st.info("💡 This is the old data format. Please regenerate embeddings to see all levels (L1, L2, L3).")



