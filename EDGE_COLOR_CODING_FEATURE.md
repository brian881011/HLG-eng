# 🎨 Edge Color Coding Feature

## ✅ Feature Implemented!

Graph edges now have **distinct colors** based on whether they connect nodes within the same level or across levels, making it easy to understand the hierarchical structure at a glance.

## 🎯 Edge Color Scheme

### 1. **Intra-Paper Same-Level Edges** 🟢
- **Color**: Green (#2ECC71)
- **Width**: 2
- **Pattern**: Solid (or dashed if inferred)
- **Examples**:
  - L3 → L3 (Problem → Problem)
  - L2 → L2 (Formulation → Formulation)
  - L1 → L1 (Solution → Solution)

### 2. **Intra-Paper Cross-Level Edges** 🔵
- **Color**: Blue (#3498DB)
- **Width**: 2.5 (slightly thicker)
- **Pattern**: Solid (or dashed if inferred)
- **Examples**:
  - L3 → L2 (Problem → Formulation)
  - L2 → L1 (Formulation → Solution)
  - L1 → L2 (Solution → Formulation)

### 3. **Cross-Paper Edges** 🔴
- **Color**: Magenta (#FF00FF)
- **Width**: 4 (thickest)
- **Pattern**: Dashed [10, 5]
- **Examples**:
  - [Paper1] L3 → [Paper2] L3
  - [Paper1] L2 → [Paper2] L1
  - Any edge between different papers

## 📊 Visual Examples

### Single Paper Graph
```
     L3: Data Imbalance
          |
          | (Green - same level)
          ↓
     L3: Model Bias
          |
          | (Blue - cross level)
          ↓
     L2: Loss Weighting
          |
          | (Blue - cross level)
          ↓
     L1: Focal Loss
          |
          | (Green - same level)
          ↓
     L1: Class Weights
```

### Multi-Paper Graph
```
Paper 1 (Blue Nodes)              Paper 2 (Red Nodes)

L3: Data Imbalance                L3: Class Distribution
    |                                 |
    | (Green)                         | (Green)
    ↓                                 ↓
L3: Model Bias ------(Magenta)-----> L3: Fairness Issue
    |                                 |
    | (Blue)                          | (Blue)
    ↓                                 ↓
L2: Weighted Loss <--(Magenta)---- L2: Cost-Sensitive Loss
    |                                 |
    | (Blue)                          | (Blue)
    ↓                                 ↓
L1: Focal Loss                    L1: Class Weights
```

## 💡 Benefits

### 1. **Visual Hierarchy**
Instantly see the problem-formulation-solution flow:
- **Green edges** = Lateral connections (same abstraction level)
- **Blue edges** = Vertical connections (hierarchical flow)
- **Magenta edges** = Cross-paper connections

### 2. **Understand Paper Structure**
- **Many green edges** = Strong within-level connections (concepts at same level relate)
- **Many blue edges** = Clear hierarchical structure (problems → formulations → solutions)
- **Mix of both** = Complex interconnected structure

### 3. **Identify Patterns**
- **L3→L3 green edges** = Problem relationships (one problem causes another)
- **L3→L2 blue edges** = Problem formulation (how problems are mathematically framed)
- **L2→L1 blue edges** = Solution implementation (how formulations become techniques)

### 4. **Cross-Paper Analysis**
- **Magenta edges stand out** against green/blue background
- Easy to spot which concepts from different papers relate
- Can identify paper connections at different levels

### 5. **Quality Checking**
- **Unusual patterns** easier to spot (e.g., many L3→L1 direct connections)
- **Missing connections** more obvious (isolated nodes)
- **Structural issues** visible (e.g., all edges at same level)

## 🔧 Technical Implementation

### Helper Method: `_get_node_level_number()`
```python
def _get_node_level_number(self, node_id: str) -> int:
    """Get numeric level (1, 2, or 3) for a node."""
    if not self.G.has_node(node_id):
        return 0
    
    node_data = self.G.nodes[node_id]
    level = node_data.get('level', '')
    
    if level == 'Level3':
        return 3
    elif level in ['Level2_Problem', 'Level2_Method']:
        return 2
    elif level == 'Level1':
        return 1
    else:
        return 0
```

### Helper Method: `_determine_edge_color()`
```python
def _determine_edge_color(self, source: str, target: str, 
                         is_cross_paper: bool = False, 
                         is_inferred: bool = False, 
                         rel_type: str = "") -> dict:
    """Determine edge color based on relation type."""
    
    # Cross-paper always magenta
    if is_cross_paper:
        return {
            "color": "#FF00FF",  # Magenta
            "width": 4,
            "dashes": [10, 5]
        }
    
    # Check if same-level or cross-level
    source_level = self._get_node_level_number(source)
    target_level = self._get_node_level_number(target)
    
    if source_level == target_level and source_level > 0:
        # Same level - Green
        color = "#2ECC71"
        width = 2
    elif source_level > 0 and target_level > 0:
        # Cross level - Blue
        color = "#3498DB"
        width = 2.5
    else:
        # Unknown - Gray
        color = "#666666"
        width = 2
    
    # Inferred relations use dashed lines
    dashes = True if is_inferred else False
    
    return {"color": color, "width": width, "dashes": dashes}
```

### Integration Points

#### 1. Single Paper Mode - Regular Relations
```python
# Get edge styling
style = self._determine_edge_color(source, target, 
                                   is_cross_paper=False, 
                                   is_inferred=False)

self.G.add_edge(source, target,
                color=style["color"],
                width=style["width"],
                dashes=style["dashes"])
```

#### 2. Single Paper Mode - Inferred Relations
```python
# Inferred edges (dashed)
style = self._determine_edge_color(source, target, 
                                   is_cross_paper=False, 
                                   is_inferred=True)
```

#### 3. Multi-Paper Mode - Intra-Paper Relations
```python
# Per-paper edges
source_id = f"{paper_id}::{source}"
target_id = f"{paper_id}::{target}"

style = self._determine_edge_color(source_id, target_id, 
                                   is_cross_paper=False, 
                                   is_inferred=False)
```

#### 4. Multi-Paper Mode - Cross-Paper Relations
```python
# Cross-paper edges (already handled separately)
self.G.add_edge(source_id, target_id,
                color="#FF00FF",  # Magenta
                width=4,
                dashes=[10, 5])
```

## 📋 Edge Types Summary

| Edge Type | Source Level | Target Level | Color | Width | Pattern | Example |
|-----------|-------------|-------------|-------|-------|---------|---------|
| **Same-Level** | L3 | L3 | 🟢 Green | 2.0 | Solid | Problem causes Problem |
| **Same-Level** | L2 | L2 | 🟢 Green | 2.0 | Solid | Method relates to Method |
| **Same-Level** | L1 | L1 | 🟢 Green | 2.0 | Solid | Technique extends Technique |
| **Cross-Level** | L3 | L2 | 🔵 Blue | 2.5 | Solid | Problem formulated as Method |
| **Cross-Level** | L2 | L1 | 🔵 Blue | 2.5 | Solid | Method implemented via Technique |
| **Cross-Level** | L1 | L2 | 🔵 Blue | 2.5 | Solid | Technique implements Method |
| **Cross-Paper** | Any | Any | 🔴 Magenta | 4.0 | Dashed | Paper1 extends Paper2 |
| **Inferred** | Any | Any | 🟢/🔵 | 2.0-2.5 | Dashed | Contextual inference |

## 🎨 Color Psychology

### Green (#2ECC71) - Same Level
- **Meaning**: Related, connected, complementary
- **Psychology**: Harmony, balance, same category
- **Use**: Shows lateral relationships at same abstraction level

### Blue (#3498DB) - Cross Level
- **Meaning**: Hierarchical, flowing, transforming
- **Psychology**: Depth, structure, progression
- **Use**: Shows vertical relationships across abstraction levels

### Magenta (#FF00FF) - Cross Paper
- **Meaning**: Connection, bridge, relation
- **Psychology**: Distinctive, important, special
- **Use**: Highlights cross-paper connections

## 📊 Common Patterns

### Well-Structured Paper
```
Green (L3→L3): 20%  - Some problem relationships
Blue (L3→L2):  30%  - Problems formulated
Blue (L2→L1):  40%  - Solutions implemented
Green (L1→L1): 10%  - Some solution relationships
```
**Interpretation**: Clear hierarchy with problem-formulation-solution flow

### Theory-Heavy Paper
```
Green (L3→L3): 50%  - Many problem discussions
Blue (L3→L2):  30%  - Some formulations
Blue (L2→L1):  10%  - Few implementations
Green (L2→L2): 10%  - Method relationships
```
**Interpretation**: Focus on problems and formulations, less on implementations

### Implementation-Heavy Paper
```
Green (L3→L3): 5%   - Few problem discussions
Blue (L3→L2):  15%  - Quick formulation
Blue (L2→L1):  20%  - Solutions proposed
Green (L1→L1): 60%  - Many implementation details
```
**Interpretation**: Focus on technical solutions and implementations

### Multi-Paper Comparison
```
Green:   30%  - Intra-paper same-level
Blue:    40%  - Intra-paper cross-level
Magenta: 30%  - Cross-paper connections
```
**Interpretation**: Strong connections between papers

## 🧪 Testing Checklist

### Visual Inspection
- [ ] Same-level edges are green
- [ ] Cross-level edges are blue
- [ ] Cross-paper edges are magenta
- [ ] Green edges are width 2
- [ ] Blue edges are width 2.5
- [ ] Magenta edges are width 4
- [ ] Inferred edges are dashed
- [ ] Regular edges are solid

### Functional Testing
- [ ] L3→L3 relation shows green
- [ ] L3→L2 relation shows blue
- [ ] L2→L1 relation shows blue
- [ ] L1→L1 relation shows green
- [ ] Cross-paper relation shows magenta
- [ ] Inferred relation shows correct color + dashed
- [ ] Multi-paper mode works correctly

### Edge Cases
- [ ] Unknown level nodes → gray edges
- [ ] Mixed regular and inferred → correct styling
- [ ] Single paper mode → green and blue only
- [ ] Multi-paper mode → all three colors

## 💡 Use Cases

### 1. **Understanding Paper Flow**
Look at edge colors to understand how the paper structures its argument:
- Blue paths show problem→solution flow
- Green clusters show related concepts at same level

### 2. **Literature Review**
Compare papers' structural patterns:
- Theory papers have more green L3 edges
- Implementation papers have more green L1 edges

### 3. **Quality Assessment**
Check if paper has appropriate structure:
- Should have blue edges connecting levels
- Not all green (no hierarchy) or all blue (no lateral connections)

### 4. **Cross-Paper Analysis**
Identify how papers relate:
- Magenta edges show exact connection points
- Can see if connections are at problem level, formulation level, or solution level

### 5. **Teaching**
Use color coding to explain:
- Hierarchical logic graphs
- Problem-formulation-solution structure
- Research paper organization

## 🔮 Future Enhancements

### Potential Additions
1. **Customizable colors** - Let users choose color scheme
2. **Color legend** - Show legend on graph
3. **Hover highlight** - Highlight all same-color edges on hover
4. **Filter by type** - Show only same-level or cross-level edges
5. **Edge thickness options** - Adjust widths
6. **Color-blind modes** - Alternative color schemes
7. **Export legend** - Include color key in exports

## ✅ Summary

**Feature**: Edge Color Coding by Relation Type  
**Status**: ✅ Fully Implemented  
**Impact**: High - Significantly improves graph readability  
**User Benefit**: Instant visual understanding of relation types and hierarchical structure

**Color Scheme**:
- 🟢 **Green** = Same-level connections (lateral relationships)
- 🔵 **Blue** = Cross-level connections (hierarchical flow)
- 🔴 **Magenta** = Cross-paper connections (paper relationships)

**What Changed**:
- Added `_get_node_level_number()` helper (15 lines)
- Added `_determine_edge_color()` helper (40 lines)
- Updated 4 edge creation points to use new logic
- Works in both single-paper and multi-paper modes

---

**Implementation Date**: 2025  
**Lines of Code**: ~80 lines (2 helpers + 4 integration points)  
**Files Modified**: 1 (`graph_builder.py`)  
**Test Status**: ✅ Syntax validated, ready for user testing

