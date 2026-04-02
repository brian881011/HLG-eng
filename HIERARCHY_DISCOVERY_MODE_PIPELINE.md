# 🔍 Hierarchy Discovery Mode Pipeline - Complete Presentation

## 🎯 Overview

**Hierarchy Discovery Mode** is an advanced feature that analyzes multiple documents (3-10) to automatically discover their shared hierarchical structure, then extracts knowledge graphs from each document using the discovered schema. This mode is ideal for domain-specific analysis where you want to understand the common conceptual structure across a collection of similar documents.

**Key Innovation:** Instead of using a fixed 3-level hierarchy (Problems → Frameworks → Solutions), this mode discovers the optimal hierarchy structure from your document collection, making it adaptable to any domain.

---

## 🔄 Complete Pipeline Stages

### **Stage 1: Document Upload & Text Extraction** 📄
**Location:** "Upload Documents" Tab

**Process:**
1. **Multi-Document Upload:**
   - Upload 3-10 documents (PDFs or text files)
   - Each document assigned a unique color for visualization
   - Documents can be removed individually
2. **Text Extraction:**
   - **PDFs:** Section-aware extraction (prioritizes Abstract, Methods, Conclusions)
   - **Text Files:** Direct text reading
   - Character limit per document (default: 15,000 chars)
   - Full text length tracking
3. **Document Management:**
   - View extraction status for each document
   - Preview extracted text
   - Remove documents if needed

**Key Features:**
- Supports mixed file types (PDF + TXT)
- Color-coded document identification
- Batch extraction for all documents
- Extraction status tracking

**Requirements:**
- Minimum 3 documents (for reliable pattern discovery)
- Maximum 10 documents (for performance)

---

### **Stage 2: Hierarchy Discovery** 🔍
**Location:** "Discover Hierarchy" Tab

**Process:**
1. **LLM Analysis:**
   - Analyzes all uploaded documents simultaneously
   - Identifies common patterns across documents
   - Discovers shared hierarchical structure
   - Determines optimal number of levels (typically 2-5)
2. **Schema Generation:**
   - **Hierarchy Levels:** Each level with name and description
   - **Relation Types:** Domain-specific relation types
   - **Confidence Score:** Quality assessment (1-10)
   - **Explanation:** Rationale for discovered structure
3. **Output:** Complete hierarchy schema JSON

**Discovery Algorithm:**
- Looks for conceptual hierarchies (not structural elements)
- Identifies different levels of abstraction/granularity
- Finds common patterns across all documents
- Adapts to document domain (research papers, business plans, legal docs, etc.)

**Example Discovered Hierarchies:**
- **Research Papers:** Level 3 (Problems) → Level 2 (Formulations) → Level 1 (Solutions)
- **Business Plans:** Level 3 (Goals) → Level 2 (Strategies) → Level 1 (Tactics)
- **Legal Documents:** Level 3 (Legal Principles) → Level 2 (Rules) → Level 1 (Applications)
- **Technical Specs:** Level 3 (Requirements) → Level 2 (Design Patterns) → Level 1 (Implementations)

**Confidence Scoring:**
- **9-10:** Very clear hierarchical pattern across all documents
- **7-8:** Strong pattern with minor variations
- **5-6:** Moderate pattern, some documents differ
- **3-4:** Weak pattern, significant variation
- **1-2:** No clear shared hierarchy

**Token Usage:** Tracked for discovery process

---

### **Stage 3: Graph Extraction Using Discovered Schema** 📊
**Location:** "Extract Graphs" Tab

**Process:**
1. **Schema-Based Extraction:**
   - Uses discovered hierarchy schema (not fixed 3-level)
   - Applies schema to each document individually
   - Extracts concepts at discovered levels
2. **Multi-Pass Analysis (per document):**
   - **Pass 1:** Extract nodes using schema-specific levels
   - **Pass 2:** Find relations using discovered relation types
   - **Pass 3 (Optional):** Contextual inference
3. **Batch Processing:**
   - Processes all documents sequentially
   - Progress tracking per document
   - Individual extraction summaries

**Key Features:**
- Dynamic level extraction (adapts to discovered schema)
- Schema-specific relation types
- Per-document confidence scores
- Token usage tracking per document

**Output per Document:**
- Nodes organized by discovered levels (e.g., Level1, Level2, Level3, Level4...)
- Relations with confidence scores
- Overall confidence assessment
- Token usage statistics

---

### **Stage 4: Multi-Document Visualization** 🎨
**Location:** "Visualization" Tab

**Process:**
1. **Combined Graph Building:**
   - Merges all document graphs into single visualization
   - Color-codes nodes by document origin
   - Maintains hierarchical layout (discovered levels)
   - Shows intra-document relations
2. **Interactive Features:**
   - Drag nodes
   - Zoom in/out
   - Hover tooltips (document source, confidence)
   - Document filter (show/hide specific documents)
3. **Layout:**
   - Linear layout (horizontal lines by level)
   - Levels organized by discovered hierarchy

**Visualization Elements:**
- **Node Colors:** Match document colors
- **Node Borders:** Level-based styling
- **Edges:** Relation types with confidence
- **Document Legend:** Shows active documents

**Statistics:**
- Total nodes and edges across all documents
- Node counts per level
- Document-specific metrics

---

### **Stage 5: Export & Sharing** 💾
**Location:** "Export" Tab

**Export Options:**
1. **Hierarchy Schema JSON:**
   - Discovered hierarchy levels
   - Relation types
   - Confidence and explanation
   - Reusable for future analyses

2. **Complete Analysis JSON:**
   - Hierarchy schema
   - All document graphs
   - Metadata (model, document count, timestamps)
   - Color assignments

3. **Interactive Graph HTML:**
   - Standalone visualization
   - All documents combined
   - Interactive features preserved

**Use Cases:**
- Share discovered schema with collaborators
- Use schema in Single Paper Mode for domain-specific analysis
- Archive complete analysis results
- Export for external visualization tools

---

## 📊 Data Flow Diagram

```
Upload 3-10 Documents
    ↓
Text Extraction (Per Document)
    ↓
┌─────────────────────────────────┐
│   Hierarchy Discovery            │
│   (Single LLM Pass)              │
│   - Analyze all documents        │
│   - Find common patterns         │
│   - Discover optimal hierarchy   │
│   - Generate schema              │
└─────────────────────────────────┘
    ↓
Discovered Schema
    ↓
┌─────────────────────────────────┐
│   Graph Extraction               │
│   (Per Document, Using Schema)  │
│                                  │
│   For each document:             │
│   - Pass 1: Extract Nodes        │
│   - Pass 2: Find Relations       │
│   - Pass 3: Infer Context (opt)  │
└─────────────────────────────────┘
    ↓
All Document Graphs
    ↓
┌─────────────────────────────────┐
│   Combined Visualization        │
│   - Multi-document graph        │
│   - Color-coded by document     │
│   - Interactive exploration      │
└─────────────────────────────────┘
    ↓
Export Options
    - Schema JSON
    - Complete Analysis JSON
    - Interactive Graph HTML
```

---

## 🔄 Comparison: Discovery Mode vs. Single Paper Mode

| Feature | Single Paper Mode | Hierarchy Discovery Mode |
|---------|------------------|-------------------------|
| **Input** | 1 document | 3-10 documents |
| **Hierarchy** | Fixed 3-level (Problems → Frameworks → Solutions) | Discovered dynamically (2-5 levels) |
| **Schema** | Pre-defined | Auto-discovered from documents |
| **Use Case** | Single paper analysis | Domain-specific analysis, schema discovery |
| **Output** | Single HLG | Schema + multiple HLGs |
| **Flexibility** | Standard structure | Adapts to document domain |

---

## ✨ Key Features Summary

✅ **Automatic Schema Discovery:** No manual hierarchy definition needed  
✅ **Domain Adaptation:** Works with any document type (papers, plans, specs, etc.)  
✅ **Multi-Document Analysis:** Processes 3-10 documents simultaneously  
✅ **Schema Reusability:** Export schema for use in Single Paper Mode  
✅ **Dynamic Levels:** Adapts to discovered structure (2-5 levels)  
✅ **Color-Coded Visualization:** Easy document identification  
✅ **Batch Processing:** Efficient extraction for all documents  
✅ **Confidence Scoring:** Quality assessment for discovery and extraction  

---

## 🎓 Use Cases

### **1. Domain-Specific Research**
- Upload 5-10 papers from a specific research area
- Discover the common conceptual structure
- Extract graphs using domain-appropriate hierarchy
- Compare how different papers address similar problems

### **2. Business Document Analysis**
- Analyze multiple business plans or strategy documents
- Discover shared goal-strategy-tactic structure
- Extract and compare strategic approaches

### **3. Legal Document Processing**
- Process multiple legal documents
- Discover principle-rule-application hierarchy
- Extract legal concept graphs

### **4. Technical Specification Analysis**
- Analyze multiple technical specs
- Discover requirement-pattern-implementation structure
- Extract technical knowledge graphs

### **5. Schema Creation for Future Use**
- Discover optimal hierarchy for your domain
- Export schema for use in Single Paper Mode
- Standardize analysis across future documents

---

## 🛠️ Technical Stack

- **PDF Processing:** PyMuPDF (fitz) - Section-aware extraction
- **LLM Integration:** OpenRouter API (supports multiple providers)
- **Schema Discovery:** Single-pass LLM analysis across all documents
- **Graph Extraction:** Multi-pass LLM analysis per document
- **Graph Construction:** NetworkX
- **Visualization:** PyVis (multi-document graph)
- **UI Framework:** Streamlit
- **Data Format:** JSON (schema + graphs)

---

## 📋 Workflow Summary

1. **Upload** 3-10 similar documents (PDF or TXT)
2. **Extract** text from all documents
3. **Discover** shared hierarchical structure (single LLM pass)
4. **Extract** graphs from each document using discovered schema
5. **Visualize** combined multi-document graph
6. **Export** schema and/or complete analysis

---

## 💡 Best Practices

### **Document Selection:**
- Choose documents from the same domain/topic
- Ensure documents have similar structure
- 5-7 documents often yield best results
- Avoid mixing very different document types

### **Schema Quality:**
- Review discovered schema before extraction
- Check confidence score (aim for 7+)
- Verify level descriptions match your expectations
- Export good schemas for reuse

### **Extraction:**
- Enable Pass 3 (inference) for richer graphs
- Review extraction summaries per document
- Check individual confidence scores
- Re-extract if schema is refined

### **Visualization:**
- Use document filter to focus on specific documents
- Compare node distributions across documents
- Look for common concepts across documents
- Identify document-specific unique concepts

---

## 🔗 Integration with Other Modes

**Schema Export → Single Paper Mode:**
- Discover schema in Hierarchy Discovery Mode
- Export schema JSON
- Load schema in Single Paper Mode
- Analyze new papers using domain-specific hierarchy

**Graph Export → Multi-Paper Mode:**
- Extract graphs in Hierarchy Discovery Mode
- Export individual document graphs
- Use in Multi-Paper Mode for cross-document comparison

---

## 📊 Summary

Hierarchy Discovery Mode transforms the analysis workflow by automatically discovering the optimal hierarchical structure for your document collection. Instead of forcing documents into a fixed structure, it adapts to your domain, making it perfect for specialized analysis tasks. The discovered schema can be reused across future analyses, creating a standardized approach for domain-specific knowledge extraction.

This mode is particularly powerful when you have a collection of similar documents and want to understand their shared conceptual structure, or when you need to create a custom hierarchy schema for a specific domain.
