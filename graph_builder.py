"""
Graph Builder Module
Constructs interactive network graphs from hierarchical logic graph data
"""

import networkx as nx
from pyvis.network import Network
from typing import Dict, List, Tuple
import json


class GraphBuilder:
    """Builds interactive graphs from hierarchical logic graph data."""
    
    def __init__(self):
        """Initialize the graph builder."""
        self.G = nx.DiGraph()
        self.level_colors = {
            "Level3": "#4A90E2",  # Blue - abstract theoretical concepts
            "Level2_Problem": "#E85D75",  # Red/Pink - problems
            "Level2_Method": "#50C878",  # Green - methods/solutions
            "Level1": "#9B9B9B"  # Gray - concrete techniques
        }
        
        # Edge styling based on relation type (12-edge research-optimized set)
        self.edge_styles = {
            # Problem flow - Red tones
            "causes": {"color": "#E74C3C", "width": 2, "dashes": False},
            "motivates": {"color": "#E67E22", "width": 2, "dashes": False},
            
            # Solution flow - Green/Blue tones
            "mitigates": {"color": "#27AE60", "width": 3, "dashes": False},  # Thicker - important
            "improves": {"color": "#3498DB", "width": 2, "dashes": False},
            "extends": {"color": "#5DADE2", "width": 2, "dashes": True},
            "conflicts": {"color": "#C0392B", "width": 2, "dashes": True},
            
            # Structure - Gray tones
            "is-part-of": {"color": "#7F8C8D", "width": 2, "dashes": True},
            "implements": {"color": "#95A5A6", "width": 2, "dashes": True},
            
            # Dependencies - Purple tones
            "requires": {"color": "#8E44AD", "width": 2, "dashes": False},
            "enables": {"color": "#9B59B6", "width": 1.5, "dashes": True},
            
            # Validation - Gold/Yellow tones
            "validates": {"color": "#F39C12", "width": 2.5, "dashes": False},
            "supports": {"color": "#F1C40F", "width": 1.5, "dashes": False},
        }
    
    def build_graph(self, hlg: Dict) -> nx.DiGraph:
        """
        Build a NetworkX graph from HLG data.
        
        Args:
            hlg: Hierarchical logic graph dictionary
            
        Returns:
            NetworkX directed graph
        """
        self.G = nx.DiGraph()
        
        # Add Level 3 nodes (abstract theoretical concepts)
        for concept in hlg.get("Level3", []):
            self.G.add_node(
                concept,
                level="Level3",
                color=self.level_colors["Level3"],
                title=f"Level 3: {concept}",
                size=30
            )
        
        # Add Level 2 nodes (problems and methods)
        level2 = hlg.get("Level2", {})
        
        for problem in level2.get("Problem", []):
            self.G.add_node(
                problem,
                level="Level2_Problem",
                color=self.level_colors["Level2_Problem"],
                title=f"Level 2 Problem: {problem}",
                size=25
            )
        
        for method in level2.get("Method", []):
            self.G.add_node(
                method,
                level="Level2_Method",
                color=self.level_colors["Level2_Method"],
                title=f"Level 2 Method: {method}",
                size=25
            )
        
        # Add Level 1 nodes (concrete techniques)
        for technique in hlg.get("Level1", []):
            self.G.add_node(
                technique,
                level="Level1",
                color=self.level_colors["Level1"],
                title=f"Level 1: {technique}",
                size=20
            )
        
        # Add relations from Level 2 (all relations now come from LLM)
        for relation in level2.get("Relations", []):
            source = relation.get("source")
            target = relation.get("target")
            rel_type = relation.get("relation", "relates-to")
            confidence = relation.get("confidence", "N/A")
            explanation = relation.get("explanation", "")
            
            if source and target:
                # Get styling for this relation type
                style = self.edge_styles.get(rel_type, {
                    "color": "#666666",
                    "width": 2,
                    "dashes": False
                })
                
                # Include confidence in the edge title
                title_text = f"{rel_type}: {source} → {target}\nConfidence: {confidence}/10\n{explanation}"
                
                self.G.add_edge(
                    source,
                    target,
                    label=rel_type,
                    title=title_text,
                    arrows="to",
                    color=style["color"],
                    width=style["width"],
                    dashes=style["dashes"]
                )
        
        # NO automatic edge creation - all edges come from LLM now
        
        return self.G
    
    def to_pyvis(self, height: str = "600px", width: str = "100%") -> Network:
        """
        Convert NetworkX graph to PyVis interactive visualization with hierarchical layout.
        
        Args:
            height: Height of the visualization
            width: Width of the visualization
            
        Returns:
            PyVis Network object
        """
        net = Network(
            height=height,
            width=width,
            directed=True,
            notebook=False,
            bgcolor="#ffffff",
            font_color="black"
        )
        
        # Configure hierarchical layout (no bouncy physics!)
        net.set_options("""
        {
          "layout": {
            "hierarchical": {
              "enabled": true,
              "direction": "UD",
              "sortMethod": "directed",
              "nodeSpacing": 200,
              "levelSeparation": 250,
              "treeSpacing": 250,
              "blockShifting": true,
              "edgeMinimization": true,
              "parentCentralization": true
            }
          },
          "physics": {
            "enabled": false
          },
          "nodes": {
            "font": {
              "size": 16,
              "face": "Arial"
            },
            "borderWidth": 2,
            "borderWidthSelected": 4,
            "shape": "box",
            "margin": 10
          },
          "edges": {
            "font": {
              "size": 12,
              "align": "middle"
            },
            "arrows": {
              "to": {
                "enabled": true,
                "scaleFactor": 0.5
              }
            },
            "smooth": {
              "enabled": true,
              "type": "cubicBezier",
              "roundness": 0.5
            }
          },
          "interaction": {
            "dragNodes": true,
            "dragView": true,
            "zoomView": true
          }
        }
        """)
        
        # Add nodes with attributes and hierarchical level
        for node, attrs in self.G.nodes(data=True):
            # Assign hierarchical level for proper positioning
            level_map = {
                "Level3": 0,  # Top level
                "Level2_Problem": 1,  # Second level
                "Level2_Method": 1,  # Second level
                "Level1": 2  # Bottom level
            }
            node_level = level_map.get(attrs.get("level", "Level1"), 1)
            
            net.add_node(
                node,
                label=node,
                color=attrs.get("color", "#97C2FC"),
                title=attrs.get("title", node),
                size=attrs.get("size", 20),
                level=node_level  # Explicit level for hierarchical layout
            )
        
        # Add edges with attributes (including color and width)
        for source, target, attrs in self.G.edges(data=True):
            net.add_edge(
                source,
                target,
                label=attrs.get("label", ""),
                title=attrs.get("title", ""),
                color=attrs.get("color", "#666666"),
                width=attrs.get("width", 2),
                dashes=attrs.get("dashes", False)
            )
        
        return net
    
    def save_html(self, filename: str = "graph.html"):
        """
        Save the graph as an interactive HTML file.
        
        Args:
            filename: Output filename
        """
        net = self.to_pyvis()
        net.save_graph(filename)
        return filename
    
    def to_json(self, filename: str = None) -> str:
        """
        Export graph to JSON format.
        
        Args:
            filename: Optional filename to save JSON
            
        Returns:
            JSON string representation
        """
        graph_data = {
            "nodes": [],
            "edges": []
        }
        
        for node, attrs in self.G.nodes(data=True):
            graph_data["nodes"].append({
                "id": node,
                "label": node,
                **attrs
            })
        
        for source, target, attrs in self.G.edges(data=True):
            graph_data["edges"].append({
                "source": source,
                "target": target,
                **attrs
            })
        
        json_str = json.dumps(graph_data, indent=2, ensure_ascii=False)
        
        if filename:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(json_str)
        
        return json_str
    
    def get_statistics(self) -> Dict:
        """
        Get statistics about the graph.
        
        Returns:
            Dictionary with graph statistics
        """
        return {
            "total_nodes": self.G.number_of_nodes(),
            "total_edges": self.G.number_of_edges(),
            "level3_nodes": len([n for n, d in self.G.nodes(data=True) if d.get("level") == "Level3"]),
            "level2_problem_nodes": len([n for n, d in self.G.nodes(data=True) if d.get("level") == "Level2_Problem"]),
            "level2_method_nodes": len([n for n, d in self.G.nodes(data=True) if d.get("level") == "Level2_Method"]),
            "level1_nodes": len([n for n, d in self.G.nodes(data=True) if d.get("level") == "Level1"]),
            "density": nx.density(self.G),
            "is_connected": nx.is_weakly_connected(self.G) if self.G.number_of_nodes() > 0 else False
        }


if __name__ == "__main__":
    # Test with example data showcasing new edge types
    example_hlg = {
        "Level3": ["Representation Learning", "Conditional Generation"],
        "Level2": {
            "Problem": ["Sparse Tag Distribution", "Unbalanced User Behavior"],
            "Method": ["Behavior-conditioned Finetuning", "Low-rank Parameter Adaptation"],
            "Relations": [
                # Problem flow
                {"source": "Unbalanced User Behavior", "target": "Sparse Tag Distribution", "relation": "causes"},
                {"source": "Sparse Tag Distribution", "target": "Behavior-conditioned Finetuning", "relation": "motivates"},
                
                # Solution flow
                {"source": "Behavior-conditioned Finetuning", "target": "Sparse Tag Distribution", "relation": "mitigates"},
                {"source": "Low-rank Parameter Adaptation", "target": "Behavior-conditioned Finetuning", "relation": "improves"},
                
                # Dependencies
                {"source": "Behavior-conditioned Finetuning", "target": "Low-rank Parameter Adaptation", "relation": "requires"}
            ]
        },
        "Level1": ["LoRA", "Multi-beam Generation", "Weighted Aggregation"]
    }
    
    builder = GraphBuilder()
    G = builder.build_graph(example_hlg)
    
    print("Graph Statistics:")
    print(json.dumps(builder.get_statistics(), indent=2))
    
    # Save as HTML
    builder.save_html("test_graph.html")
    print("\nGraph saved as test_graph.html")


