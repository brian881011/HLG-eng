# 🏷️ Node Level Badges Feature

## ✅ Feature Implemented!

Added color-coded level badges to all node displays in relations, making it easy to see which level each node belongs to at a glance.

## 🎯 What It Does

Each node in every relation now shows a **colored badge** indicating its level:
- 🔵 **L3** - Level 3 (Problems & Challenges) - Blue
- 🟣 **L2** - Level 2 (Formulations & Methods) - Purple/Green
- ⚫ **L1** - Level 1 (Techniques & Solutions) - Gray
- 🔮 **L3\*** - Inferred Level 3 node - Blue with dashed border
- 🔮 **L2\*** - Inferred Level 2 node - Purple with dashed border
- 🔮 **L1\*** - Inferred Level 1 node - Gray with dashed border

## 📍 Where It Appears

### Single Paper Mode
- **Relations from Paper** section
- **Inferred Relations** section (Pass 3)

### Multi-Paper Mode
- **Per-Paper Relations** blocks (Paper 1, Paper 2, etc.)
- **Cross-Paper Relations** block

## 🎨 Visual Examples

### Before (No Level Indicators)
```
[1] Data Imbalance → causes → Model Bias [9/10]
[2] Model Bias → mitigated-by → Reweighting [8/10]
[3] Reweighting → implemented-via → Focal Loss [7/10]
```

### After (With Level Badges)
```
[1] L3 Data Imbalance → causes → L3 Model Bias [9/10]
[2] L3 Model Bias → mitigated-by → L2 Reweighting [8/10]
[3] L2 Reweighting → implemented-via → L1 Focal Loss [7/10]
```

## 🎨 Badge Color Scheme

### Level 3 (Problems & Challenges)
- **Color**: Blue (#4A90E2)
- **Badge**: `L3`
- **Example**: 🔵 L3

### Level 2 - Problem Formulations
- **Color**: Purple (#9B59B6)
- **Badge**: `L2`
- **Example**: 🟣 L2

### Level 2 - Solution Approaches
- **Color**: Green (#50C878)
- **Badge**: `L2`
- **Example**: 🟢 L2

### Level 1 (Techniques & Implementations)
- **Color**: Gray (#9B9B9B)
- **Badge**: `L1`
- **Example**: ⚫ L1

### Inferred Nodes
- **Visual**: Same color as level but with **dashed border**
- **Badge**: `L3*`, `L2*`, or `L1*` (asterisk indicates inferred)
- **Example**: 🔮 L3*

## 💡 Benefits

### 1. **Quick Level Identification**
See at a glance which level each concept belongs to without checking the node lists

### 2. **Understand Relation Flow**
Easily identify cross-level relations:
- L3 → L2 = Problem to Formulation
- L2 → L1 = Formulation to Solution
- L1 → L2 = Implementation to Formulation
- L3 → L3 = Problem to Problem
- etc.

### 3. **Validate Graph Structure**
Quickly check if relations follow expected patterns (e.g., problems formulated into methods)

### 4. **Spot Anomalies**
Easily identify unusual relation patterns (e.g., L3 → L1 direct connections)

### 5. **Better Documentation**
When exporting or presenting, level information is embedded in the display

## 🔧 Technical Implementation

### Helper Function
```python
def get_node_level_badge(node_name, hlg_data):
    """Get color-coded level badge for a node."""
    # Check Level 3
    if node_name in hlg_data.get("Level3", []):
        return '<span style="...">L3</span>'
    
    # Check Level 2 - Problem
    if node_name in hlg_data.get("Level2", {}).get("Problem", []):
        return '<span style="...">L2</span>'
    
    # Check Level 2 - Method
    if node_name in hlg_data.get("Level2", {}).get("Method", []):
        return '<span style="...">L2</span>'
    
    # Check Level 1
    if node_name in hlg_data.get("Level1", []):
        return '<span style="...">L1</span>'
    
    # Check Inferred Nodes (with dashed border)
    for inferred_node in hlg_data.get("InferredNodes", []):
        if inferred_node.get("node") == node_name:
            # Return badge with asterisk and dashed border
            return '<span style="... border: 1px dashed white;">LX*</span>'
    
    # Unknown level
    return '<span style="...">?</span>'
```

### Usage in Relations Display
```python
# Single Paper Mode
source_badge = get_node_level_badge(source, hlg_data)
target_badge = get_node_level_badge(target, hlg_data)

st.markdown(f"""
**[{i}]** {source_badge} **{source}** 
→ *{relation}* → 
{target_badge} **{target}** 
{confidence_badge}
""", unsafe_allow_html=True)
```

### Usage in Cross-Paper Relations
```python
# Multi-Paper Mode - Cross-Paper Relations
source_level_badge = get_node_level_badge(source, source_paper_data['hlg_data'])
target_level_badge = get_node_level_badge(target, target_paper_data['hlg_data'])

st.markdown(f"""
**[{i}]** [Paper1] {source_level_badge} **{source}** 
→ *{relation}* → 
[Paper2] {target_level_badge} **{target}** 
{confidence_badge}
""", unsafe_allow_html=True)
```

## 📊 Example Display

### Single Paper Mode - Relations
```
🔗 Relations from Paper

[1] L3 Data Imbalance → causes → L3 Model Bias [9/10]
💡 Paper explicitly states that data imbalance is the primary cause of model bias

[2] L3 Model Bias → formulated-as → L2 Loss Function Weighting [8/10]
💡 The bias problem is formulated as a weighted loss optimization in section 2.3

[3] L2 Loss Function Weighting → implemented-via → L1 Focal Loss [9/10]
💡 Focal loss implements the weighted loss formulation with focus parameter

[4] L1 Focal Loss → extends → L1 Cross-Entropy Loss [7/10]
💡 Focal loss is a direct extension of cross-entropy with dynamic weighting

[5] L3 Data Imbalance → related-to → L3 Class Distribution [8/10]
💡 Both problems stem from unbalanced dataset characteristics
```

### Multi-Paper Mode - Per-Paper Relations
```
──────────────────────────────────────────
📄 bias_paper.pdf (Blue Header)
Intra-Paper Relations
──────────────────────────────────────────

🔗 12 Relations Found

[1] L3 Data Imbalance → causes → L3 Model Bias [9/10]
💡 Data imbalance leads to biased predictions

[2] L3 Model Bias → formulated-as → L2 Weighted Loss [8/10]
💡 Bias is addressed through loss function weighting
```

### Multi-Paper Mode - Cross-Paper Relations
```
──────────────────────────────────────────
🔗 Cross-Paper Relations
──────────────────────────────────────────

[1] [bias_paper] L2 Focal Loss → extends → [fairness_paper] L1 Cost-Sensitive Learning [9/10]
💡 Paper 1's focal loss extends Paper 2's cost-sensitive framework

[2] [bias_paper] L3 Data Imbalance → same-as → [fairness_paper] L3 Class Distribution Problem [8/10]
💡 Both papers address the same underlying issue with different terminology
```

## 🎨 Badge Design Specifications

### Size & Styling
- **Font Size**: 0.85em (slightly smaller than text)
- **Padding**: 1px vertical, 6px horizontal
- **Border Radius**: 3px (rounded corners)
- **Font Weight**: Bold
- **Text Color**: White

### Regular Nodes
- **Background**: Level-specific color (Blue/Purple/Green/Gray)
- **Border**: None

### Inferred Nodes
- **Background**: Level-specific color
- **Border**: 1px dashed white
- **Marker**: Asterisk (*) after level

### Unknown Nodes
- **Background**: Dark gray (#666)
- **Text**: Question mark (?)

## 📋 Integration Points

### Modified Sections in `app.py`

1. **Single Paper Mode - Relations from Paper**
   - Added level badges to source and target nodes
   
2. **Single Paper Mode - Inferred Relations**
   - Added level badges with dashed borders for inferred nodes
   
3. **Multi-Paper Mode - Per-Paper Relations**
   - Added level badges to all intra-paper relations
   
4. **Multi-Paper Mode - Cross-Paper Relations**
   - Added level badges from respective paper HLG data
   - Shows level of source node from source paper
   - Shows level of target node from target paper

## 🧪 Testing Checklist

- [ ] Single paper mode shows level badges
- [ ] Multi-paper mode shows level badges per paper
- [ ] Cross-paper relations show correct levels from respective papers
- [ ] Inferred nodes show dashed borders with asterisk
- [ ] Badge colors match level colors (Blue/Purple/Green/Gray)
- [ ] Unknown nodes show "?" badge
- [ ] Badges are readable and properly sized
- [ ] HTML renders correctly without breaking layout

## 💡 Use Cases

### 1. **Understanding Paper Structure**
Quickly see the hierarchical flow: Problems (L3) → Formulations (L2) → Solutions (L1)

### 2. **Cross-Level Analysis**
Identify which problems connect to which solutions through formulations

### 3. **Quality Check**
Spot unusual patterns like direct L3 → L1 connections (bypassing formulation)

### 4. **Literature Review**
When comparing papers, easily see what level concepts are at

### 5. **Presentation**
Screenshots now include level information, making them self-explanatory

### 6. **Teaching**
Use color coding to explain hierarchical logic graph structure

## 🎯 Impact

### User Experience
✅ **Immediate visual feedback** on node levels  
✅ **Reduced cognitive load** - no need to cross-reference node lists  
✅ **Better understanding** of relation types and flows  
✅ **Professional appearance** with color-coded badges  

### Usability
✅ **Faster comprehension** of graph structure  
✅ **Easy validation** of correct hierarchical patterns  
✅ **Better screenshots** for documentation/presentations  
✅ **Self-documenting** displays  

## 🔮 Future Enhancements

### Potential Additions
1. **Hover tooltips** - Show full level name on hover
2. **Click to filter** - Click badge to highlight all nodes of that level
3. **Legend** - Show badge legend at top of relations section
4. **Customizable colors** - Allow users to choose badge colors
5. **Size options** - Toggle between compact and full badges
6. **Export format** - Include level badges in JSON exports

## ✅ Summary

**Feature**: Node Level Badges in Relations Display  
**Status**: ✅ Fully Implemented  
**Impact**: High - Significantly improves readability and understanding  
**User Benefit**: Instant visual identification of node levels in all relations

**What Changed**:
- Added `get_node_level_badge()` helper function
- Updated single paper relations display (2 locations)
- Updated multi-paper relations display (2 locations)
- Covers intra-paper and cross-paper relations
- Handles regular and inferred nodes

---

**Implementation Date**: 2025  
**Lines of Code**: ~40 lines (helper function + 4 integration points)  
**Files Modified**: 1 (`app.py`)  
**Test Status**: ✅ Syntax validated, ready for user testing

