# 🧠 task.md — Research Logic Graph Extractor

## 🎯 Project Overview
**Goal:**  
建立一個應用程式，使用者上傳論文（PDF 或文字），  
LLM 自動解析並輸出該論文的 **三層分層邏輯圖 (Hierarchical Logic Graph, HLG)**，  
可視化為互動式 graph，並可輸出 JSON 結構。

---

## 🏗️ System Architecture

```
┌────────────────────────────────────────────────────┐
│                     Frontend (Streamlit / React)   │
│ ┌────────────────────────────────────────────────┐ │
│ │ File Upload   →  LLM Parsing → Graph Visualization │
│ └────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────┘
                │
                ▼
┌────────────────────────────────────────────────────┐
│                    Backend (Python / FastAPI)      │
│ ┌────────────────────────────────────────────────┐ │
│ │ 1. Extract text from PDF                        │
│ │ 2. Send structured prompt to LLM                │
│ │ 3. Receive JSON graph structure                 │
│ │ 4. Return data to frontend for visualization    │
│ └────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────┘
                │
                ▼
┌────────────────────────────────────────────────────┐
│                    LLM Layer (OpenAI / Anthropic)  │
│ - Prompt template for multi-level extraction       │
│ - Output JSON (Level3, Level2, Level1 + Relations) │
└────────────────────────────────────────────────────┘
```

---

## 🧩 Output Specification

**LLM Output (JSON):**
```json
{
  "Level3": ["Optimization", "Representation Learning"],
  "Level2": {
    "Problem": ["Unbalanced Dataset", "Sparse Distribution"],
    "Method": ["Reweighted Loss", "Low-rank Approximation"],
    "Relations": [
      {"source": "Unbalanced Dataset", "target": "Sparse Distribution", "relation": "causes"},
      {"source": "Low-rank Approximation", "target": "Sparse Distribution", "relation": "mitigates"}
    ]
  },
  "Level1": ["LoRA", "Focal Loss"]
}
```

**Visualization Layer:**  
- Graph nodes colored by level  
- Edge labels show relation types  
- User can expand/collapse by layer  

---

## ⚙️ Core Modules

| Module | Description |
|--------|--------------|
| `pdf_extractor.py` | Extract raw text from PDF (use `PyMuPDF` or `pdfminer.six`) |
| `llm_parser.py` | Format text into structured LLM prompt, call API, parse JSON |
| `graph_builder.py` | Build a graph object (NetworkX or Cytoscape JSON) |
| `app.py` | Streamlit app: upload → visualize graph |
| `prompts/paper_to_logicgraph.txt` | LLM prompt template (see below) |

---

## 💬 LLM Prompt Template (`prompts/paper_to_logicgraph.txt`)

```
You are a research reasoning analyzer.

Given the following research paper text, deconstruct it into a 
three-level Hierarchical Logic Graph (HLG) that reveals the core 
problem–method–theory structure.

Output in valid JSON with the schema:

{
  "Level3": [ list of abstract theoretical concepts ],
  "Level2": {
    "Problem": [ list of mid-level problem concepts ],
    "Method": [ list of mid-level solution concepts ],
    "Relations": [
      {"source": "", "target": "", "relation": "causes/mitigates/enables/correlates/conflicts/is-part-of"}
    ]
  },
  "Level1": [ list of concrete techniques, equations, or algorithms ]
}

Rules:
- Keep all node labels short (≤4 words).
- Use clear, human-readable concept names.
- Avoid direct text from the paper; rewrite as conceptual terms.
- Relation verbs must come from the following set:
  ["causes", "mitigates", "enables", "correlates", "conflicts", "is-part-of"].
- Ensure logical consistency (Problems should be mitigated by Methods).

Return only the JSON output.
```

---

## 🧠 Example Run

**Input:**  
`BETag: Behavior-enhanced Item Tagging with Finetuned LLMs.pdf`

**LLM Output Example:**
```json
{
  "Level3": ["Representation Learning", "Conditional Generation"],
  "Level2": {
    "Problem": ["Sparse Tag Distribution", "Unbalanced User Behavior"],
    "Method": ["Behavior-conditioned Finetuning", "Low-rank Parameter Adaptation"],
    "Relations": [
      {"source": "Unbalanced User Behavior", "target": "Sparse Tag Distribution", "relation": "causes"},
      {"source": "Behavior-conditioned Finetuning", "target": "Sparse Tag Distribution", "relation": "mitigates"},
      {"source": "Low-rank Parameter Adaptation", "target": "Behavior-conditioned Finetuning", "relation": "enables"}
    ]
  },
  "Level1": ["LoRA", "Multi-beam Generation", "Weighted Aggregation"]
}
```

**Frontend visualization:**  
- Level3: ⬤ Blue nodes  
- Level2: ⬤ Green nodes  
- Level1: ⬤ Gray nodes  
- Edges labeled with “causes”, “mitigates”, etc.

---

## 🖥️ Streamlit UI Layout

**App Sections:**
1. **Upload Section** — PDF file upload + Extract Text button  
2. **Processing Section** — LLM analysis progress bar  
3. **Visualization Section** — Interactive logic graph  
   - Use `pyvis`, `plotly`, or `streamlit-cytoscape`  
4. **Export Section** — Download JSON or PNG  

**UI Example:**
```
📄 Upload Paper: [Choose File]
🔍 [Analyze Paper]
Progress: ███████░░░░ 80%
🧩 Hierarchical Logic Graph:
   [interactive network graph here]
⬇ Download: [JSON] [PNG]
```

---

## 🧰 Dependencies

```bash
pip install streamlit openai pdfminer.six networkx pyvis
```
*(Optional)* for better layout: `streamlit-cytoscape-component`

---

## 🧱 File Structure

```
research-logic-graph/
│
├── app.py
├── pdf_extractor.py
├── llm_parser.py
├── graph_builder.py
├── prompts/
│   └── paper_to_logicgraph.txt
├── examples/
│   └── BETag_output.json
└── requirements.txt
```

---

## 🚀 Execution

```bash
streamlit run app.py
```

**Workflow:**
1. User uploads PDF.  
2. Backend extracts text → sends to LLM with structured prompt.  
3. LLM returns HLG JSON.  
4. Graph visualized interactively.  
5. User can download graph JSON.

---

## 📈 Future Extensions
| Feature | Description |
|----------|--------------|
| **Graph Diffusion Mode** | Inject controlled noise to generate new logical graphs (simulate idea mutation). |
| **Cross-paper Comparison** | Compute subgraph similarity between different papers. |
| **Ontology Layer** | Standardize node labels via controlled vocabulary (problem archetypes). |
| **Embedding Layer** | Convert each HLG to vector embeddings for clustering and search. |

---

## 🧭 Milestones

| Milestone | Description | Owner | ETA |
|------------|--------------|--------|------|
| M1 | PDF extraction + LLM parsing | — | Week 1 |
| M2 | Visualization prototype (NetworkX / PyVis) | — | Week 2 |
| M3 | Prompt tuning for stable JSON output | — | Week 3 |
| M4 | Beta release with export + caching | — | Week 4 |
