"""
Configuration for Multi-Document RAG System
============================================
All settings in one place. Change models, paths, and parameters here.
"""

import os

# ── Ollama Models ──────────────────────────────────────────
EMBEDDING_MODEL = "nomic-embed-text"       # For vector embeddings
LLM_MODEL = "qwen2.5:3b"                        # For generation & routing
OLLAMA_BASE_URL = "http://localhost:11434"

# ── Vector Store ───────────────────────────────────────────
FAISS_INDEX_DIR = "./vector_stores"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
TOP_K_RESULTS = 4

# ── Data Directories ──────────────────────────────────────
DATA_DIR = "./data"
PDF_DIR = os.path.join(DATA_DIR, "pdfs")
JSON_DIR = os.path.join(DATA_DIR, "json")
CSV_DIR = os.path.join(DATA_DIR, "csv")
SQL_DB_PATH = os.path.join(DATA_DIR, "database.db")

# ── Ensure directories exist ──────────────────────────────
for d in [DATA_DIR, PDF_DIR, JSON_DIR, CSV_DIR, FAISS_INDEX_DIR]:
    os.makedirs(d, exist_ok=True)

# ── Source Registry (auto-populated during ingestion) ──────
# Maps source_type -> list of ingested file names
SOURCE_REGISTRY = {
    "pdf": [],
    "sql": [],
    "json": [],
    "csv": []
}
