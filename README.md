# 🧠 Research Logic Graph Extractor

An AI-powered application that extracts and visualizes hierarchical logic graphs from research papers using LLMs.

## 🎯 Overview

This tool automatically analyzes research papers (PDF) and generates a **three-level Hierarchical Logic Graph (HLG)** that reveals:
- **Level 3**: Abstract theoretical concepts
- **Level 2**: Mid-level problems and methods with their relations
- **Level 1**: Concrete techniques, equations, and algorithms

## 🚀 Quick Start

### 1. Setup Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate on Windows
venv\Scripts\activate

# Activate on Mac/Linux
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API Key

Create a `.env` file in the project root:

```env
OPENROUTER_API_KEY=your_api_key_here
```

### 4. Run the Application

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

## 📁 Project Structure

```
research-logic-graph/
│
├── app.py                          # Main Streamlit application
├── pdf_extractor.py                # PDF text extraction
├── llm_parser.py                   # LLM API integration
├── graph_builder.py                # Graph construction and visualization
├── requirements.txt                # Python dependencies
├── README.md                       # This file
├── prompts/
│   └── paper_to_logicgraph.txt    # LLM prompt template
└── examples/
    └── BETag_output.json          # Example output
```

## 🔧 Features

### 📄 Upload & Extract
- Upload research papers in PDF format
- Automatic text extraction
- Text preview functionality

### 🔍 LLM Analysis
- Multiple LLM model support (Claude, GPT-4, Llama)
- Structured prompt engineering
- Automatic JSON parsing and validation

### 🎨 Interactive Visualization
- Color-coded nodes by level
- Interactive graph manipulation
- Edge labels showing relations
- Physics-based layout

### 💾 Export Options
- Download HLG as JSON
- Export interactive graph as HTML
- Export graph structure as JSON

## 🧩 Output Format

```json
{
  "Level3": ["Optimization", "Representation Learning"],
  "Level2": {
    "Problem": ["Unbalanced Dataset", "Sparse Distribution"],
    "Method": ["Reweighted Loss", "Low-rank Approximation"],
    "Relations": [
      {
        "source": "Unbalanced Dataset",
        "target": "Sparse Distribution",
        "relation": "causes"
      },
      {
        "source": "Low-rank Approximation",
        "target": "Sparse Distribution",
        "relation": "mitigates"
      }
    ]
  },
  "Level1": ["LoRA", "Focal Loss"]
}
```

## 🎨 Graph Visualization

- **🔵 Blue nodes**: Level 3 (Abstract theory)
- **🔴 Pink nodes**: Level 2 Problems
- **🟢 Green nodes**: Level 2 Methods
- **⚫ Gray nodes**: Level 1 (Concrete techniques)

## 🔗 Supported Relations

- `causes` - One concept leads to another
- `mitigates` - One concept reduces/solves another
- `enables` - One concept makes another possible
- `correlates` - Concepts are related
- `conflicts` - Concepts contradict
- `is-part-of` - Component relationship

## 🛠️ Configuration

Edit settings in the sidebar:
- **LLM Model**: Choose from supported models
- **Max Characters**: Adjust text processing limit
- **Graph Layout**: Customize visualization parameters

## 📊 Example Usage

1. Upload a research paper PDF
2. Click "Extract Text from PDF"
3. Navigate to "Analysis" tab
4. Click "Analyze Paper with LLM"
5. View results in "Visualization" tab
6. Export data from "Export" tab

## 🔐 API Keys

This project uses OpenRouter for LLM access. Get your API key at:
https://openrouter.ai/

## 📈 Future Extensions

- **Graph Diffusion Mode**: Generate variations of logic graphs
- **Cross-paper Comparison**: Compare multiple papers
- **Ontology Layer**: Standardized concept vocabulary
- **Embedding Layer**: Convert graphs to vectors for clustering

## 🐛 Troubleshooting

### Import Errors
```bash
pip install --upgrade -r requirements.txt
```

### API Key Issues
- Ensure `.env` file exists in project root
- Check API key is valid
- Verify environment variable is loaded

### PDF Extraction Issues
- Ensure PDF is not password-protected
- Try re-uploading the file
- Check file size and format

## 📝 License

MIT License - Feel free to use and modify!

## 🤝 Contributing

Contributions welcome! Please feel free to submit a Pull Request.

## 📧 Support

For issues and questions, please open an issue on GitHub.


