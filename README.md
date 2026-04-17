# HLG Database Extractor

This project is a Streamlit app focused on one workflow:

1. Upload a PDF
2. Extract paper text
3. Build a Hierarchical Logic Graph (HLG) with an LLM
4. Visualize the graph
5. Upload the result to MongoDB

## What It Produces

The extracted HLG uses three levels:

- **Level 3**: problems/challenges
- **Level 2**: formulations/abstractions
- **Level 1**: methods/solutions

Relations are generated between nodes, with confidence and explanations when returned by the parser.

## Current App Scope

The app has been streamlined to **HLG-Database mode only**.

- Main entrypoint: `app.py`
- Active mode module: `modes/hlg_database.py`
- Core pipeline modules:
  - `pdf_extractor.py`
  - `llm_parser.py`
  - `graph_builder.py`
  - `mongo_store.py`

## Requirements

- Python 3.10+ (recommended)
- OpenRouter API key
- Optional: MongoDB for persistence

Install dependencies:

```bash
pip install -r requirements.txt
```

## Environment Variables

Copy `.env.example` to `.env` and fill values:

```env
OPENROUTER_API_KEY=your_openrouter_key
MONGODB_URI=your_mongodb_connection_string
MONGODB_DB=research_logic_graph
```

Notes:
- `OPENROUTER_API_KEY` is required for LLM analysis.
- MongoDB variables are only required if you want to upload HLGs to DB.

## Run

```bash
streamlit run app.py
```

Default local URL: `http://localhost:8501`

## In-App Workflow

The UI is split into 4 tabs:

- **Upload PDF**: upload and extract section-aware text
- **Analysis**: run LLM parsing into HLG JSON
- **Visualization**: render interactive graph and summary stats
- **Upload to DB**: persist generated HLG to MongoDB

## Project Structure

```text
.
├── app.py
├── graph_builder.py
├── llm_parser.py
├── mongo_store.py
├── pdf_extractor.py
├── requirements.txt
├── utils.py
├── modes/
│   ├── __init__.py
│   └── hlg_database.py
└── prompts/
```

## Troubleshooting

- **Missing API key / auth errors**
  - Ensure `.env` exists and `OPENROUTER_API_KEY` is set.
- **MongoDB upload unavailable**
  - Ensure `MONGODB_URI` is set and reachable.
- **PDF extraction returns little text**
  - File may be image-based or protected; try another PDF.
- **Graph not shown**
  - Complete Analysis tab first so `hlg_data` exists.

## License

MIT
