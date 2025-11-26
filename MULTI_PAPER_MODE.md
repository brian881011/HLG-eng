# 📚 Multi-Paper Comparison Mode

## Overview

The Multi-Paper Mode allows you to upload multiple research papers (2-5) and automatically identify cross-paper relations and comparative insights. This feature is ideal for literature reviews, comparing approaches, and understanding how different papers relate to each other.

## 🎯 Features

### 1. **Multi-Paper Upload**
- Upload 2-5 PDF research papers
- Each paper is assigned a unique color for visualization
- Automatic text extraction for all papers
- Paper management (view, remove papers)

### 2. **Two-Phase Analysis**

#### **Phase 1: Individual Paper Analysis**
- Each paper is analyzed independently using the existing pipeline:
  - Pass 1: Extract nodes (Level 3, 2, 1 concepts)
  - Pass 2: Find intra-paper relations
  - Pass 3 (optional): Infer contextual nodes/relations
- Token usage tracked per paper

#### **Phase 2: Cross-Paper Analysis** (NEW)
- LLM identifies meaningful relations between concepts from different papers
- Focus on high-confidence, evidence-based connections
- Relation types include:
  - **Progress & Extension**: extends, improves, generalizes, specializes
  - **Problem & Solution**: addresses, solves, applies, combines
  - **Validation & Evidence**: validates, supports, confirms, contradicts
  - **Comparison**: compares-to, alternative-to, conflicts
  - **Conceptual Overlap**: related-to, same-as

### 3. **Interactive Multi-Paper Visualization**
- **Paper filter toggles** - Show/hide individual papers dynamically
- Color-coded nodes by paper origin
- Cross-paper relations shown with **thick magenta dashed lines**
- Hierarchical layout maintained (L3 → L2 → L1)
- Paper legend for active papers
- Hover tooltips show paper source and confidence scores
- Focus on single paper or view complete comparison

### 4. **Export Capabilities**
- Download complete multi-paper analysis as JSON
- Export interactive graph as standalone HTML
- All data includes confidence scores and explanations

## 🚀 How to Use

### Step 1: Upload Papers
1. Navigate to **📚 Multi-Paper Mode** at the top
2. Go to **"Upload Papers"** tab
3. Upload 2-5 PDF research papers
4. Click **"Extract Text from All Papers"**
5. Verify papers are extracted successfully

### Step 2: Configure Settings
In the sidebar:
- Select LLM model (Claude 3.5 Sonnet recommended)
- Adjust max characters per paper
- Enable/disable Pass 3 (Contextual Inference)

### Step 3: Run Analysis
1. Go to **"Analysis"** tab
2. Click **"Analyze All Papers & Find Cross-Paper Relations"**
3. Wait for analysis to complete:
   - Phase 1: Individual paper analysis (sequential)
   - Phase 2: Cross-paper relation finding
4. Review results organized into clear blocks:
   - **Paper 1 Block** - All intra-paper relations with confidence scores and explanations
   - **Paper 2 Block** - All intra-paper relations with confidence scores and explanations
   - **Cross-Paper Block** - Relations between papers with color-coded sources
   - Token usage summary (per-paper + cross-paper + total)

### Step 4: Visualize
1. Go to **"Visualization"** tab
2. Use **paper filter toggles** at the top:
   - Check all papers to see complete graph
   - Uncheck papers to hide them and focus on specific papers
   - At least one paper must be active
3. View the filtered graph:
   - Active papers shown with their nodes and edges
   - Only cross-paper relations between active papers are shown
4. Use paper legend to identify which paper each node comes from
5. Look for thick magenta dashed lines = cross-paper relations
6. Hover over nodes/edges for details

**Pro Tip**: Toggle papers on/off to compare different combinations!

### Step 5: Export
1. Go to **"Export"** tab
2. Download analysis JSON or interactive HTML graph
3. Share or archive results

## 📊 Understanding Cross-Paper Relations

### Confidence Scores (1-10)
- **9-10**: Both papers explicitly discuss the connection
- **7-8**: Strong evidence from both papers' content
- **5-6**: Reasonable inference from abstracts/conclusions
- **3-4**: Weak connection, mostly conceptual similarity
- **1-2**: Very speculative, minimal evidence

### Quality Over Quantity
The system prioritizes **high-confidence, meaningful connections** over forcing relations between papers. It's normal to find 3-5 strong cross-paper relations rather than many weak ones.

## 🔘 Paper Filtering

### Dynamic Paper Toggles

The visualization includes **paper filter toggles** that allow you to dynamically show/hide papers:

#### All Papers Active (Default)
- Shows complete comparison graph
- All nodes from all papers visible
- All cross-paper relations shown
- Best for seeing the full picture

#### Single Paper Active
- Shows only that paper's HLG
- Other papers' nodes and edges hidden
- Cross-paper relations hidden
- Perfect for focusing on one paper's structure

#### Subset of Papers Active
- Shows only selected papers
- Only cross-paper relations between active papers shown
- Great for comparing specific paper combinations

### Use Cases

**Focus Mode**: Uncheck all but one paper to study its structure in detail

**Pairwise Comparison**: With 3+ papers, toggle to compare specific pairs

**Progressive Reveal**: Start with one paper, then add papers one-by-one

**Clutter Reduction**: Hide papers with many nodes to simplify visualization

## 🎨 Visual Guide

### Node Colors (Example 2-Paper Comparison)
- **Paper 1 (Blue)**:
  - L3 Problems: Blue (`#4A90E2`)
  - L2 Formulations: Purple (`#9B59B6`)
  - L2 Methods: Green (`#50C878`)
  - L1 Techniques: Gray (`#9B9B9B`)

- **Paper 2 (Red)**:
  - L3 Problems: Red (`#E74C3C`)
  - L2 Formulations: Orange (`#E67E22`)
  - L2 Methods: Yellow (`#F39C12`)
  - L1 Techniques: Light Gray (`#BDC3C7`)

### Edge Types
- **Solid lines**: Intra-paper relations (within same paper)
- **Dashed lines**: Inferred intra-paper relations (Pass 3)
- **Thick magenta dashed lines**: Cross-paper relations (between papers)

## 🔧 Technical Details

### Data Structure

```json
{
  "papers": [
    {
      "id": "paper_1",
      "name": "filename.pdf",
      "text": "extracted text...",
      "color": {...},
      "hlg_data": {
        "Level3": [...],
        "Level2": {...},
        "Level1": [...],
        "_token_usage": {...}
      }
    }
  ],
  "cross_paper_relations": [
    {
      "source": "Data Imbalance",
      "source_paper": "paper_1",
      "target": "Class Distribution",
      "target_paper": "paper_2",
      "relation": "same-as",
      "confidence": 9,
      "explanation": "Both papers discuss the same concept..."
    }
  ],
  "_cross_paper_token_usage": {...}
}
```

### Node Naming Convention
Internally, nodes are prefixed with paper IDs to avoid conflicts:
- `paper_1::Data Imbalance`
- `paper_2::Data Imbalance`

In the visualization, only the concept name is displayed ("Data Imbalance"), with paper identification via color and hover tooltips.

## 💡 Best Practices

### 1. **Paper Selection**
- Choose papers from similar research areas for better cross-relations
- Mix foundational papers with recent work for "extends" relations
- Include papers with competing approaches for "conflicts" analysis

### 2. **Settings**
- Use **Claude 3.5 Sonnet** for best cross-paper reasoning
- Start with **Pass 3 disabled** for faster analysis
- Increase max characters for longer papers (up to 30,000)

### 3. **Analysis Workflow**
1. First run: 2 closely related papers
2. Review cross-paper relations quality
3. Add more papers (up to 5) for comprehensive comparison
4. Export results for documentation

### 4. **Interpreting Results**
- Focus on **confidence ≥ 7** for reliable connections
- Read explanation text to understand evidence
- Check if relations match your understanding
- Use low-confidence relations as hypotheses to verify

## 🎯 Use Cases

### Literature Review
- Compare multiple papers in your research area
- Identify how papers build upon each other
- Find gaps where no cross-relations exist

### Approach Comparison
- Upload papers with different solutions to same problem
- Identify "alternative-to" and "conflicts" relations
- Understand trade-offs between approaches

### Research Context
- See how a new paper extends prior work
- Validate claims across multiple papers
- Build a comprehensive problem-solution map

### Citation Analysis
- Understand how papers relate beyond citations
- Find implicit connections not in references
- Identify conceptual overlaps

## 📈 Token Usage

Multi-paper analysis uses more tokens than single-paper mode:

**For 2 papers:**
- Phase 1: ~2× single paper cost (analyzing each paper)
- Phase 2: ~1× single paper cost (cross-paper comparison)
- **Total**: ~3× single paper analysis cost

**For N papers:**
- Phase 1: N × single paper cost
- Phase 2: ~1-2× single paper cost (scales sub-linearly)
- **Total**: (N + 1-2) × single paper cost

## 🐛 Troubleshooting

### No Cross-Paper Relations Found
- Papers may be too dissimilar
- Try papers from closer research domains
- Check if concepts overlap (different terminology?)

### Low Confidence Scores
- Papers may discuss concepts superficially
- Limited explicit connections in paper text
- Consider this useful information (papers are independent)

### Too Many Relations
- System may be finding weak conceptual similarities
- Focus on high-confidence relations (≥ 7)
- Consider more specific papers

### Visualization Cluttered
- Too many papers (reduce to 2-3)
- Too many intra-paper relations (disable Pass 3)
- Export HTML and zoom in

## 🔮 Future Enhancements

Potential features for future versions:
- Paper filtering in visualization (show/hide specific papers)
- Similarity matrix between all papers
- Automatic clustering of related concepts
- Citation network overlay
- Batch processing (10+ papers)
- Summary report generation

## 📝 Example Workflow

```
1. Upload Papers:
   - Paper A: "Focal Loss for Dense Object Detection"
   - Paper B: "Class-Balanced Loss for Long-Tailed Recognition"

2. Analysis:
   Phase 1: Both papers analyzed individually
   Phase 2: Cross-paper relations found:
   - "Focal Loss" [Paper A] extends "Cross-Entropy Loss" [Paper B]
   - "Class Imbalance" [Paper A] same-as "Long-Tailed Distribution" [Paper B]
   - "Re-weighting Strategy" [Paper B] alternative-to "Focal Loss" [Paper A]

3. Visualization:
   - Blue nodes (Paper A) and Red nodes (Paper B)
   - Thick magenta dashed lines show cross-paper connections
   - Clear problem-solution hierarchy maintained

4. Export:
   - JSON for further analysis
   - HTML for presentation/sharing
```

## 📧 Support

For issues specific to multi-paper mode:
- Check that at least 2 papers are uploaded and extracted
- Verify papers are from related domains
- Ensure sufficient API credits for multi-paper analysis
- Review cross-paper relation confidence scores

For general issues, see main README.md.

---

**Happy comparing! 🎉**

