# 🚀 Quick Start Guide

## ✅ Setup Complete!

All dependencies have been installed and tested successfully. The application is ready to run!

## 📋 Running the Application

### Option 1: Using the Run Script (Recommended)

Simply double-click `run.bat` in the project folder, or run:

```bash
run.bat
```

### Option 2: Manual Start

1. **Activate the virtual environment:**
   ```bash
   venv\Scripts\activate
   ```

2. **Run the Streamlit app:**
   ```bash
   streamlit run app.py
   ```

3. The application will open automatically in your browser at `http://localhost:8501`

## 🔑 API Key Configuration

✅ Your `.env` file is already configured with the OPENROUTER_API_KEY.

If you need to update it:
1. Open `.env` in a text editor
2. Update the line: `OPENROUTER_API_KEY=your_new_key_here`

## 📖 How to Use

### Step 1: Upload a PDF
- Go to the **Upload** tab
- Click "Choose a PDF file" and select your research paper
- Click "Extract Text from PDF"

### Step 2: Analyze with LLM
- Navigate to the **Analysis** tab
- Select your preferred LLM model (Claude 3.5 Sonnet recommended)
- Click "Analyze Paper with LLM"
- Wait for the analysis to complete (1-2 minutes)

### Step 3: Visualize the Graph
- Go to the **Visualization** tab
- Interact with the graph:
  - Drag nodes to rearrange
  - Zoom in/out with mouse wheel
  - Click nodes to see details

### Step 4: Export Results
- Navigate to the **Export** tab
- Download:
  - **HLG JSON**: Hierarchical logic graph data
  - **Interactive Graph HTML**: Standalone visualization
  - **Graph Structure JSON**: Network structure data

## 🎨 Understanding the Visualization

### Node Colors:
- 🔵 **Blue**: Level 3 (Abstract theoretical concepts)
- 🔴 **Pink**: Level 2 Problems
- 🟢 **Green**: Level 2 Methods/Solutions
- ⚫ **Gray**: Level 1 (Concrete techniques & algorithms)

### Edge Labels:
- **causes**: One concept leads to another
- **mitigates**: Solves or reduces a problem
- **enables**: Makes something possible
- **correlates**: Related concepts
- **conflicts**: Contradictory concepts
- **is-part-of**: Component relationship

## ⚙️ Configuration Options

### In the Sidebar:
- **LLM Model**: Choose from Claude, GPT-4, or Llama models
- **Max Characters**: Adjust processing limit (5,000 - 30,000)

## 🧪 Testing

To verify your setup at any time:

```bash
venv\Scripts\python.exe test_setup.py
```

## 📁 Project Structure

```
research-logic-graph/
├── app.py                    # Main Streamlit application
├── pdf_extractor.py          # PDF text extraction
├── llm_parser.py             # LLM API integration
├── graph_builder.py          # Graph construction
├── requirements.txt          # Python dependencies
├── .env                      # API keys (DO NOT SHARE)
├── prompts/
│   └── paper_to_logicgraph.txt
├── examples/
│   └── BETag_output.json    # Example output
├── venv/                     # Virtual environment
└── test_setup.py            # Setup verification script
```

## 🐛 Troubleshooting

### Application won't start
```bash
# Reinstall dependencies
venv\Scripts\python.exe -m pip install -r requirements.txt
```

### API errors
- Check your `.env` file has a valid OPENROUTER_API_KEY
- Verify you have API credits available at https://openrouter.ai

### PDF extraction fails
- Ensure PDF is not password-protected
- Try a different PDF file
- Check file size (very large PDFs may need chunking)

### Graph visualization issues
- Refresh the browser
- Try a different browser (Chrome/Edge recommended)
- Clear browser cache

## 🆘 Getting Help

1. Run the test script: `venv\Scripts\python.exe test_setup.py`
2. Check the console output for error messages
3. Verify all dependencies are installed correctly

## 🎯 Next Steps

1. Try the example: Upload a research paper and analyze it
2. Experiment with different LLM models
3. Export your graphs for presentations
4. Adjust the prompt template in `prompts/paper_to_logicgraph.txt` for custom analysis

---

**Enjoy using the Research Logic Graph Extractor! 🧠**


