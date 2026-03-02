# Research Logic Graph Extractor - Methodology & Problem Types

## Overview

This application uses **Large Language Models (LLMs)** to extract and analyze hierarchical knowledge graphs from research papers, enabling cross-paper and cross-researcher comparison. The core methodology transforms unstructured academic text into structured **Hierarchical Logic Graphs (HLGs)** that follow a **Problem → Formulation → Solution** narrative.

---

## Methodology: Step-by-Step Breakdown

### **Phase 1: Single Paper Analysis (Multi-Pass Extraction)**

#### **Step 1.1: Node Extraction (Pass 1)**
- **Input**: Raw PDF text from research paper
- **Process**: 
  - LLM analyzes paper text (prioritizing Abstract, Methods, Conclusions)
  - Extracts concepts at three hierarchical levels:
    - **Level 3**: Research problems & challenges (e.g., "Model Interpretability")
    - **Level 2**: Mathematical/conceptual frameworks (e.g., "Optimization Framework")
    - **Level 1**: Specific techniques & algorithms (e.g., "Attention Mechanism")
- **Output**: Three lists of nodes (Level3, Level2, Level1)
- **Mathematical Problem Type**: **Information Extraction** (structured data extraction from unstructured text)

#### **Step 1.2: Relation Finding (Pass 2)**
- **Input**: Extracted nodes + original paper text
- **Process**:
  - LLM systematically compares all node pairs
  - Identifies semantic relationships grounded in paper text
  - Assigns relation types (e.g., "formulated-as", "solved-by", "extends")
  - Generates confidence scores (1-10) and explanations
- **Output**: List of relations with confidence scores
- **Mathematical Problem Type**: **Relation Extraction** (binary classification for each node pair: "has relation" vs "no relation") + **Relation Classification** (multi-class classification: which relation type?)

#### **Step 1.3: Contextual Inference (Pass 3 - Optional)**
- **Input**: Extracted nodes + relations + paper context
- **Process**:
  - LLM infers contextually relevant concepts not explicitly mentioned
  - Adds logical connections beyond explicit statements
  - Generates inferred nodes and relations with confidence scores
- **Output**: InferredNodes and InferredRelations
- **Mathematical Problem Type**: **Knowledge Graph Completion** (inferring missing nodes/edges) + **Semantic Inference** (logical reasoning)

---

### **Phase 2: Multi-Paper Analysis**

#### **Step 2.1: Individual HLG Extraction**
- **Input**: Multiple PDF files (2-5 papers)
- **Process**: 
  - Apply Phase 1 to each paper independently
  - Generate separate HLG for each paper
- **Output**: Multiple HLG structures, one per paper
- **Mathematical Problem Type**: **Batch Processing** (parallel information extraction)

#### **Step 2.2: Cross-Paper Relation Finding**
- **Input**: All extracted HLGs from Step 2.1
- **Process**:
  - **Systematic Pairwise Comparison**: For N papers, compare all N×(N-1)/2 pairs
  - LLM identifies relations between concepts from different papers
  - Finds connections like: "extends", "improves", "validates", "conflicts"
  - Assigns confidence scores based on evidence from both papers
- **Output**: Cross-paper relations connecting nodes across papers
- **Mathematical Problem Type**: **Graph Matching** (finding correspondences between nodes in different graphs) + **Cross-Graph Relation Discovery** (O(N²) pairwise comparison problem)

---

### **Phase 3: Cross-Researcher Analysis**

#### **Step 3.1: Researcher HLG Aggregation**
- **Input**: Multi-paper HLGs (one per researcher, each containing multiple papers)
- **Process**:
  - Combine all papers from each researcher into a unified HLG
  - Aggregate nodes and relations across researcher's papers
  - Remove duplicates while preserving structure
- **Output**: One aggregated HLG per researcher
- **Mathematical Problem Type**: **Graph Union** (merging multiple graphs) + **Deduplication** (set operations on nodes)

#### **Step 3.2: Cross-Researcher Relation Finding**
- **Input**: Aggregated HLGs from multiple researchers
- **Process**:
  - **Systematic Pairwise Comparison**: Compare all researcher pairs
  - LLM identifies how concepts from different researchers relate
  - Finds collaboration opportunities, complementary approaches, conflicts
  - Generates confidence scores based on evidence from both researchers' work
- **Output**: Cross-researcher relations
- **Mathematical Problem Type**: **Graph Matching** (same as Step 2.2, but at researcher level) + **Semantic Similarity Matching** (finding semantically similar concepts across researchers)

#### **Step 3.3: Collaboration Proposal Generation**
- **Input**: Cross-researcher relations + researcher profiles
- **Process**:
  - LLM analyzes cross-researcher relations
  - Identifies "sub_concepts" (bridge concepts connecting researchers)
  - Generates collaboration proposals with:
    - Title and description
    - Sub-concepts that bridge researchers
    - Nodes from each researcher that connect to sub-concepts
    - Direct support nodes (4-6 additional nodes per researcher)
- **Output**: Structured collaboration proposals
- **Mathematical Problem Type**: **Subgraph Extraction** (finding connected components) + **Bridge Detection** (identifying nodes that connect multiple researchers) + **Text Generation** (proposal writing)


---

## Mathematical/Computational Problem Types

### **1. Information Extraction**
- **Type**: Natural Language Processing (NLP)
- **Problem**: Extract structured information (nodes) from unstructured text
- **Complexity**: O(n) where n = paper length
- **Method**: LLM-based named entity recognition and concept extraction

### **2. Relation Extraction**
- **Type**: Binary Classification + Multi-class Classification
- **Problem**: For each node pair (i, j), determine:
   - Does a relation exist? (binary)
   - What type of relation? (multi-class: ~20 relation types)
- **Complexity**: O(n²) where n = number of nodes
- **Method**: LLM-based relation classification with confidence scoring

### **3. Graph Matching**
- **Type**: Graph Isomorphism / Subgraph Matching
- **Problem**: Find correspondences between nodes in different graphs
- **Complexity**: O(n² × m²) for comparing two graphs with n and m nodes
- **Method**: Semantic similarity matching using LLM (not exact graph isomorphism, but semantic matching)

### **4. Cross-Graph Relation Discovery**
- **Type**: Graph Comparison / Alignment
- **Problem**: Find relations between nodes in different graphs
- **Complexity**: O(N² × n × m) where N = number of papers/researchers, n/m = nodes per graph
- **Method**: Systematic pairwise comparison with LLM-based relation finding

### **5. Knowledge Graph Completion**
- **Type**: Link Prediction / Graph Inference
- **Problem**: Infer missing nodes and edges based on existing graph structure
- **Complexity**: O(n²) for inferring all possible missing edges
- **Method**: LLM-based logical inference (Pass 3)

### **6. Semantic Similarity Matching**
- **Type**: Semantic Search / Similarity Search
- **Problem**: Find semantically similar concepts across different graphs
- **Complexity**: O(n × m) for comparing n nodes against m nodes
- **Method**: LLM-based semantic comparison (not embedding-based, but LLM reasoning)

### **7. Graph Union & Deduplication**
- **Type**: Set Operations / Graph Merging
- **Problem**: Combine multiple graphs while removing duplicates
- **Complexity**: O(n × log(n)) for deduplication using hash sets
- **Method**: Set-based node deduplication, relation aggregation

### **8. Subgraph Extraction**
- **Type**: Graph Traversal / Connected Components
- **Problem**: Extract connected subgraphs based on specific criteria (e.g., nodes connected to "sub_concepts")
- **Complexity**: O(V + E) for BFS/DFS traversal
- **Method**: Graph traversal algorithms (implicit in LLM reasoning)

### **9. Bridge Detection**
- **Type**: Centrality Analysis / Graph Analysis
- **Problem**: Identify nodes that connect multiple researchers (bridge nodes)
- **Complexity**: O(V + E) for graph analysis
- **Method**: LLM identifies "sub_concepts" that connect to nodes from multiple researchers

### **10. Graph Layout & Visualization**
- **Type**: Graph Drawing / Force-Directed Layout
- **Problem**: Calculate node positions for visualization
- **Complexity**: O(V²) for force-directed algorithms (approximated with hierarchical/circular layouts)
- **Method**: 
  - **Linear Layout**: Hierarchical positioning (Level 3 → Level 2 → Level 1)
  - **Circular Layout**: Concentric circles with adaptive radius based on node density

---

## Key Computational Characteristics

### **Scalability**
- **Single Paper**: O(n²) for relation finding (n = nodes per paper, typically 20-50)
- **Multi-Paper**: O(N² × n²) where N = number of papers (typically 2-5)
- **Cross-Researcher**: O(R² × n²) where R = number of researchers (typically 2-3)

### **LLM-Based Approach**
- **Not Traditional Algorithms**: Uses LLM reasoning instead of:
  - Exact graph matching algorithms
  - Embedding-based similarity (though embeddings are used in some modes)
  - Statistical relation extraction
- **Advantages**: 
  - Handles semantic similarity (not just exact matches)
  - Understands research context
  - Generates explanations
- **Disadvantages**:
  - Slower than algorithmic approaches
  - Requires API calls (cost, latency)
  - Less deterministic

### **Confidence Scoring**
- Every relation includes a confidence score (1-10)
- Used for quality assessment and filtering
- Enables uncertainty quantification

---

## Summary: Problem Classification

The app solves a combination of:

1. **Searching Problems**: 
   - Semantic search for similar concepts
   - Finding nodes by text similarity
   - Searching across multiple graphs

2. **Matching Problems**:
   - Graph matching (finding correspondences)
   - Semantic similarity matching
   - Cross-graph node alignment

3. **Extraction Problems**:
   - Information extraction (nodes)
   - Relation extraction (edges)
   - Knowledge graph construction

4. **Inference Problems**:
   - Knowledge graph completion
   - Logical inference (Pass 3)
   - Bridge detection

5. **Graph Algorithms**:
   - Graph union/merging
   - Subgraph extraction
   - Graph layout/visualization

6. **Text Generation**:
   - Collaboration proposal generation
   - Explanation generation
   - Personalized introductions

The core methodology is **LLM-based semantic graph construction and comparison**, combining traditional graph algorithms with modern NLP reasoning capabilities.
