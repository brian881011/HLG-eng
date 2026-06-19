# Research Logic Graph Extractor

Research Logic Graph Extractor is a Streamlit app for turning research papers and related documents into Hierarchical Logic Graphs (HLGs). It extracts document text, asks an LLM to identify research problems, formulations, methods, and relations, then visualizes or reuses those structures for cross-paper analysis, collaboration ideas, assessment, and proposal generation.

## What The App Produces

The core output is an HLG JSON object with:

- **Level 3** nodes for research problems, challenges, goals, or open questions.
- **Level 2** nodes for formulations, abstractions, frameworks, or models.
- **Level 1** nodes for methods, algorithms, techniques, or concrete solutions.
- **Relations** between nodes, including relation type, confidence, explanation, and source evidence when returned by the LLM.
- **Optional inferred context** from Pass 3, shown separately from text-grounded nodes and relations.

## Main Workflows

The app is launched from `app.py` and exposes several modes from the sidebar/radio selector:

- **Single Paper Mode**: load an existing HLG JSON or hierarchy schema, upload one PDF, run HLG analysis, visualize the graph, export JSON, generate a proposal, and customize prompts.
- **Single-upload**: streamlined one-PDF flow for PDF extraction, HLG generation, visualization, and MongoDB upload.
- **Single-dashboard**: browse saved single-paper HLG records from MongoDB.
- **Multi-upload**: upload multiple PDFs, build an HLG for each paper, discover cross-paper relations, visualize the combined graph, and save the result to MongoDB.
- **Embedding Mode**: load HLG JSON data, generate node embeddings, and explore 2D/3D semantic structure.
- **Collaboration Proposals**: generate collaboration proposal documents from cross-researcher analysis data.
- **Assessment Mode**: assess a document or generated proposal against custom criteria.
- **Baseline Mode**: generate a research proposal directly from a PDF or TXT source document.
- **Cross-Idea Mode**: upload several papers, build per-paper HLGs, find pairwise cross-paper relations, and generate a research idea with feasibility assessment.

Some mode names in `app.py` are historical or experimental. If the app fails on startup with `ModuleNotFoundError` from `modes.__init__`, restore the missing mode module or remove that import from `modes/__init__.py` and `app.py`.

## Analysis Pipeline

1. **Extract text** from PDFs with `pdf_extractor.py`, using section-aware extraction and configurable character limits.
2. **Parse concepts** with `LLMParser.parse_paper()` and `prompts/paper_to_logicgraph.txt`.
3. **Find grounded relations** with `prompts/find_relations.txt`.
4. **Optionally infer context** with `prompts/infer_context.txt`.
5. **Build graphs** with `graph_builder.py` using NetworkX and PyVis.
6. **Persist results** with `mongo_store.py` when MongoDB is configured.

## Requirements

- Python 3.10+ recommended.
- An OpenAI-compatible LLM API key.
- Optional MongoDB connection for database upload and dashboard modes.
- Machine-readable PDFs. Scanned/image-only PDFs need OCR before upload.

Install dependencies:

```bash
pip install -r requirements.txt
```

On Windows, you can use the included setup script instead:

```bat
setup.bat
```

This creates `venv`, activates it, upgrades `pip`, and installs `requirements.txt`.

## Configuration

Copy `.env.example` to `.env` and fill in the values you need:

```env
LLM_API_KEY=your_provider_key
LLM_API_BASE_URL=https://www.highland-api.top/v1
LLM_MODEL=gpt-4o

# Optional fallbacks
ANTHROPIC_API_KEY=
OPENROUTER_API_KEY=

# Optional MongoDB persistence
MONGODB_URI=
MONGODB_DB=research_logic_graph
```

API key lookup order is `LLM_API_KEY`, then `ANTHROPIC_API_KEY`, then `OPENROUTER_API_KEY`. The default API base URL is `https://www.highland-api.top/v1`, and the default model is `gpt-4o`. You can also choose a model from the app sidebar.

## Run

```bash
streamlit run app.py
```

On Windows, after running `setup.bat` once, launch the app with:

```bat
run.bat
```

`run.bat` activates `venv` and starts `streamlit run app.py`.

The default local URL is `http://localhost:8501`.

To smoke-test the configured LLM endpoint without launching Streamlit:

```bash
python test_api.py --model gpt-4o
```

## Prompt Templates

Prompt files live in `prompts/` and can be edited directly:

- `paper_to_logicgraph.txt`: paper-to-HLG node extraction.
- `find_relations.txt`: grounded relation extraction.
- `infer_context.txt`: optional contextual inference.
- `cross_paper_relations.txt`: relation discovery across papers.
- `cross_researcher_relations.txt`: relation discovery across researchers or research profiles.
- `evaluate_hlg.txt`: HLG quality assessment.
- `discover_hierarchy.txt`: hierarchy schema discovery.

Single Paper Mode also includes an in-app prompt customization tab for prompt experiments during a Streamlit session.

## Project Structure

```text
.
├── app.py                         # Streamlit entry point and mode selector
├── llm_parser.py                  # LLM calls, JSON parsing, relation/proposal helpers
├── pdf_extractor.py               # PDF text extraction and metadata helpers
├── graph_builder.py               # NetworkX/PyVis graph construction
├── visualizations.py              # Shared visualization helpers
├── mongo_store.py                 # MongoDB persistence helpers
├── utils.py                       # Session state, styling, model options, UI helpers
├── test_api.py                    # CLI LLM API smoke test
├── setup.bat                      # Windows setup script
├── run.bat                        # Windows launch script
├── modes/                         # Streamlit mode renderers
├── prompts/                       # Editable LLM prompt templates
├── requirements.txt
└── .env.example
```

## Troubleshooting

- **App fails on startup with missing `modes.*` imports**: check `modes/__init__.py` against files that actually exist under `modes/`. Remove stale imports or restore the missing modules.
- **Missing API key or authentication errors**: ensure `.env` exists and one of `LLM_API_KEY`, `ANTHROPIC_API_KEY`, or `OPENROUTER_API_KEY` is set.
- **Wrong endpoint or model errors**: verify `LLM_API_BASE_URL` and choose a provider-supported model in the sidebar or `LLM_MODEL`.
- **MongoDB upload/dashboard unavailable**: set `MONGODB_URI` and confirm the database is reachable.
- **PDF extraction returns little text**: the PDF may be scanned, protected, or image-based. Run OCR first or try another PDF.
- **Graph is empty or missing**: complete the analysis step first and confirm the LLM returned valid HLG JSON.

## License

MIT
