# 📄 Single Paper Mode Pipeline - Complete Presentation

## 🎯 Overview

**Single Paper Mode** is the core analysis feature that processes one research paper at a time, extracting its hierarchical knowledge structure and creating an interactive visualization. The pipeline transforms unstructured academic text into a structured **Hierarchical Logic Graph (HLG)** that reveals the paper's problem-framework-solution narrative.

---

## 🔄 Complete Pipeline Stages

### **Stage 1: Input & Loading** 📁
**Location:** "Load JSON" Tab

Two entry points:

#### **Option A: Load Existing Analysis**
- Upload HLG JSON from a previous analysis
- Instant visualization (no LLM API costs)
- Share and review past results

#### **Option B: Start New Analysis**
- Upload PDF research paper
- Load custom hierarchy schema (optional)
- Begin extraction

---

### **Stage 2: PDF Text Extraction** 📄
**Location:** "Upload PDF" Tab

**Process:**
1. **PDF Upload** → PyMuPDF reads the file
2. **Section-Aware Extraction**:
   - Prioritizes: Abstract, Introduction, Methods/Methodology, Results, Conclusion
   - Skips: References, Acknowledgments, Appendices
   - Respects character limit (default: 15,000 chars)
3. **Output:** Cleaned text ready for LLM analysis

**Key Features:**
- Handles multi-column layouts
- Preserves section structure
- Reports extracted vs. full text length

---

### **Stage 3: LLM Analysis (Multi-Pass)** 🧠
**Location:** "Analysis" Tab

#### **Pass 1: Node Extraction**
- **Input:** Extracted paper text
- **Process:**
  - LLM analyzes the text
  - Extracts concepts at hierarchical levels:
    - **Level 3**: Research problems & challenges (e.g., "Model Interpretability")
    - **Level 2**: Mathematical/conceptual frameworks (e.g., "Optimization Framework")
    - **Level 1**: Specific techniques & algorithms (e.g., "Attention Mechanism")
- **Output:** JSON with `Level3`, `Level2`, `Level1` arrays
- **Token Usage:** Tracked separately

#### **Pass 2: Relation Finding**
- **Input:** Extracted nodes + original paper text
- **Process:**
  - LLM compares node pairs
  - Identifies semantic relationships (e.g., "formulated-as", "solved-by", "extends")
  - Assigns confidence scores (1-10) with explanations
  - Grounds relations in paper text
- **Output:** `Relations` array with confidence scores
- **Token Usage:** Tracked separately

#### **Pass 3: Contextual Inference (Optional)**
- **Input:** Extracted nodes + relations + paper context
- **Process:**
  - LLM infers contextually relevant concepts not explicitly mentioned
  - Identifies logical/transitive relations
  - Adds inferred nodes and relations with confidence scores
- **Output:** `InferredNodes` and `InferredRelations` arrays
- **Token Usage:** Tracked separately

**Quality Evaluation:**
- Automatic deep evaluation after analysis
- Scores: Correctness, Conciseness, Insightfulness
- Overall quality score (1-10)
- Detailed feedback for improvements

---

### **Stage 4: Graph Visualization** 🎨
**Location:** "Visualization" Tab

**Process:**
1. **Graph Building:**
   - `GraphBuilder` creates NetworkX graph
   - Nodes: Color-coded by level (Level 3=Blue, Level 2=Purple, Level 1=Gray)
   - Edges: Styled by relation type and confidence
   - Inferred elements: Dashed borders/lines
2. **Layout Options:**
   - **Linear:** Horizontal lines by level
   - **Circular:** Concentric circles
3. **Interactive Features:**
   - Drag nodes
   - Zoom in/out
   - Hover tooltips (confidence, explanations)
   - Evaluation feedback (red borders/edges for issues)

**Statistics Displayed:**
- Total nodes and edges
- Node counts per level
- Confidence distribution

---

### **Stage 5: Export & Sharing** 💾
**Location:** "Export" Tab

**Export Options:**
1. **HLG JSON:** Complete analysis data (nodes, relations, confidence scores, token usage)
2. **Interactive Graph HTML:** Standalone HTML file with selected layout
3. **Graph Structure JSON:** Network graph representation

---

### **Stage 6: Research Proposal Generation (Optional)** 📝
**Location:** "Proposal" Tab

**Process:**
1. Uses extracted HLG data
2. Generates structured research proposal:
   - Introduction & Problem Statement
   - Research Objectives
   - Significance
   - Methodology
   - Expected Outcomes
3. **Language Options:** English or Mandarin
4. **Output:** Downloadable Markdown/Text file

---

### **Stage 7: Prompt Customization (Advanced)** ✏️
**Location:** "Customize Prompts" Tab

**Customizable Prompts:**
- Pass 1: Node Extraction
- Pass 2: Relation Finding
- Pass 3: Contextual Inference
- HLG Evaluation

**Benefits:**
- Domain-specific extraction
- Custom hierarchy definitions
- Fine-tuned relation types

---

## 📊 Data Flow Diagram

```
PDF Upload
    ↓
Text Extraction (Section-Aware)
    ↓
┌─────────────────────────────────┐
│   LLM Multi-Pass Analysis       │
│                                  │
│   Pass 1: Extract Nodes          │
│   ↓                              │
│   Pass 2: Find Relations         │
│   ↓                              │
│   Pass 3: Infer Context (opt)    │
│   ↓                              │
│   Quality Evaluation             │
└─────────────────────────────────┘
    ↓
HLG Data Structure
    ↓
┌─────────────────────────────────┐
│   Graph Visualization            │
│   - NetworkX Graph               │
│   - PyVis Interactive HTML       │
│   - Layout Options               │
└─────────────────────────────────┘
    ↓
Export Options
    - JSON
    - HTML Graph
    - Research Proposal
```

---

## ✨ Key Features Summary

✅ **Multi-Pass LLM Analysis:** Structured extraction with confidence scoring  
✅ **Hierarchical Organization:** Problem → Framework → Solution  
✅ **Quality Evaluation:** Automatic assessment with improvement suggestions  
✅ **Interactive Visualization:** Drag, zoom, hover tooltips  
✅ **Flexible Export:** JSON, HTML, proposals  
✅ **Customizable:** Schema and prompt customization  
✅ **Token Tracking:** Per-pass usage monitoring  

---

## 🛠️ Technical Stack

- **PDF Processing:** PyMuPDF (fitz)
- **LLM Integration:** OpenRouter API (supports multiple providers)
- **Graph Construction:** NetworkX
- **Visualization:** PyVis
- **UI Framework:** Streamlit
- **Data Format:** JSON

---

## 📋 Summary

This pipeline transforms unstructured research papers into structured, interactive knowledge graphs for analysis and exploration. Each stage builds upon the previous one, creating a comprehensive understanding of the paper's logical structure and relationships.
