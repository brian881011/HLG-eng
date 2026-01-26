"""
Visualization functions for embedding mode.
"""

import json
import colorsys
import numpy as np
import networkx as nx
from pyvis.network import Network
from sklearn.cluster import KMeans
from sklearn.manifold import TSNE
from sklearn.metrics import silhouette_score
from sklearn.metrics.pairwise import cosine_similarity
from scipy.spatial.distance import cdist

def find_similar_nodes_in_embedding_space(search_term, nodes_data, embeddings_original, parser, similarity_threshold=0.5, top_k=20):
    """
    Find nodes similar to a search term in embedding space.
    
    Args:
        search_term: Text to search for
        nodes_data: List of node dictionaries
        embeddings_original: Original high-dimensional embeddings for similarity calculation
        parser: LLMParser instance for generating embeddings
        similarity_threshold: Minimum cosine similarity (0-1)
        top_k: Maximum number of results to return
        
    Returns:
        List of tuples: (node_index, node_name, similarity_score)
    """
    if not search_term or not search_term.strip():
        return []
    
    try:
        # Generate embedding for search term
        search_embedding = parser.generate_embeddings([search_term], model="scibert")
        if not search_embedding or len(search_embedding) == 0:
            return []
        
        search_vector = np.array(search_embedding[0])
        
        # Calculate cosine similarity with all node embeddings
        similarities = []
        for i, node_embedding in enumerate(embeddings_original):
            if i >= len(embeddings_original):
                break
            node_vector = np.array(node_embedding)
            # Calculate cosine similarity
            dot_product = np.dot(search_vector, node_vector)
            norm_product = np.linalg.norm(search_vector) * np.linalg.norm(node_vector)
            if norm_product > 0:
                similarity = dot_product / norm_product
                if similarity >= similarity_threshold:
                    similarities.append((i, nodes_data[i]['node_name'], float(similarity)))
        
        # Sort by similarity (descending) and return top_k
        similarities.sort(key=lambda x: x[2], reverse=True)
        return similarities[:top_k]
    except Exception as e:
        print(f"Error in find_similar_nodes_in_embedding_space: {str(e)}")
        return []


def generate_2d_networkx_visualization(nodes_data, embeddings_3d, edges, nodes_by_paper, selected_paper_ids, 
                                        show_labels, node_size, plot_height, min_confidence=5, show_cluster_labels=False,
                                        similar_node_indices=None):
    """Generate 2D NetworkX-based visualization using PyVis with clustering.
    
    Args:
        similar_node_indices: Set of node indices to highlight (from embedding search)
    """
    
    # Filter to visible nodes only
    visible_indices = []
    visible_node_mapping = {}  # Map original index to visible index
    for i, node in enumerate(nodes_data):
        if node['paper_id'] in selected_paper_ids:
            visible_indices.append(i)
            visible_node_mapping[i] = len(visible_indices) - 1
    
    if not visible_indices:
        return "<html><body>No nodes to visualize</body></html>", {'n_clusters': 0, 'method': 'None', 'silhouette_score': None, 'cluster_colors': []}
    
    # Get embeddings for visible nodes
    visible_embeddings = embeddings_3d[visible_indices]
    
    # Step 1: Cluster using K-Means with optimal K (using silhouette score)
    n_nodes = len(visible_embeddings)
    
    best_clusters = None
    best_score = -1
    best_method = None
    
    # K-means with optimal K selection (using silhouette score)
    if n_nodes >= 4:  # Need at least 4 points for meaningful clustering
        max_k = min(int(np.sqrt(n_nodes)) + 2, n_nodes // 2, 10)  # Reasonable upper bound
        max_k = max(2, max_k)  # At least 2 clusters
        
        for k in range(2, max_k + 1):
            try:
                kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
                kmeans_labels = kmeans.fit_predict(visible_embeddings)
                score = silhouette_score(visible_embeddings, kmeans_labels)
                
                if score > best_score:
                    best_score = score
                    best_clusters = kmeans_labels
                    best_method = f"KMeans (k={k})"
            except:
                continue
    
    # Fallback: If no good clusters found, use 2 clusters
    if best_clusters is None or len(set(best_clusters)) < 2:
        kmeans = KMeans(n_clusters=min(2, n_nodes), random_state=42, n_init=10)
        best_clusters = kmeans.fit_predict(visible_embeddings)
        best_method = "KMeans (k=2, fallback)"
    
    # Define cluster information before t-SNE (needed for initialization)
    unique_clusters = sorted(set(best_clusters))
    valid_clusters = unique_clusters  # K-Means doesn't produce noise points (-1)
    n_clusters = len(valid_clusters)
    
    # Step 2: Reduce to 2D using t-SNE with cluster-aware initialization
    if visible_embeddings.shape[1] > 2:
        # Use t-SNE with better parameters for cluster preservation
        perplexity = min(30, max(5, n_nodes - 1))
        # Increase iterations and use cluster-based initialization for better cluster separation
        # Initialize with cluster centers to help t-SNE preserve cluster structure
        if n_clusters > 1 and n_nodes > n_clusters:
            # Calculate cluster centers in original space
            cluster_centers = []
            for cluster_id in valid_clusters:
                cluster_mask = best_clusters == cluster_id
                cluster_embeddings = visible_embeddings[cluster_mask]
                center = np.mean(cluster_embeddings, axis=0)
                cluster_centers.append(center)
            cluster_centers = np.array(cluster_centers)
            
            # Reduce cluster centers to 2D using PCA for initialization
            from sklearn.decomposition import PCA as PCAReducer
            pca_init = PCAReducer(n_components=2)
            centers_2d = pca_init.fit_transform(cluster_centers)
            
            # Initialize each node near its cluster center
            init_positions = np.zeros((n_nodes, 2))
            np.random.seed(42)  # For reproducibility
            for idx, cluster_id in enumerate(best_clusters):
                cluster_idx = valid_clusters.index(cluster_id)
                # Start near cluster center with small random offset
                offset = np.random.normal(0, 0.1, 2)
                init_positions[idx] = centers_2d[cluster_idx] + offset
        else:
            init_positions = 'pca'
        
        tsne = TSNE(n_components=2, random_state=42, perplexity=perplexity, 
                   init=init_positions, learning_rate='auto', n_iter=2000,
                   early_exaggeration=12.0, min_grad_norm=1e-7)
        embeddings_2d = tsne.fit_transform(visible_embeddings)
    else:
        embeddings_2d = visible_embeddings[:, :2]
    
    # Generate distinct colors for clusters
    # Use hue range 0.55 to 1.0 (cyan to red spectrum) to avoid conflicts with researchers
    cluster_colors = {}
    
    # Generate colors for clusters
    if n_clusters > 0:
        for idx, cluster_id in enumerate(valid_clusters):
            # Map to hue range 0.55-1.0 (cyan to red) to separate from researchers (0.0-0.45)
            if n_clusters > 1:
                hue = 0.55 + (idx / max(n_clusters - 1, 1)) * 0.45
            else:
                hue = 0.775  # Middle of cluster range for single cluster
            rgb = colorsys.hsv_to_rgb(hue, 0.8, 0.95)  # Increased saturation and brightness for better visibility
            cluster_colors[cluster_id] = f"#{int(rgb[0]*255):02x}{int(rgb[1]*255):02x}{int(rgb[2]*255):02x}"
    else:
        # Fallback: if no clusters, assign a default color
        if len(unique_clusters) > 0:
            for cluster_id in unique_clusters:
                cluster_colors[cluster_id] = "#FF6B6B"  # Default red color
    
    # Default color for edge cases (K-Means shouldn't produce -1, but keep for safety)
    noise_color = "#cccccc"
    
    # Create NetworkX graph
    G = nx.Graph()
    
    # Add nodes with positions and cluster assignments
    node_positions = {}
    node_attributes = {}
    
    # Create mapping from cluster_id to display index
    cluster_id_to_index = {}
    for display_idx, cluster_id in enumerate(valid_clusters):
        cluster_id_to_index[cluster_id] = display_idx + 1
    
    # Create mapping from researcher_id to node shape
    # Collect all unique researcher IDs from visible nodes
    unique_researchers = set()
    for orig_idx in visible_indices:
        node = nodes_data[orig_idx]
        researcher_id = node.get('researcher_id', 'Unknown')
        if researcher_id and researcher_id != 'Unknown':
            unique_researchers.add(researcher_id)
    
    # Map researchers to shapes with external labels: R1=dot, R2=square, R3=triangle, R4=triangleDown, R5=diamond, R6=star, etc.
    # Using shapes with external labels (dot, square, triangle, etc.) so text appears outside nodes
    researcher_shapes = ['dot', 'square', 'triangle', 'triangleDown', 'diamond', 'star', 'hexagon']
    researcher_to_shape = {}
    sorted_researchers = sorted(unique_researchers)  # Sort to ensure consistent mapping (R1, R2, R3...)
    for idx, researcher_id in enumerate(sorted_researchers):
        shape_idx = idx % len(researcher_shapes)  # Cycle through shapes if more than 7 researchers
        researcher_to_shape[researcher_id] = researcher_shapes[shape_idx]
    
    # Create a set of node names for similar nodes for quick lookup
    similar_node_names = set()
    if similar_node_indices:
        for idx in similar_node_indices:
            if idx < len(nodes_data):
                similar_node_names.add(nodes_data[idx]['node_name'])
    
    for idx, orig_idx in enumerate(visible_indices):
        node = nodes_data[orig_idx]
        node_name = node['node_name']
        cluster_id = int(best_clusters[idx])
        
        x, y = float(embeddings_2d[idx, 0]), float(embeddings_2d[idx, 1])
        
        # Check if this node is in similar nodes (from search)
        is_similar = node_name in similar_node_names
        
        # Use cluster color (K-Means doesn't produce -1, but keep check for safety)
        if cluster_id == -1:
            cluster_color = noise_color
            cluster_label = "Unassigned"
        else:
            cluster_color = cluster_colors.get(cluster_id, noise_color)
            cluster_display_idx = cluster_id_to_index.get(cluster_id, cluster_id)
            cluster_label = f"Cluster {cluster_display_idx}"
        
        # Override cluster color for similar nodes (highlight in gold)
        if is_similar:
            cluster_color = "#FFD700"  # Gold for highlighted nodes
        
        G.add_node(node_name)
        node_positions[node_name] = (x, y)
        node_attributes[node_name] = {
            'paper': node['paper_name'],
            'paper_color': node.get('paper_color', node.get('researcher_color', '#4A90E2')),
            'researcher_id': node.get('researcher_id', 'Unknown'),
            'researcher_color': node.get('researcher_color', '#4A90E2'),
            'cluster_color': cluster_color,
            'cluster_id': cluster_id,
            'cluster_label': cluster_label,
            'paper_id': node['paper_id']
        }
    
    # Add edges
    visible_node_names = {node['node_name'] for node in nodes_data if node['paper_id'] in selected_paper_ids}
    
    # First, add cluster-based edges to pull nodes in the same cluster together
    # Group nodes by cluster
    nodes_by_cluster = {}
    for idx, orig_idx in enumerate(visible_indices):
        node = nodes_data[orig_idx]
        node_name = node['node_name']
        cluster_id = int(best_clusters[idx])
        if cluster_id not in nodes_by_cluster:
            nodes_by_cluster[cluster_id] = []
        nodes_by_cluster[cluster_id].append(node_name)
    
    # Add invisible edges between all nodes in the same cluster (with strong spring force)
    # This will pull cluster members together in the force-directed layout
    cluster_edge_count = 0
    for cluster_id, cluster_nodes in nodes_by_cluster.items():
        if len(cluster_nodes) > 1:
            # Create a connected subgraph within each cluster
            # Use a minimum spanning tree approach to avoid too many edges
            # For small clusters, connect all nodes; for larger clusters, use a more sparse structure
            if len(cluster_nodes) <= 10:
                # Small cluster: connect all nodes to each other (complete graph)
                for i, node1 in enumerate(cluster_nodes):
                    for node2 in cluster_nodes[i+1:]:
                        if node1 in node_positions and node2 in node_positions:
                            G.add_edge(node1, node2, 
                                      is_cluster_edge=True,
                                      is_cross_paper=False,
                                      relation='same-cluster',
                                      confidence=10)  # High confidence for cluster edges
                            cluster_edge_count += 1
            else:
                # Larger cluster: create a more connected structure
                # Connect each node to its 3-5 nearest neighbors in the cluster
                cluster_positions = {n: node_positions[n] for n in cluster_nodes if n in node_positions}
                if len(cluster_positions) > 1:
                    cluster_node_list = list(cluster_positions.keys())
                    cluster_pos_array = np.array([cluster_positions[n] for n in cluster_node_list])
                    distances = cdist(cluster_pos_array, cluster_pos_array)
                    np.fill_diagonal(distances, np.inf)  # Ignore self-distances
                    
                    # Connect each node to its k nearest neighbors (k=min(5, cluster_size-1))
                    k = min(5, len(cluster_node_list) - 1)
                    for i, node1 in enumerate(cluster_node_list):
                        nearest_indices = np.argsort(distances[i])[:k]
                        for j in nearest_indices:
                            node2 = cluster_node_list[j]
                            if node1 in node_positions and node2 in node_positions:
                                G.add_edge(node1, node2,
                                          is_cluster_edge=True,
                                          is_cross_paper=False,
                                          relation='same-cluster',
                                          confidence=10)
                                cluster_edge_count += 1
    
    # Now add the original semantic edges
    for edge in edges:
        source = edge.get('source')
        target = edge.get('target')
        confidence = edge.get('confidence', 5)
        
        # Filter by confidence
        if confidence < min_confidence:
            continue
        
        if source in visible_node_names and target in visible_node_names:
            if source in node_positions and target in node_positions:
                # Skip if edge already exists (from cluster edges)
                if not G.has_edge(source, target):
                    source_paper = edge.get('source_paper', '')
                    target_paper = edge.get('target_paper', '')
                    is_cross_paper = source_paper != target_paper
                    
                    G.add_edge(source, target, 
                              is_cluster_edge=False,
                              is_cross_paper=is_cross_paper,
                              relation=edge.get('relation', 'related-to'),
                              confidence=confidence)
    
    # Create PyVis network
    net = Network(
        height=f"{plot_height}px",
        width="100%",
        directed=False,
        notebook=False,
        bgcolor="#ffffff",
        font_color="black"
    )
    
    # Configure physics - disabled since we're using fixed positions from t-SNE
    # This prevents the graph from constantly moving
    net.set_options("""
    {
      "physics": {
        "enabled": false
      },
      "nodes": {
        "font": {
          "size": 13,
          "face": "Arial"
        },
        "borderWidth": 4,
        "shape": "dot",
        "scaling": {
          "min": 15,
          "max": 35
        },
        "margin": 8,
        "labelHighlightBold": true
      },
      "edges": {
        "width": 1.5,
        "smooth": {
          "type": "continuous",
          "roundness": 0.5
        },
        "arrows": {
          "to": {
            "enabled": false
          }
        },
        "color": {
          "opacity": 0.4
        }
      },
      "interaction": {
        "dragNodes": true,
        "dragView": true,
        "zoomView": true,
        "hover": true,
        "tooltipDelay": 200
      }
    }
    """)
    
    # Add nodes with fixed positions (scaled for better visualization)
    # Scale positions to fit in a reasonable range
    if node_positions:
        all_x = [pos[0] for pos in node_positions.values()]
        all_y = [pos[1] for pos in node_positions.values()]
        x_min, x_max = min(all_x), max(all_x)
        y_min, y_max = min(all_y), max(all_y)
        x_range = x_max - x_min if x_max != x_min else 1
        y_range = y_max - y_min if y_max != y_min else 1
        
        # Scale to larger range to spread nodes apart and prevent label overlap
        # Increased from 500 to 800 to create more spacing between nodes
        scale = 800 / max(x_range, y_range) if max(x_range, y_range) > 0 else 1
        
        for node_name, (x, y) in node_positions.items():
            attrs = node_attributes[node_name]
            # Scale and center positions
            scaled_x = (x - (x_min + x_max) / 2) * scale
            scaled_y = (y - (y_min + y_max) / 2) * scale
            
            # Check if this node is similar (from search)
            is_similar_node = node_name in similar_node_names
            
            # Truncate long labels for readability
            display_label = ""
            if show_cluster_labels:
                # Show cluster label instead of node name
                display_label = attrs['cluster_label']
            elif show_labels:
                if len(node_name) > 25:
                    display_label = node_name[:22] + "..."
                else:
                    display_label = node_name
            
            # Adjust node size (slightly larger, labels are outside nodes)
            # Make similar nodes larger for visibility
            size_multiplier = 1.5 if is_similar_node else 1.0
            adjusted_size = max(6, min(node_size * 0.7 * size_multiplier, 25))
            
            # Fill color = paper, Border color = cluster
            # Ensure cluster_color exists and is valid
            cluster_color = attrs.get('cluster_color', '#000000')
            if not cluster_color or (cluster_color == '#cccccc' and attrs.get('cluster_id') != -1):
                # Fallback: use a default color if cluster color is missing
                cluster_color = '#FF6B6B'
            
            # Get paper color (prefer paper_color, fallback to researcher_color)
            paper_color = attrs.get('paper_color', attrs.get('researcher_color', '#4A90E2'))
            
            # Get researcher shape (dot for R1, square for R2, triangle for R3, etc.)
            # All shapes have external labels so text appears outside nodes
            researcher_id = attrs.get('researcher_id', 'Unknown')
            node_shape = researcher_to_shape.get(researcher_id, 'dot')  # Default to dot if not found
            
            # Adjust size based on shape to normalize visual appearance
            # Different shapes render at different visual sizes even with same size parameter
            shape_size_multipliers = {
                'dot': 1.0,         # Base size (external label)
                'square': 1.1,     # Squares appear slightly smaller
                'triangle': 1.15,   # Triangles appear smaller
                'triangleDown': 1.15,
                'diamond': 1.1,     # Diamonds appear smaller
                'star': 1.2,        # Stars appear smaller
                'hexagon': 1.1,     # Hexagons appear smaller
            }
            size_multiplier = shape_size_multipliers.get(node_shape, 1.0)
            shape_adjusted_size = adjusted_size * size_multiplier
            
            # PyVis requires color as a dictionary with background and border keys
            # For similar nodes, make border thicker and more prominent
            border_width = 6 if is_similar_node else 4
            
            node_color = {
                "background": paper_color,  # Fill color shows paper
                "border": cluster_color  # Border color shows cluster (or gold for similar nodes)
            }
            
            # Build node parameters - conditionally include label
            # Format tooltip with newline characters for proper line breaks
            title_text = (
                f"{node_name}\n"
                f"Researcher: {researcher_id}\n"
                f"Paper: {attrs['paper']}\n"
                f"Cluster: {attrs['cluster_label']}\n"
                # f"Shape: {node_shape}"
            )
            
            node_params = {
                "color": node_color,  # Pass as dictionary with background and border
                "shape": node_shape,  # Shape represents researcher (R1=dot, R2=square, R3=triangle, etc.)
                "title": title_text,  # Tooltip with newline characters for line breaks
                "x": scaled_x,
                "y": scaled_y,
                "size": shape_adjusted_size,  # Size adjusted for shape to normalize visual appearance
                "physics": False,  # Disable physics on individual nodes (physics disabled globally anyway)
                "borderWidth": border_width  # Thicker border for similar nodes, normal for others
            }
            
            # Only add label parameter if we want to show it
            # When label is not provided or is empty, PyVis may default to showing node ID
            # So we explicitly set it only when we want to show it
            if display_label:
                node_params["label"] = display_label
            # If display_label is empty, don't add label parameter - this should hide it
            # But PyVis might still show node ID, so we'll set it to empty string with a space to hide it
            else:
                node_params["label"] = " "  # Single space to hide label but prevent node ID from showing
            
            net.add_node(node_name, **node_params)
    
    # Add edges with cluster-aware visibility
    for source, target, data in G.edges(data=True):
        is_cluster_edge = data.get('is_cluster_edge', False)
        is_cross_paper = data.get('is_cross_paper', False)
        confidence = data.get('confidence', 5)
        
        # Cluster edges: nearly invisible but functional for physics (pull nodes together)
        if is_cluster_edge:
            # Make cluster edges very light - they're just for physics to pull nodes together
            edge_color = {"color": "#e0e0e0", "highlight": "#cccccc", "opacity": 0.08}
            edge_width = 0.5
            # Use shorter spring length for cluster edges to pull nodes closer
            spring_length = 50
        elif is_cross_paper:
            # Cross-paper edges: more visible
            edge_color = {"color": "#ff6666", "highlight": "#ff0000", "opacity": 0.5}
            edge_width = 2.5
            spring_length = 200
        else:
            # Regular edges: moderate visibility
            edge_color = {"color": "#aaaaaa", "highlight": "#888888", "opacity": 0.35}
            edge_width = 1.5
            spring_length = 150
        
        net.add_edge(
            source,
            target,
            color=edge_color,
            width=edge_width,
            length=spring_length,  # Shorter length for cluster edges pulls them together
            title=f"{data.get('relation', 'related-to')} (confidence: {confidence}/10)",
            hidden=False  # Keep visible (but very light) so they participate in physics
        )
    
    # Generate HTML
    # Physics is disabled globally, so no need for JavaScript to disable it
    html_content = net.generate_html()
    
    # Count nodes per cluster for statistics and build node lists
    cluster_counts = {}
    cluster_nodes = {}  # Map cluster_label -> list of node names
    
    for node_name, attrs in node_attributes.items():
        cluster_label = attrs['cluster_label']
        cluster_counts[cluster_label] = cluster_counts.get(cluster_label, 0) + 1
        
        if cluster_label not in cluster_nodes:
            cluster_nodes[cluster_label] = []
        cluster_nodes[cluster_label].append({
            'name': node_name,
            'paper': attrs['paper'],
            'researcher_id': attrs.get('researcher_id', 'Unknown'),
            'researcher_color': attrs.get('researcher_color', '#4A90E2')
        })
    
    # Return HTML and cluster info
    cluster_info = {
        'n_clusters': n_clusters + (1 if -1 in best_clusters else 0),  # Include noise as a "cluster" for display
        'method': best_method,
        'silhouette_score': float(best_score) if best_score > -1 else None,
        'cluster_colors': list(cluster_colors.values()),
        'cluster_counts': cluster_counts,
        'cluster_color_map': {attrs['cluster_label']: attrs['cluster_color'] 
                             for attrs in node_attributes.values()},
        'cluster_nodes': cluster_nodes,  # Add node lists per cluster
        'embeddings_2d': embeddings_2d.tolist()  # Return 2D embeddings for 3D visualization
    }
    
    return html_content, cluster_info

def generate_3d_multilevel_visualization(level_1_data, level_2_data, level_3_data, 
                                         cross_level_edges, researcher_colors, all_papers,
                                         show_labels=True, node_size=10, plot_height=900, min_confidence=5):
    """
    Generate 3D visualization with three 2D planes (one per level) and cross-level edges.
    
    Args:
        level_1_data: Dict with 'nodes_data', 'embeddings_3d', 'edges', 'embeddings_2d' (optional)
        level_2_data: Dict with 'nodes_data', 'embeddings_3d', 'edges', 'embeddings_2d' (optional)
        level_3_data: Dict with 'nodes_data', 'embeddings_3d', 'edges', 'embeddings_2d' (optional)
        cross_level_edges: List of cross-level edge dicts
        researcher_colors: Dict mapping researcher_id to color
        all_papers: Dict of paper information
        show_labels: Whether to show node labels
        node_size: Size of nodes
        plot_height: Height of visualization
        min_confidence: Minimum confidence for edges
        
    Returns:
        HTML content string
    """
    import json
    
    # Z coordinates for each level plane
    Z_LEVEL_1 = -1.0
    Z_LEVEL_2 = 0.0
    Z_LEVEL_3 = 1.0
    
    # Collect embeddings from all levels to create a unified projection
    # CRITICAL: All levels must use the SAME projection to ensure parallel planes
    all_embeddings = []
    level_node_counts = []  # Track node count per level for splitting
    using_original_embeddings = True  # Track if we're using original or falling back to 3D
    
    for level_data, level_name in [(level_1_data, 'Level 1'), (level_2_data, 'Level 2'), (level_3_data, 'Level 3')]:
        if level_data and len(level_data.get('nodes_data', [])) > 0:
            # Try to get original embeddings first (high-dimensional) - preferred
            embeddings_original = level_data.get('embeddings_original', [])
            
            # Check if embeddings_original is actually available and not empty
            if not embeddings_original or (isinstance(embeddings_original, list) and len(embeddings_original) == 0):
                # Fallback to 3D embeddings if original not available
                # NOTE: Even with 3D embeddings, we'll re-project them together to ensure parallel planes
                embeddings_original = level_data.get('embeddings_3d', [])
                using_original_embeddings = False
            
            embeddings_array = np.array(embeddings_original)
            if len(embeddings_array) > 0:
                # Verify embeddings match node count
                node_count = len(level_data.get('nodes_data', []))
                if len(embeddings_array) != node_count:
                    print(f"[3D VIS] Warning: {level_name} has {node_count} nodes but {len(embeddings_array)} embeddings")
                
                all_embeddings.append(embeddings_array)
                level_node_counts.append(len(embeddings_array))
            else:
                level_node_counts.append(0)
        else:
            level_node_counts.append(0)
    
    # Create unified 2D projection if we have embeddings
    unified_2d_embeddings = None
    global_scale = 1.0
    global_x_center = 0.0
    global_y_center = 0.0
    
    if len(all_embeddings) > 0:
        # Concatenate all embeddings (original if available, otherwise 3D)
        # CRITICAL: Project ALL levels together to ensure same coordinate system
        combined_embeddings = np.vstack(all_embeddings)
        
        if len(combined_embeddings) > 0:
            # Use PCA for consistent orientation across all levels
            # CRITICAL: Project ALL levels together with ONE PCA transformation
            # This ensures all planes are parallel (same coordinate system)
            from sklearn.decomposition import PCA
            
            print(f"[3D VIS] Creating unified 2D projection from {combined_embeddings.shape[0]} embeddings (dim={combined_embeddings.shape[1]})")
            if not using_original_embeddings:
                print(f"[3D VIS] Warning: Using 3D embeddings (original not available). Planes will be parallel but may lose some information.")
            
            if combined_embeddings.shape[1] >= 2:
                # Use PCA to reduce directly to 2D with consistent orientation
                # CRITICAL: All levels must use the SAME PCA transformation to be parallel
                # Even if we're using 3D embeddings, re-projecting them together ensures parallel planes
                pca = PCA(n_components=2, random_state=42)
                unified_2d_embeddings = pca.fit_transform(combined_embeddings)
                print(f"[3D VIS] PCA explained variance: {sum(pca.explained_variance_ratio_):.2%}")
            else:
                unified_2d_embeddings = combined_embeddings[:, :2] if combined_embeddings.shape[1] >= 2 else np.zeros((len(combined_embeddings), 2))
            
            # Calculate global scaling and centering for all levels
            # CRITICAL: All levels must use the SAME scaling and centering
            if len(unified_2d_embeddings) > 0:
                x_coords = unified_2d_embeddings[:, 0]
                y_coords = unified_2d_embeddings[:, 1]
                x_range = float(np.max(x_coords) - np.min(x_coords) if len(x_coords) > 1 else 1)
                y_range = float(np.max(y_coords) - np.min(y_coords) if len(y_coords) > 1 else 1)
                
                # Scale to fit in [-2, 2] range
                global_scale = float(2.0 / max(x_range, y_range, 0.1))
                global_x_center = float((np.max(x_coords) + np.min(x_coords)) / 2 if len(x_coords) > 0 else 0)
                global_y_center = float((np.max(y_coords) + np.min(y_coords)) / 2 if len(y_coords) > 0 else 0)
                
                print(f"[3D VIS] Global scale: {global_scale:.3f}, center: ({global_x_center:.3f}, {global_y_center:.3f})")
    
    # Split unified embeddings back by level
    def get_level_2d_embeddings(level_idx):
        """Get 2D embeddings for a specific level from the unified projection."""
        if unified_2d_embeddings is None or level_node_counts[level_idx] == 0:
            return np.array([])
        
        # Calculate start and end indices
        start_idx = sum(level_node_counts[:level_idx])
        end_idx = start_idx + level_node_counts[level_idx]
        
        return unified_2d_embeddings[start_idx:end_idx]
    
    # Prepare nodes for each level
    def prepare_level_nodes(level_data, z_coord, level_name, level_idx):
        """Prepare node data for a level using unified coordinate system."""
        if not level_data or len(level_data['nodes_data']) == 0:
            return [], {}
        
        # Get 2D embeddings from unified projection
        embeddings_2d = get_level_2d_embeddings(level_idx)
        
        # Verify embeddings count matches node count
        node_count = len(level_data['nodes_data'])
        if len(embeddings_2d) != node_count:
            print(f"[3D VIS] Warning: {level_name} - {node_count} nodes but {len(embeddings_2d)} embeddings")
        
        nodes_js = []
        node_name_to_3d = {}  # Map node_name -> (x, y, z, index)
        
        for i, node in enumerate(level_data['nodes_data']):
            if i < len(embeddings_2d):
                x_2d = float(embeddings_2d[i, 0])
                y_2d = float(embeddings_2d[i, 1])
                
                # Apply global scaling and centering - convert to native Python float
                # CRITICAL: All levels use the SAME global_scale, global_x_center, global_y_center
                # This ensures all planes are parallel (same coordinate system)
                x = float((x_2d - global_x_center) * global_scale)
                y = float((y_2d - global_y_center) * global_scale)
                z = float(z_coord)  # Only Z coordinate differs between levels
            else:
                # Fallback if embedding missing
                x = y = 0.0
                z = float(z_coord)
            
            node_name = node['node_name']
            researcher_id = node.get('researcher_id', 'Unknown')
            researcher_color = researcher_colors.get(researcher_id, '#4A90E2')
            paper_color = node.get('paper_color', researcher_color)
            
            nodes_js.append({
                'name': node_name,
                'x': x,
                'y': y,
                'z': z,
                'color': paper_color,
                'researcher_color': researcher_color,
                'researcher_id': researcher_id,
                'paper': node.get('paper_name', 'Unknown'),
                'level': level_name
            })
            
            node_name_to_3d[node_name] = (x, y, z, len(nodes_js) - 1)
        
        return nodes_js, node_name_to_3d
    
    # Prepare nodes for all levels (using unified coordinate system)
    l1_nodes, l1_node_map = prepare_level_nodes(level_1_data, Z_LEVEL_1, 'Level 1', 0)
    l2_nodes, l2_node_map = prepare_level_nodes(level_2_data, Z_LEVEL_2, 'Level 2', 1)
    l3_nodes, l3_node_map = prepare_level_nodes(level_3_data, Z_LEVEL_3, 'Level 3', 2)
    
    all_nodes = l1_nodes + l2_nodes + l3_nodes
    all_node_map = {**l1_node_map, **l2_node_map, **l3_node_map}
    
    # Prepare edges
    same_level_edges = []
    for level_data, level_name in [(level_1_data, 'Level 1'), (level_2_data, 'Level 2'), (level_3_data, 'Level 3')]:
        if level_data and level_data.get('edges'):
            for edge in level_data['edges']:
                if edge.get('confidence', 5) >= min_confidence:
                    source = edge.get('source')
                    target = edge.get('target')
                    if source in all_node_map and target in all_node_map:
                        same_level_edges.append({
                            'source': source,
                            'target': target,
                            'isCrossLevel': False,
                            'level': level_name,
                            'confidence': int(edge.get('confidence', 5))
                        })
    
    # Prepare cross-level edges
    cross_level_edges_js = []
    for edge in cross_level_edges:
        if edge.get('confidence', 5) >= min_confidence:
            source = edge.get('source')
            target = edge.get('target')
            if source in all_node_map and target in all_node_map:
                cross_level_edges_js.append({
                    'source': source,
                    'target': target,
                    'isCrossLevel': True,
                    'sourceLevel': f"Level {edge.get('source_level')}",
                    'targetLevel': f"Level {edge.get('target_level')}",
                    'confidence': int(edge.get('confidence', 5)),
                    'relation': edge.get('relation', 'related-to')
                })
    
    # Calculate camera position - convert to native Python floats
    if all_nodes:
        all_x = [n['x'] for n in all_nodes]
        all_y = [n['y'] for n in all_nodes]
        all_z = [n['z'] for n in all_nodes]
        center_x = float((max(all_x) + min(all_x)) / 2 if all_x else 0)
        center_y = float((max(all_y) + min(all_y)) / 2 if all_y else 0)
        center_z = float((max(all_z) + min(all_z)) / 2 if all_z else 0)
        scale_3d = float(max(max(all_x) - min(all_x) if all_x else 1,
                      max(all_y) - min(all_y) if all_y else 1,
                      max(all_z) - min(all_z) if all_z else 1) * 1.5)
    else:
        center_x = center_y = center_z = 0.0
        scale_3d = 10.0
    
    # Generate HTML with Three.js
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>3D Multi-Level Embedding Visualization</title>
        <style>
            body {{
                margin: 0;
                padding: 0;
                overflow: hidden;
                font-family: Arial, sans-serif;
            }}
            #container {{
                width: 100%;
                height: {plot_height}px;
            }}
            #info {{
                position: absolute;
                top: 10px;
                left: 10px;
                background: rgba(255, 255, 255, 0.95);
                padding: 15px;
                border-radius: 8px;
                font-size: 12px;
                z-index: 100;
                box-shadow: 0 2px 8px rgba(0,0,0,0.2);
            }}
            #legend {{
                position: absolute;
                top: 10px;
                right: 10px;
                background: rgba(255, 255, 255, 0.95);
                padding: 15px;
                border-radius: 8px;
                font-size: 12px;
                z-index: 100;
                max-width: 250px;
                box-shadow: 0 2px 8px rgba(0,0,0,0.2);
            }}
            .legend-item {{
                margin: 8px 0;
                display: flex;
                align-items: center;
            }}
            .legend-color {{
                width: 20px;
                height: 20px;
                border-radius: 50%;
                margin-right: 10px;
                border: 2px solid #ccc;
            }}
            .level-plane {{
                width: 20px;
                height: 20px;
                margin-right: 10px;
                border: 2px solid #333;
                background: rgba(200, 200, 200, 0.3);
            }}
        </style>
    </head>
    <body>
        <div id="container"></div>
        <div id="info">
            <div><strong>🎮 Controls:</strong></div>
            <div>🖱️ Left Click + Drag: Rotate</div>
            <div>🖱️ Right Click + Drag: Pan</div>
            <div>🖱️ Scroll: Zoom</div>
            <div>🖱️ Hover: See node info</div>
            <div style="margin-top: 10px;"><strong>📊 Levels:</strong></div>
            <div>• Level 3 (Top): Problems & Challenges</div>
            <div>• Level 2 (Middle): Frameworks</div>
            <div>• Level 1 (Bottom): Techniques</div>
        </div>
        <div id="legend">
            <div><strong>📚 Levels:</strong></div>
            <div class="legend-item">
                <div class="level-plane" style="background: rgba(74, 144, 226, 0.3); border-color: #4A90E2;"></div>
                <span>Level 3 (z={Z_LEVEL_3})</span>
            </div>
            <div class="legend-item">
                <div class="level-plane" style="background: rgba(155, 89, 182, 0.3); border-color: #9B59B6;"></div>
                <span>Level 2 (z={Z_LEVEL_2})</span>
            </div>
            <div class="legend-item">
                <div class="level-plane" style="background: rgba(155, 155, 155, 0.3); border-color: #9B9B9B;"></div>
                <span>Level 1 (z={Z_LEVEL_1})</span>
            </div>
            <div style="margin-top: 15px;"><strong>🔗 Edges:</strong></div>
            <div class="legend-item">
                <div style="width: 30px; height: 2px; background: #999; margin-right: 10px;"></div>
                <span>Same-level</span>
            </div>
            <div class="legend-item">
                <div style="width: 30px; height: 3px; background: #ff6666; margin-right: 10px;"></div>
                <span>Cross-level</span>
            </div>
        </div>
        
        <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
        <script>
            // Simple OrbitControls implementation
            function SimpleOrbitControls(camera, domElement) {{
                this.object = camera;
                this.domElement = domElement;
                this.enableDamping = true;
                this.dampingFactor = 0.05;
                this.minDistance = 0;
                this.maxDistance = Infinity;
                
                let isMouseDown = false;
                let isRightMouseDown = false;
                let mouseX = 0, mouseY = 0;
                let spherical = new THREE.Spherical();
                let panOffset = new THREE.Vector3();
                
                spherical.setFromVector3(camera.position.sub(panOffset));
                
                const onMouseDown = (e) => {{
                    if (e.button === 0) {{
                        isMouseDown = true;
                    }} else if (e.button === 2) {{
                        isRightMouseDown = true;
                    }}
                    mouseX = e.clientX;
                    mouseY = e.clientY;
                }};
                
                const onMouseUp = () => {{ 
                    isMouseDown = false;
                    isRightMouseDown = false;
                }};
                
                const onMouseMove = (e) => {{
                    if (isMouseDown) {{
                        const deltaX = e.clientX - mouseX;
                        const deltaY = e.clientY - mouseY;
                        spherical.theta -= deltaX * 0.01;
                        spherical.phi += deltaY * 0.01;
                        spherical.phi = Math.max(0.1, Math.min(Math.PI - 0.1, spherical.phi));
                        camera.position.setFromSpherical(spherical).add(panOffset);
                        camera.lookAt(panOffset);
                    }} else if (isRightMouseDown) {{
                        const deltaX = e.clientX - mouseX;
                        const deltaY = e.clientY - mouseY;
                        const panSpeed = 0.01;
                        const right = new THREE.Vector3();
                        const up = new THREE.Vector3();
                        camera.getWorldDirection(right);
                        right.cross(camera.up).normalize();
                        up.copy(camera.up).normalize();
                        panOffset.add(right.multiplyScalar(-deltaX * panSpeed));
                        panOffset.add(up.multiplyScalar(deltaY * panSpeed));
                        camera.position.setFromSpherical(spherical).add(panOffset);
                        camera.lookAt(panOffset);
                    }}
                    mouseX = e.clientX;
                    mouseY = e.clientY;
                }};
                
                const onWheel = (e) => {{
                    e.preventDefault();
                    spherical.radius += e.deltaY * 0.01;
                    spherical.radius = Math.max(this.minDistance, Math.min(this.maxDistance, spherical.radius));
                    camera.position.setFromSpherical(spherical).add(panOffset);
                    camera.lookAt(panOffset);
                }};
                
                domElement.addEventListener('mousedown', onMouseDown);
                domElement.addEventListener('mouseup', onMouseUp);
                domElement.addEventListener('mousemove', onMouseMove);
                domElement.addEventListener('wheel', onWheel);
                domElement.addEventListener('contextmenu', (e) => e.preventDefault());
                
                this.update = function() {{
                    if (this.enableDamping) {{
                        // Damping would go here
                    }}
                }};
            }}
            
            // Data
            const nodes = {json.dumps(all_nodes)};
            const sameLevelEdges = {json.dumps(same_level_edges)};
            const crossLevelEdges = {json.dumps(cross_level_edges_js)};
            const nodeSize = {node_size};
            const showLabels = {str(show_labels).lower()};
            const centerX = {center_x};
            const centerY = {center_y};
            const centerZ = {center_z};
            const scale3d = {scale_3d};
            
            // Scene setup
            const scene = new THREE.Scene();
            scene.background = new THREE.Color(0xf5f5f5);
            
            // Camera
            const container = document.getElementById('container');
            const aspect = container.clientWidth / {plot_height};
            const camera = new THREE.PerspectiveCamera(75, aspect || 1, 0.1, 10000);
            const cameraDistance = Math.max(scale3d * 2, 10);
            camera.position.set(
                centerX + cameraDistance * 0.7,
                centerY + cameraDistance * 0.7,
                centerZ + cameraDistance * 0.7
            );
            camera.lookAt(centerX, centerY, centerZ);
            
            // Renderer
            const renderer = new THREE.WebGLRenderer({{ antialias: true }});
            renderer.setSize(container.clientWidth, {plot_height});
            renderer.setPixelRatio(window.devicePixelRatio);
            container.appendChild(renderer.domElement);
            
            // Controls
            const controls = new SimpleOrbitControls(camera, renderer.domElement);
            controls.minDistance = scale3d * 0.5;
            controls.maxDistance = scale3d * 5;
            
            // Lighting
            const ambientLight = new THREE.AmbientLight(0xffffff, 0.7);
            scene.add(ambientLight);
            const directionalLight1 = new THREE.DirectionalLight(0xffffff, 0.8);
            directionalLight1.position.set(1, 1, 1);
            scene.add(directionalLight1);
            const directionalLight2 = new THREE.DirectionalLight(0xffffff, 0.5);
            directionalLight2.position.set(-1, -1, -1);
            scene.add(directionalLight2);
            
            // Create level planes (semi-transparent surfaces)
            // Calculate plane size based on node distribution
            let planeSize = Math.max(scale3d * 1.5, 5);
            
            // Create horizontal planes by directly defining vertices in XY plane
            // Z coordinate is set to 0 in vertices, then positioned using mesh.position
            function createHorizontalPlane(size, color, emissiveColor) {{
                const geometry = new THREE.BufferGeometry();
                const halfSize = size / 2;
                const vertices = new Float32Array([
                    -halfSize, -halfSize, 0,
                    halfSize, -halfSize, 0,
                    halfSize, halfSize, 0,
                    -halfSize, halfSize, 0
                ]);
                const indices = new Uint16Array([
                    0, 1, 2,
                    0, 2, 3
                ]);
                geometry.setAttribute('position', new THREE.BufferAttribute(vertices, 3));
                geometry.setIndex(new THREE.BufferAttribute(indices, 1));
                geometry.computeVertexNormals();
                
                const material = new THREE.MeshPhongMaterial({{
                    color: color,
                    transparent: true,
                    opacity: 0.15,
                    side: THREE.DoubleSide,
                    emissive: emissiveColor,
                    emissiveIntensity: 0.1
                }});
                
                return new THREE.Mesh(geometry, material);
            }}
            
            // Level 3 plane (Top, Blue) - Problems & Challenges at z=1.0
            const planeL3 = createHorizontalPlane(planeSize, 0x4A90E2, 0x1a3a70);
            planeL3.position.set(centerX, centerY, {Z_LEVEL_3});
            scene.add(planeL3);
            
            // Level 2 plane (Middle, Purple) - Mathematical/Conceptual Frameworks at z=0.0
            const planeL2 = createHorizontalPlane(planeSize, 0x9B59B6, 0x3d1f4a);
            planeL2.position.set(centerX, centerY, {Z_LEVEL_2});
            scene.add(planeL2);
            
            // Level 1 plane (Bottom, Gray) - Techniques & Implementations at z=-1.0
            const planeL1 = createHorizontalPlane(planeSize, 0x9B9B9B, 0x3d3d3d);
            planeL1.position.set(centerX, centerY, {Z_LEVEL_1});
            scene.add(planeL1);
            
            // Add plane borders for better visibility
            const borderMaterial = new THREE.LineBasicMaterial({{
                color: 0x666666,
                transparent: true,
                opacity: 0.4
            }});
            
            function createPlaneBorder(z, color) {{
                const borderSize = planeSize * 0.95;
                const borderGeometry = new THREE.BufferGeometry();
                const borderVertices = new Float32Array([
                    -borderSize/2, -borderSize/2, z,
                    borderSize/2, -borderSize/2, z,
                    borderSize/2, borderSize/2, z,
                    -borderSize/2, borderSize/2, z,
                    -borderSize/2, -borderSize/2, z // Close the loop
                ]);
                borderGeometry.setAttribute('position', new THREE.BufferAttribute(borderVertices, 3));
                const borderLine = new THREE.Line(borderGeometry, borderMaterial);
                scene.add(borderLine);
            }}
            
            createPlaneBorder({Z_LEVEL_3}, 0x4A90E2);
            createPlaneBorder({Z_LEVEL_2}, 0x9B59B6);
            createPlaneBorder({Z_LEVEL_1}, 0x9B9B9B);
            
            // Create nodes
            const nodeMap = {{}};
            const nodeMeshes = [];
            
            nodes.forEach((node) => {{
                const sphereRadius = Math.max(nodeSize * 0.005, 0.03);
                const geometry = new THREE.SphereGeometry(sphereRadius, 16, 16);
                const color = new THREE.Color(node.color);
                const material = new THREE.MeshPhongMaterial({{
                    color: color,
                    shininess: 50
                }});
                const sphere = new THREE.Mesh(geometry, material);
                sphere.position.set(node.x, node.y, node.z);
                sphere.userData = {{
                    name: node.name,
                    paper: node.paper,
                    researcher: node.researcher_id,
                    level: node.level
                }};
                scene.add(sphere);
                nodeMeshes.push(sphere);
                nodeMap[node.name] = sphere;
                
                // Add label if enabled
                if (showLabels) {{
                    const canvas = document.createElement('canvas');
                    const context = canvas.getContext('2d');
                    canvas.width = 256;
                    canvas.height = 64;
                    context.fillStyle = 'rgba(0, 0, 0, 0.8)';
                    context.fillRect(0, 0, canvas.width, canvas.height);
                    context.fillStyle = 'white';
                    context.font = '24px Arial';
                    context.textAlign = 'center';
                    context.textBaseline = 'middle';
                    const label = node.name.length > 20 ? node.name.substring(0, 20) + '...' : node.name;
                    context.fillText(label, canvas.width / 2, canvas.height / 2);
                    
                    const texture = new THREE.CanvasTexture(canvas);
                    const spriteMaterial = new THREE.SpriteMaterial({{ map: texture }});
                    const sprite = new THREE.Sprite(spriteMaterial);
                    sprite.position.set(node.x, node.y + nodeSize * 0.15, node.z);
                    sprite.scale.set(2, 0.5, 1);
                    scene.add(sprite);
                }}
            }});
            
            // Create edges
            const edgeGeometry = new THREE.BufferGeometry();
            const edgePositions = [];
            const edgeColors = [];
            
            // Same-level edges (gray, thinner)
            sameLevelEdges.forEach(edge => {{
                const sourceNode = nodeMap[edge.source];
                const targetNode = nodeMap[edge.target];
                if (sourceNode && targetNode) {{
                    edgePositions.push(
                        sourceNode.position.x, sourceNode.position.y, sourceNode.position.z,
                        targetNode.position.x, targetNode.position.y, targetNode.position.z
                    );
                    const color = new THREE.Color(0x999999);
                    edgeColors.push(color.r, color.g, color.b);
                    edgeColors.push(color.r, color.g, color.b);
                }}
            }});
            
            // Cross-level edges (red, thicker)
            crossLevelEdges.forEach(edge => {{
                const sourceNode = nodeMap[edge.source];
                const targetNode = nodeMap[edge.target];
                if (sourceNode && targetNode) {{
                    edgePositions.push(
                        sourceNode.position.x, sourceNode.position.y, sourceNode.position.z,
                        targetNode.position.x, targetNode.position.y, targetNode.position.z
                    );
                    const color = new THREE.Color(0xff6666);
                    edgeColors.push(color.r, color.g, color.b);
                    edgeColors.push(color.r, color.g, color.b);
                }}
            }});
            
            if (edgePositions.length > 0) {{
                edgeGeometry.setAttribute('position', new THREE.Float32BufferAttribute(edgePositions, 3));
                edgeGeometry.setAttribute('color', new THREE.Float32BufferAttribute(edgeColors, 3));
                const edgeMaterial = new THREE.LineBasicMaterial({{
                    vertexColors: true,
                    transparent: true,
                    opacity: 0.6,
                    linewidth: 2
                }});
                const edgeLines = new THREE.LineSegments(edgeGeometry, edgeMaterial);
                scene.add(edgeLines);
            }}
            
            // Create tooltip element
            const tooltip = document.createElement('div');
            tooltip.style.position = 'absolute';
            tooltip.style.background = 'rgba(0, 0, 0, 0.85)';
            tooltip.style.color = 'white';
            tooltip.style.padding = '8px 12px';
            tooltip.style.borderRadius = '4px';
            tooltip.style.fontSize = '12px';
            tooltip.style.pointerEvents = 'none';
            tooltip.style.display = 'none';
            tooltip.style.zIndex = '1000';
            tooltip.style.maxWidth = '300px';
            tooltip.style.lineHeight = '1.4';
            tooltip.style.boxShadow = '0 2px 8px rgba(0,0,0,0.3)';
            document.body.appendChild(tooltip);
            
            // Raycaster for hover
            const raycaster = new THREE.Raycaster();
            const mouse = new THREE.Vector2();
            let hoveredObject = null;
            
            function onMouseMove(event) {{
                const rect = renderer.domElement.getBoundingClientRect();
                mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
                mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
                
                raycaster.setFromCamera(mouse, camera);
                const intersects = raycaster.intersectObjects(nodeMeshes);
                
                if (intersects.length > 0) {{
                    if (hoveredObject !== intersects[0].object) {{
                        if (hoveredObject) {{
                            hoveredObject.material.emissive.setHex(0x000000);
                        }}
                        hoveredObject = intersects[0].object;
                        hoveredObject.material.emissive.setHex(0x444444);
                        document.body.style.cursor = 'pointer';
                        
                        // Show tooltip
                        const nodeData = hoveredObject.userData;
                        tooltip.innerHTML = `
                            <div style="font-weight: bold; margin-bottom: 4px; color: #4A90E2;">${{nodeData.name}}</div>
                            <div style="margin: 2px 0;">Level: ${{nodeData.level}}</div>
                            <div style="margin: 2px 0;">Researcher: ${{nodeData.researcher}}</div>
                            <div style="margin: 2px 0;">Paper: ${{nodeData.paper}}</div>
                        `;
                        tooltip.style.display = 'block';
                        tooltip.style.left = (event.clientX + 10) + 'px';
                        tooltip.style.top = (event.clientY - 10) + 'px';
                    }} else {{
                        // Update tooltip position as mouse moves
                        tooltip.style.left = (event.clientX + 10) + 'px';
                        tooltip.style.top = (event.clientY - 10) + 'px';
                    }}
                }} else {{
                    if (hoveredObject) {{
                        hoveredObject.material.emissive.setHex(0x000000);
                        hoveredObject = null;
                    }}
                    tooltip.style.display = 'none';
                    document.body.style.cursor = 'default';
                }}
            }}
            
            container.addEventListener('mousemove', onMouseMove);
            
            // Handle window resize
            function handleResize() {{
                const width = container.clientWidth;
                const height = {plot_height};
                camera.aspect = width / height;
                camera.updateProjectionMatrix();
                renderer.setSize(width, height);
            }}
            window.addEventListener('resize', handleResize);
            
            // Animation loop
            function animate() {{
                requestAnimationFrame(animate);
                controls.update();
                renderer.render(scene, camera);
            }}
            animate();
        </script>
    </body>
    </html>
    """
    return html_content

def generate_threejs_visualization(nodes_data, embeddings_3d, edges, nodes_by_paper, selected_paper_ids, 
                                    show_labels, node_size, plot_height):
    """Generate Three.js-based 3D visualization HTML (DEPRECATED - use 2D instead)."""
    
    # Prepare node data
    nodes_js = []
    node_id_to_index = {}
    
    for i, node in enumerate(nodes_data):
        paper_id = node['paper_id']
        if paper_id not in selected_paper_ids:
            continue
            
        node_id_to_index[node['node_name']] = i
        nodes_js.append({
            'name': node['node_name'],
            'x': float(embeddings_3d[i, 0]),
            'y': float(embeddings_3d[i, 1]),
            'z': float(embeddings_3d[i, 2]),
            'color': node['paper_color'],
            'paper': node['paper_name']
        })
    
    # Prepare edge data
    edges_js = []
    visible_node_names = {node['node_name'] for node in nodes_data if node['paper_id'] in selected_paper_ids}
    
    for edge in edges:
        source = edge.get('source')
        target = edge.get('target')
        if source in visible_node_names and target in visible_node_names:
            if source in node_id_to_index and target in node_id_to_index:
                source_paper = edge.get('source_paper', '')
                target_paper = edge.get('target_paper', '')
                is_cross_paper = source_paper != target_paper
                edges_js.append({
                    'source': source,
                    'target': target,
                    'isCrossPaper': is_cross_paper
                })
    
    # Calculate center and scale for camera
    if nodes_js:
        all_x = [n['x'] for n in nodes_js]
        all_y = [n['y'] for n in nodes_js]
        all_z = [n['z'] for n in nodes_js]
        center_x = (max(all_x) + min(all_x)) / 2
        center_y = (max(all_y) + min(all_y)) / 2
        center_z = (max(all_z) + min(all_z)) / 2
        scale = max(max(all_x) - min(all_x), max(all_y) - min(all_y), max(all_z) - min(all_z)) * 1.5
    else:
        center_x = center_y = center_z = 0
        scale = 10
    
    # Generate HTML with Three.js
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>3D Embedding Visualization</title>
        <style>
            body {{
                margin: 0;
                padding: 0;
                overflow: hidden;
                font-family: Arial, sans-serif;
            }}
            #container {{
                width: 100%;
                height: {plot_height}px;
            }}
            #info {{
                position: absolute;
                top: 10px;
                left: 10px;
                background: rgba(255, 255, 255, 0.9);
                padding: 10px;
                border-radius: 5px;
                font-size: 12px;
                z-index: 100;
            }}
            #legend {{
                position: absolute;
                top: 10px;
                right: 10px;
                background: rgba(255, 255, 255, 0.9);
                padding: 10px;
                border-radius: 5px;
                font-size: 12px;
                z-index: 100;
                max-width: 200px;
            }}
            .legend-item {{
                margin: 5px 0;
                display: flex;
                align-items: center;
            }}
            .legend-color {{
                width: 20px;
                height: 20px;
                border-radius: 50%;
                margin-right: 8px;
                border: 1px solid #ccc;
            }}
        </style>
    </head>
    <body>
        <div id="container"></div>
        <div id="info">
            <div><strong>Controls:</strong></div>
            <div>🖱️ Left Click + Drag: Rotate</div>
            <div>🖱️ Right Click + Drag: Pan</div>
            <div>🖱️ Scroll: Zoom</div>
            <div>🖱️ Hover: See node info</div>
        </div>
        <div id="legend">
            <div><strong>Papers:</strong></div>
            <div id="legend-content"></div>
        </div>
        
        <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
        <script>
            // Simple OrbitControls implementation
            function SimpleOrbitControls(camera, domElement) {{
                this.object = camera;
                this.domElement = domElement;
                this.enableDamping = true;
                this.dampingFactor = 0.05;
                this.minDistance = 0;
                this.maxDistance = Infinity;
                
                let isMouseDown = false;
                let mouseX = 0, mouseY = 0;
                let spherical = new THREE.Spherical();
                spherical.setFromVector3(camera.position);
                
                const onMouseDown = (e) => {{
                    isMouseDown = true;
                    mouseX = e.clientX;
                    mouseY = e.clientY;
                }};
                
                const onMouseUp = () => {{ isMouseDown = false; }};
                
                const onMouseMove = (e) => {{
                    if (!isMouseDown) return;
                    const deltaX = e.clientX - mouseX;
                    const deltaY = e.clientY - mouseY;
                    spherical.theta -= deltaX * 0.01;
                    spherical.phi += deltaY * 0.01;
                    spherical.phi = Math.max(0.1, Math.min(Math.PI - 0.1, spherical.phi));
                    camera.position.setFromSpherical(spherical);
                    camera.lookAt(0, 0, 0);
                    mouseX = e.clientX;
                    mouseY = e.clientY;
                }};
                
                const onWheel = (e) => {{
                    e.preventDefault();
                    spherical.radius += e.deltaY * 0.01;
                    spherical.radius = Math.max(this.minDistance, Math.min(this.maxDistance, spherical.radius));
                    camera.position.setFromSpherical(spherical);
                    camera.lookAt(0, 0, 0);
                }};
                
                domElement.addEventListener('mousedown', onMouseDown);
                domElement.addEventListener('mouseup', onMouseUp);
                domElement.addEventListener('mousemove', onMouseMove);
                domElement.addEventListener('wheel', onWheel);
                
                this.update = function() {{
                    if (this.enableDamping) {{
                        // Damping would go here
                    }}
                }};
            }}
            
            // Data
            const nodes = {json.dumps(nodes_js)};
            const edges = {json.dumps(edges_js)};
            const nodeSize = {node_size};
            const showLabels = {str(show_labels).lower()};
            
            // Scene setup
            const scene = new THREE.Scene();
            scene.background = new THREE.Color(0xf5f5f5);
            
            // Camera
            const container = document.getElementById('container');
            const aspect = container.clientWidth / {plot_height};
            const camera = new THREE.PerspectiveCamera(75, aspect || 1, 0.1, 10000);
            // Position camera to view the data
            const cameraDistance = Math.max(scale * 2, 10);
            camera.position.set(
                {center_x} + cameraDistance * 0.7,
                {center_y} + cameraDistance * 0.7,
                {center_z} + cameraDistance * 0.7
            );
            camera.lookAt({center_x}, {center_y}, {center_z});
            
            // Renderer
            const renderer = new THREE.WebGLRenderer({{ antialias: true }});
            renderer.setSize(container.clientWidth, {plot_height});
            renderer.setPixelRatio(window.devicePixelRatio);
            container.appendChild(renderer.domElement);
            
            // Controls
            const controls = new SimpleOrbitControls(camera, renderer.domElement);
            controls.minDistance = scale * 0.5;
            controls.maxDistance = scale * 5;
            
            // Lighting - add multiple lights for better visibility
            const ambientLight = new THREE.AmbientLight(0xffffff, 0.7);
            scene.add(ambientLight);
            const directionalLight1 = new THREE.DirectionalLight(0xffffff, 0.8);
            directionalLight1.position.set(1, 1, 1);
            scene.add(directionalLight1);
            const directionalLight2 = new THREE.DirectionalLight(0xffffff, 0.5);
            directionalLight2.position.set(-1, -1, -1);
            scene.add(directionalLight2);
            const pointLight = new THREE.PointLight(0xffffff, 0.5);
            pointLight.position.set({center_x}, {center_y}, {center_z});
            scene.add(pointLight);
            
            // Create node geometry and materials
            const nodeGeometries = {{}};
            const nodeMaterials = {{}};
            const nodeMeshes = [];
            const nodeMap = {{}};
            
            // Group nodes by paper for legend
            const papers = {{}};
            
            nodes.forEach((node, index) => {{
                // Create sphere for node - ensure minimum size
                const sphereRadius = Math.max(nodeSize * 0.05, 0.2);
                const geometry = new THREE.SphereGeometry(sphereRadius, 16, 16);
                const color = new THREE.Color(node.color);
                const material = new THREE.MeshPhongMaterial({{
                    color: color,
                    shininess: 50,
                    transparent: false,
                    opacity: 1.0
                }});
                const sphere = new THREE.Mesh(geometry, material);
                sphere.position.set(node.x, node.y, node.z);
                sphere.userData = {{ name: node.name, paper: node.paper }};
                scene.add(sphere);
                nodeMeshes.push(sphere);
                nodeMap[node.name] = sphere;
                
                // Track papers for legend
                if (!papers[node.paper]) {{
                    papers[node.paper] = {{ color: node.color, count: 0 }};
                }}
                papers[node.paper].count++;
                
                // Add label if enabled
                if (showLabels) {{
                    const canvas = document.createElement('canvas');
                    const context = canvas.getContext('2d');
                    canvas.width = 256;
                    canvas.height = 64;
                    context.fillStyle = 'rgba(0, 0, 0, 0.8)';
                    context.fillRect(0, 0, canvas.width, canvas.height);
                    context.fillStyle = 'white';
                    context.font = '24px Arial';
                    context.textAlign = 'center';
                    context.textBaseline = 'middle';
                    const label = node.name.length > 20 ? node.name.substring(0, 20) + '...' : node.name;
                    context.fillText(label, canvas.width / 2, canvas.height / 2);
                    
                    const texture = new THREE.CanvasTexture(canvas);
                    const spriteMaterial = new THREE.SpriteMaterial({{ map: texture }});
                    const sprite = new THREE.Sprite(spriteMaterial);
                    sprite.position.set(node.x, node.y + nodeSize * 0.15, node.z);
                    sprite.scale.set(2, 0.5, 1);
                    scene.add(sprite);
                }}
            }});
            
            // Create edges
            const edgeGeometry = new THREE.BufferGeometry();
            const edgePositions = [];
            const edgeColors = [];
            
            edges.forEach(edge => {{
                const sourceNode = nodeMap[edge.source];
                const targetNode = nodeMap[edge.target];
                if (sourceNode && targetNode) {{
                    edgePositions.push(
                        sourceNode.position.x, sourceNode.position.y, sourceNode.position.z,
                        targetNode.position.x, targetNode.position.y, targetNode.position.z
                    );
                    const color = edge.isCrossPaper ? 
                        new THREE.Color(0xff6666) : 
                        new THREE.Color(0x999999);
                    edgeColors.push(color.r, color.g, color.b);
                    edgeColors.push(color.r, color.g, color.b);
                }}
            }});
            
            if (edgePositions.length > 0) {{
                edgeGeometry.setAttribute('position', new THREE.Float32BufferAttribute(edgePositions, 3));
                edgeGeometry.setAttribute('color', new THREE.Float32BufferAttribute(edgeColors, 3));
                const edgeMaterial = new THREE.LineBasicMaterial({{
                    vertexColors: true,
                    transparent: true,
                    opacity: 0.4,
                    linewidth: edge.isCrossPaper ? 3 : 1
                }});
                const edgeLines = new THREE.LineSegments(edgeGeometry, edgeMaterial);
                scene.add(edgeLines);
            }}
            
            // Create legend
            const legendContent = document.getElementById('legend-content');
            Object.keys(papers).forEach(paperName => {{
                const item = document.createElement('div');
                item.className = 'legend-item';
                const colorBox = document.createElement('div');
                colorBox.className = 'legend-color';
                colorBox.style.backgroundColor = papers[paperName].color;
                const text = document.createElement('span');
                text.textContent = `${{paperName}} (${{papers[paperName].count}})`;
                item.appendChild(colorBox);
                item.appendChild(text);
                legendContent.appendChild(item);
            }});
            
            // Raycaster for hover
            const raycaster = new THREE.Raycaster();
            const mouse = new THREE.Vector2();
            let hoveredObject = null;
            
            function onMouseMove(event) {{
                const rect = renderer.domElement.getBoundingClientRect();
                mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
                mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
                
                raycaster.setFromCamera(mouse, camera);
                const intersects = raycaster.intersectObjects(nodeMeshes);
                
                if (intersects.length > 0) {{
                    if (hoveredObject !== intersects[0].object) {{
                        if (hoveredObject) {{
                            hoveredObject.material.emissive.setHex(0x000000);
                        }}
                        hoveredObject = intersects[0].object;
                        hoveredObject.material.emissive.setHex(0x444444);
                        document.body.style.cursor = 'pointer';
                    }}
                }} else {{
                    if (hoveredObject) {{
                        hoveredObject.material.emissive.setHex(0x000000);
                        hoveredObject = null;
                    }}
                    document.body.style.cursor = 'default';
                }}
            }}
            
            function onMouseClick(event) {{
                const rect = renderer.domElement.getBoundingClientRect();
                mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
                mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
                
                raycaster.setFromCamera(mouse, camera);
                const intersects = raycaster.intersectObjects(nodeMeshes);
                
                if (intersects.length > 0) {{
                    const node = intersects[0].object.userData;
                    alert(`Node: ${{node.name}}\\nPaper: ${{node.paper}}`);
                }}
            }}
            
            container.addEventListener('mousemove', onMouseMove);
            container.addEventListener('click', onMouseClick);
            
            // Handle window resize
            function handleResize() {{
                const width = container.clientWidth;
                const height = {plot_height};
                camera.aspect = width / height;
                camera.updateProjectionMatrix();
                renderer.setSize(width, height);
            }}
            window.addEventListener('resize', handleResize);
            // Initial resize to ensure proper sizing
            setTimeout(handleResize, 100);
            
            // Animation loop
            function animate() {{
                requestAnimationFrame(animate);
                controls.update();
                renderer.render(scene, camera);
            }}
            animate();
        </script>
    </body>
    </html>
    """
    return html_content

