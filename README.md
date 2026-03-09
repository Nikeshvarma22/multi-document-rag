# 🧠 Multi-Document RAG System with Intelligent Query Routing

A production-grade Retrieval-Augmented Generation system that intelligently routes queries across **PDFs**, **SQL databases**, **JSON files**, and **CSV spreadsheets** — with metadata-enriched chunking, hybrid search, and source-cited responses.

> Built as a portfolio project demonstrating AI Engineering skills: RAG architecture, multi-source data integration, Text-to-SQL, and LLM-powered query routing.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![LangChain](https://img.shields.io/badge/LangChain-0.2+-green)
![Ollama](https://img.shields.io/badge/LLM-Ollama-orange)
![FAISS](https://img.shields.io/badge/VectorDB-FAISS-purple)

---

## Architecture

```
User Query
    │
    ▼
┌──────────────────────────────┐
│   LLM-Based Query Router     │ ← Classifies intent & selects source(s)
│   (with keyword fallback)    │
└──────┬────┬────┬────┬────────┘
       │    │    │    │
       ▼    ▼    ▼    ▼
     ┌───┐┌───┐┌────┐┌───┐
     │PDF││SQL││JSON││CSV│     ← Each has its own retrieval strategy
     └─┬─┘└─┬─┘└──┬─┘└─┬─┘
       │    │     │    │
       ▼    ▼     ▼    ▼
┌──────────────────────────────┐
│   Context Aggregator          │ ← Merges results + metadata
└──────────────┬───────────────┘
               ▼
┌──────────────────────────────┐
│   Response Generator (LLM)   │ ← Grounded answer with [Source N] citations
└──────────────────────────────┘
```

## Key Features

| Feature | Description |
|---------|-------------|
| **Intelligent Query Routing** | LLM analyzes each question and routes to the correct data source(s) — single or multi-source |
| **Metadata-Enriched Chunking** | Every chunk carries filename, page number, date, doc_id — enables filtering during retrieval |
| **Hybrid Search (PDF)** | Vector similarity + keyword overlap scoring for better retrieval precision |
| **Text-to-SQL** | Natural language → SQL query generation and execution for database questions |
| **Pandas Code Generation** | Natural language → pandas operations for CSV/spreadsheet analysis |
| **Source Citations** | Every answer includes `[Source N]` references traceable to specific documents/tables |
| **Hallucination Guards** | LLM is explicitly instructed to use ONLY retrieved context — no outside knowledge |
| **Streamlit Web UI** | Interactive demo interface showing routing decisions, citations, and debug info |

## Quick Start

### Prerequisites
- Python 3.10+
- [Ollama](https://ollama.ai) installed and running
- Ollama models pulled:
  ```bash
  ollama pull llama3
  ollama pull nomic-embed-text
  ```

### Setup
```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/multi-doc-rag.git
cd multi-doc-rag

# Install dependencies
pip install -r requirements.txt

# Generate demo data (creates sample PDF, SQL, JSON, CSV)
python setup_demo_data.py

# Run CLI mode
python rag_engine.py

# OR run the web UI
streamlit run app.py
```

## Project Structure

```
multi_doc_rag/
├── config.py              # All settings (models, paths, parameters)
├── ingestors.py           # Data loading & indexing for all 4 source types
├── retrievers.py          # Source-specific retrieval strategies
├── router.py              # LLM-based query routing with keyword fallback
├── rag_engine.py          # Main orchestrator — ties everything together
├── app.py                 # Streamlit web UI for visual demos
├── setup_demo_data.py     # Generates sample data for all sources
├── requirements.txt       # Python dependencies
├── data/                  # Data directory (created on first run)
│   ├── pdfs/              # PDF documents
│   ├── csv/               # CSV/Excel files
│   ├── json/              # JSON files
│   └── database.db        # SQLite database
└── vector_stores/         # FAISS indices (auto-generated)
```

## Example Queries

| Query | Routed To | What Happens |
|-------|-----------|-------------|
| "What are chunking strategies for RAG?" | **PDF** | Vector similarity search on document chunks |
| "What are the top 3 most expensive products?" | **SQL** | LLM generates SQL → executes on SQLite |
| "Which company has the most funding?" | **JSON** | Vector search on flattened JSON records |
| "Average salary by department?" | **CSV** | LLM generates pandas code → executes on DataFrame |
| "Compare tech stacks in the guide vs company data" | **PDF + JSON** | Multi-source retrieval and synthesis |

## How Each Retriever Works

### PDF Retriever
- Documents chunked with `RecursiveCharacterTextSplitter` (1000 chars, 200 overlap)
- Each chunk enriched with metadata: `file_name`, `page_number`, `doc_id`, `date_ingested`
- Retrieval: FAISS vector similarity + keyword overlap boost
- Supports metadata filtering (e.g., only search specific PDFs or page ranges)

### SQL Retriever  
- Schema extracted automatically (table names, column types, sample rows)
- LLM generates SQLite queries from natural language
- Safety: only SELECT queries allowed
- Results formatted as readable text with column headers

### JSON Retriever
- Records flattened into text documents with field-level metadata
- Indexed in FAISS for semantic search
- Metadata fields (e.g., company_name, industry) available for filtering

### CSV Retriever
- Schema + sample data extracted (column names, types, value samples)
- LLM generates pandas code from natural language
- Executed in sandboxed environment
- Results formatted as readable tables

## Using Your Own Data

Replace the demo data with your own:

```python
# Add PDFs → data/pdfs/
# Add CSVs → data/csv/
# Add JSON → data/json/
# SQLite DB → data/database.db

# Then re-ingest
from rag_engine import MultiDocRAG
rag = MultiDocRAG()
rag.ingest()  # Indexes all sources
response = rag.query("Your question here")
```

## Tech Stack

- **LLM**: Ollama (llama3) — runs locally, no API costs
- **Embeddings**: nomic-embed-text via Ollama
- **Vector Store**: FAISS (Meta's similarity search library)
- **Framework**: LangChain for document processing
- **Database**: SQLite for SQL demo
- **Data Processing**: pandas for CSV analysis
- **Web UI**: Streamlit
- **PDF Processing**: PyMuPDF

## What I Learned Building This

1. **Metadata is everything** — Raw text in a vector DB is a toy. Adding file_name, page_number, date makes it production-ready
2. **Routing > Retrieval** — Sending a question to the wrong source gives wrong answers no matter how good your retriever is
3. **Text-to-SQL needs guardrails** — Always restrict to SELECT-only and validate generated queries
4. **Hybrid search beats pure vector** — Keyword overlap scoring on top of vector similarity improves precision significantly
5. **Citations prevent hallucination** — Forcing the LLM to cite [Source N] makes it stick to context

## Future Improvements

- [ ] Add BM25 keyword search (true hybrid retrieval)
- [ ] Implement re-ranking with cross-encoder model
- [ ] Add conversation memory for follow-up questions
- [ ] Evaluation pipeline with RAGAS metrics
- [ ] API endpoint with FastAPI
- [ ] Docker deployment
- [ ] Support for more file types (DOCX, HTML, Markdown)

---

**Built by [Your Name]** | Targeting AI Engineer roles | [LinkedIn](your-link) | [Portfolio](your-link)
