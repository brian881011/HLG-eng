# 🧪 Multi-Paper Mode Testing Guide

## ✅ Implementation Status: COMPLETE

All files have been successfully implemented and validated for syntax errors.

## 🚀 Quick Start Testing

### Step 1: Start the Application

```bash
# Make sure you're in the project directory
cd "C:\Users\Brian\OneDrive\桌面\北京"

# Activate virtual environment (if not already active)
venv\Scripts\activate

# Run the application
streamlit run app.py
```

The app should open in your browser at `http://localhost:8501`

### Step 2: Test Single Paper Mode (Verify Nothing Broke)

1. Stay on **"📄 Single Paper Mode"** (default)
2. Upload a PDF from the `papers/` folder
3. Extract text
4. Run analysis
5. View visualization
6. Verify everything works as before

### Step 3: Test Multi-Paper Mode (New Feature)

#### Basic Two-Paper Test

1. Click **"📚 Multi-Paper Mode"** at the top
2. Navigate to **"Upload Papers"** tab
3. Upload 2 PDFs (e.g., from `papers/` folder)
4. You should see:
   - Paper 1 with Blue color badge
   - Paper 2 with Red color badge
5. Click **"Extract Text from All Papers"**
6. Verify both papers show "✓ Extracted" status
7. Navigate to **"Analysis"** tab
8. Click **"Analyze All Papers & Find Cross-Paper Relations"**
9. Watch the progress:
   - Phase 1: Individual paper analysis
   - Phase 2: Cross-paper relation finding
10. Review results:
    - **Paper 1 Relations** - All intra-paper relations with confidence scores
    - **Paper 2 Relations** - All intra-paper relations with confidence scores
    - **Cross-paper Relations** - Separate block showing relations between papers
    - Token usage summary (per-paper + cross-paper + total)

#### Visualization Test

1. Navigate to **"Visualization"** tab
2. Verify **Paper Filter Toggles**:
   - Checkboxes for each paper appear at top
   - All papers checked by default
   - Color indicators show under each checkbox
3. Test **All Papers Active**:
   - Graph renders successfully
   - Paper legend shows (Blue for Paper 1, Red for Paper 2)
   - Nodes are color-coded by paper
   - Cross-paper edges are **thick magenta dashed lines**
4. Test **Single Paper Active**:
   - Uncheck Paper 2 (leave only Paper 1 checked)
   - Graph updates to show only Paper 1's nodes and edges
   - Cross-paper edges disappear
   - Statistics update (fewer nodes/edges)
   - Tip changes to "Viewing single paper mode"
5. Test **Toggle Papers**:
   - Check Paper 2 again (both active)
   - Graph returns to showing both papers
   - Cross-paper edges reappear
   - Statistics update back to full graph
6. Hover over nodes to see paper source
7. Hover over cross-paper edges to see relation details

#### Export Test

1. Navigate to **"Export"** tab
2. Download multi-paper JSON
3. Download interactive HTML graph
4. Open HTML file in browser to verify standalone visualization

## 📋 Test Cases

### Test Case 1: Two Related Papers
**Papers**: Choose papers from similar research areas  
**Expected**: 3-5 high-confidence cross-paper relations  
**Example**: Two papers on "bias in ML" should find relations like:
- "Bias Detection" [Paper 1] related-to "Fairness Metrics" [Paper 2]
- "Debiasing Technique" [Paper 1] extends "Preprocessing Method" [Paper 2]

### Test Case 2: Two Unrelated Papers
**Papers**: Choose papers from different domains  
**Expected**: 0-2 low-confidence relations or none  
**Example**: "Computer Vision" + "Natural Language Processing" papers may have minimal connections

### Test Case 3: Three Papers
**Papers**: Upload 3 PDFs  
**Expected**:
- Each paper gets a different color (Blue, Red, Green)
- Cross-paper relations may be between any pair
- Visualization may be more complex but still readable

### Test Case 4: Five Papers (Maximum)
**Papers**: Upload 5 PDFs  
**Expected**:
- Colors: Blue, Red, Green, Purple, Orange
- Phase 1 takes longer (~5 minutes)
- Many cross-paper edges (may be cluttered)

### Test Case 5: Single Paper (Edge Case)
**Papers**: Upload only 1 PDF  
**Expected**: Warning message "Please upload at least 2 papers"

### Test Case 6: Paper Filtering (New Feature)
**Papers**: Upload 2-3 PDFs  
**Actions**:
1. View with all papers active
2. Uncheck all papers except one
3. Toggle papers on/off in different combinations

**Expected**:
- Graph updates dynamically when toggling
- Only active papers' nodes and edges shown
- Cross-paper edges only between active papers
- Statistics update correctly
- At least one paper must be active (warning if all unchecked)
- Tip message changes for single paper view

## 🐛 Common Issues & Solutions

### Issue 1: "No cross-paper relations found"
**Possible Reasons**:
- Papers are too dissimilar
- Papers use different terminology for same concepts
- LLM prioritized quality over quantity

**Solution**: This is normal! Try papers from closer research areas.

### Issue 2: Graph is too cluttered
**Possible Reasons**:
- Too many papers (4-5)
- Papers have many intra-paper relations

**Solutions**:
- Start with 2 papers
- Disable Pass 3 (contextual inference) to reduce edges
- Export HTML and zoom in

### Issue 3: Analysis takes too long
**Possible Reasons**:
- Large papers (20k+ chars)
- Many papers (5)
- Slow LLM model

**Solutions**:
- Reduce max_chars slider in sidebar
- Use faster model (GPT-4o instead of Claude)
- Be patient (5 papers can take 5-7 minutes)

### Issue 4: Token limit exceeded
**Possible Reasons**:
- Papers too long
- Too many papers

**Solutions**:
- Reduce max_chars per paper
- Process fewer papers
- Check API credits

### Issue 5: Cross-paper edges not visible
**Possible Reasons**:
- No cross-paper relations found
- Edges hidden behind other edges

**Solutions**:
- Look for thick magenta dashed lines
- Drag nodes to reveal edges
- Check Analysis tab for cross-paper relations list

## ✅ Success Indicators

### Phase 1 Success
- [ ] All papers show "✓ Extracted"
- [ ] Each paper has HLG data (Level 1, 2, 3 nodes)
- [ ] Token usage displayed per paper
- [ ] No errors in Analysis tab

### Phase 2 Success
- [ ] Cross-paper analysis completes
- [ ] Cross-paper relations displayed (or "No relations found")
- [ ] Confidence scores shown (1-10)
- [ ] Explanations cite both papers
- [ ] Token usage tracked separately

### Visualization Success
- [ ] Graph renders without errors
- [ ] Paper legend displays correctly
- [ ] Node colors match paper colors
- [ ] Cross-paper edges are magenta and dashed
- [ ] Tooltips show paper source

### Export Success
- [ ] JSON downloads successfully
- [ ] JSON contains all paper data + cross-paper relations
- [ ] HTML downloads successfully
- [ ] HTML opens in browser and shows graph

## 📊 Performance Benchmarks

### Expected Timings (with Claude 3.5 Sonnet)
- **Text Extraction (2 papers)**: 5-10 seconds
- **Phase 1 (2 papers)**: 60-90 seconds
- **Phase 2 (cross-paper)**: 30-45 seconds
- **Total (2 papers)**: ~2-3 minutes
- **Visualization**: 3-5 seconds
- **Export**: <1 second

### Expected Token Usage (2 papers, 15k chars each)
- **Phase 1**: ~15,000 tokens (7,500 per paper)
- **Phase 2**: ~5,000 tokens
- **Total**: ~20,000 tokens
- **Cost (Claude 3.5 Sonnet)**: ~$0.10-0.15

## 🎯 Testing Priority

### Priority 1: Critical Path ⭐⭐⭐
1. Upload 2 papers ✓
2. Extract text ✓
3. Run Phase 1 analysis ✓
4. Run Phase 2 analysis ✓
5. View graph ✓

### Priority 2: Core Features ⭐⭐
6. Cross-paper relations display correctly
7. Paper colors distinct and visible
8. Export JSON works
9. Export HTML works
10. Switch between modes works

### Priority 3: Edge Cases ⭐
11. Test with 1 paper (should warn)
12. Test with 5 papers
13. Test with unrelated papers
14. Test with very short papers
15. Test with very long papers

## 📝 Test Report Template

Use this template to report test results:

```markdown
## Test Report: [Date]

### Environment
- OS: Windows 10
- Python Version: 3.x
- Model Used: [Claude 3.5 Sonnet / GPT-4o / etc.]
- Papers Tested: [2 / 3 / 5]

### Test Case: [Brief Description]

#### Papers Used
1. [Paper 1 Name] - [Field/Topic]
2. [Paper 2 Name] - [Field/Topic]

#### Results
- Phase 1 Duration: [X seconds]
- Phase 2 Duration: [X seconds]
- Total Tokens Used: [X]
- Cross-Paper Relations Found: [X]
- Highest Confidence: [X/10]

#### Observations
- [What worked well]
- [What didn't work]
- [Unexpected behavior]

#### Screenshots
[Optional: attach screenshots of graph, relations, etc.]

#### Status
✅ PASS / ❌ FAIL

#### Notes
[Any additional comments]
```

## 🚀 Ready to Test!

Everything is implemented and ready. Start with the Quick Start Testing section above and work through the test cases.

Good luck! 🎉

---

**Questions or Issues?**
- Check the error details in the expander
- Review MULTI_PAPER_MODE.md for detailed usage
- Check IMPLEMENTATION_SUMMARY.md for technical details

