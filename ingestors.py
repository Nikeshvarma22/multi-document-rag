"""
Data Ingestors — Load & Index All Source Types
================================================
Each ingestor handles: loading → metadata extraction → chunking → indexing
This is where your basic RAG gets upgraded with metadata-enriched chunking.
"""

import os
import json
import sqlite3
import hashlib
from datetime import datetime

import pandas as pd
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

import config


def get_embedding_model():
    """Initialize the embedding model (same one you used in your basic RAG)."""
    return OllamaEmbeddings(model=config.EMBEDDING_MODEL)


# ═══════════════════════════════════════════════════════════
# PDF INGESTOR — Extended version of your existing code
# ═══════════════════════════════════════════════════════════

def ingest_pdfs(pdf_dir: str = None) -> FAISS:
    """
    Ingest all PDFs from a directory with rich metadata.
    
    YOUR BASIC RAG:
        loader = PyMuPDFLoader("file.pdf")
        chunks = text_splitter.split_documents(documents)
        vector = FAISS.from_documents(chunks, embedding)
    
    THIS UPGRADE:
        - Ingests ALL PDFs in a folder (not just one)
        - Adds metadata: filename, page_number, date_ingested, doc_type, chunk_id
        - Metadata enables FILTERING during retrieval (huge for production RAG)
    """
    pdf_dir = pdf_dir or config.PDF_DIR
    embedding_model = get_embedding_model()
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    
    all_chunks = []
    pdf_files = [f for f in os.listdir(pdf_dir) if f.lower().endswith(".pdf")]
    
    if not pdf_files:
        print(f"⚠️  No PDFs found in {pdf_dir}")
        return None
    
    for pdf_file in pdf_files:
        pdf_path = os.path.join(pdf_dir, pdf_file)
        print(f"📄 Loading: {pdf_file}")
        
        loader = PyMuPDFLoader(pdf_path)
        documents = loader.load()
        
        # Enrich each document with metadata BEFORE chunking
        for doc in documents:
            doc.metadata.update({
                "source_type": "pdf",
                "file_name": pdf_file,
                "page_number": doc.metadata.get("page", 0) + 1,
                "date_ingested": datetime.now().isoformat(),
                "doc_id": hashlib.md5(pdf_file.encode()).hexdigest()[:8],
            })
        
        chunks = text_splitter.split_documents(documents)
        
        # Add chunk_id to each chunk
        for i, chunk in enumerate(chunks):
            chunk.metadata["chunk_id"] = f"{chunk.metadata['doc_id']}_chunk_{i}"
        
        all_chunks.extend(chunks)
        config.SOURCE_REGISTRY["pdf"].append(pdf_file)
        print(f"   ✅ {len(chunks)} chunks created from {pdf_file}")
    
    if not all_chunks:
        return None
    
    # Create FAISS vector store (same as your code, but with enriched docs)
    vector_store = FAISS.from_documents(
        documents=all_chunks,
        embedding=embedding_model
    )
    
    # Save to disk for persistence
    index_path = os.path.join(config.FAISS_INDEX_DIR, "pdf_index")
    vector_store.save_local(index_path)
    print(f"\n💾 PDF vector store saved → {index_path}")
    print(f"📊 Total: {len(all_chunks)} chunks from {len(pdf_files)} PDFs\n")
    
    return vector_store


# ═══════════════════════════════════════════════════════════
# SQL INGESTOR — Index database schema + sample rows
# ═══════════════════════════════════════════════════════════

def ingest_sql(db_path: str = None) -> dict:
    """
    Index a SQLite database for natural-language querying.
    
    Instead of vectorizing raw SQL data (wasteful), we:
    1. Extract schema info (table names, columns, types)
    2. Sample a few rows per table for context
    3. Store as structured metadata the LLM can use to WRITE SQL queries
    
    This is how production Text-to-SQL works.
    """
    db_path = db_path or config.SQL_DB_PATH
    
    if not os.path.exists(db_path):
        print(f"⚠️  No database found at {db_path}")
        return None
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]
    
    schema_info = {}
    
    for table in tables:
        # Get column info
        cursor.execute(f"PRAGMA table_info({table});")
        columns = cursor.fetchall()
        col_details = [
            {"name": col[1], "type": col[2], "nullable": not col[3], "primary_key": bool(col[5])}
            for col in columns
        ]
        
        # Get row count
        cursor.execute(f"SELECT COUNT(*) FROM {table};")
        row_count = cursor.fetchone()[0]
        
        # Sample 3 rows for context
        cursor.execute(f"SELECT * FROM {table} LIMIT 3;")
        sample_rows = cursor.fetchall()
        col_names = [col[1] for col in columns]
        
        schema_info[table] = {
            "columns": col_details,
            "column_names": col_names,
            "row_count": row_count,
            "sample_rows": [dict(zip(col_names, row)) for row in sample_rows],
        }
        
        config.SOURCE_REGISTRY["sql"].append(table)
        print(f"🗄️  Indexed table: {table} ({row_count} rows, {len(col_details)} columns)")
    
    conn.close()
    
    print(f"\n💾 SQL schema indexed → {len(tables)} tables\n")
    return {"db_path": db_path, "schema": schema_info}


# ═══════════════════════════════════════════════════════════
# JSON INGESTOR — Parse & vectorize structured JSON
# ═══════════════════════════════════════════════════════════

def ingest_json(json_dir: str = None) -> FAISS:
    """
    Ingest JSON files by flattening records into searchable documents.
    
    Handles both:
    - Array of objects: [{"name": "...", "value": "..."}, ...]
    - Nested objects: {"key": {"nested_key": "value"}}
    """
    json_dir = json_dir or config.JSON_DIR
    embedding_model = get_embedding_model()
    
    all_docs = []
    json_files = [f for f in os.listdir(json_dir) if f.lower().endswith(".json")]
    
    if not json_files:
        print(f"⚠️  No JSON files found in {json_dir}")
        return None
    
    for json_file in json_files:
        json_path = os.path.join(json_dir, json_file)
        print(f"📋 Loading: {json_file}")
        
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        records = data if isinstance(data, list) else [data]
        
        for i, record in enumerate(records):
            # Flatten the record into readable text
            text_parts = []
            metadata = {
                "source_type": "json",
                "file_name": json_file,
                "record_index": i,
                "date_ingested": datetime.now().isoformat(),
            }
            
            for key, value in record.items():
                if isinstance(value, (dict, list)):
                    text_parts.append(f"{key}: {json.dumps(value, indent=2)}")
                else:
                    text_parts.append(f"{key}: {value}")
                    # Store simple values as filterable metadata
                    if isinstance(value, (str, int, float)):
                        metadata[f"field_{key}"] = str(value)
            
            doc = Document(
                page_content="\n".join(text_parts),
                metadata=metadata
            )
            all_docs.append(doc)
        
        config.SOURCE_REGISTRY["json"].append(json_file)
        print(f"   ✅ {len(records)} records indexed from {json_file}")
    
    if not all_docs:
        return None
    
    vector_store = FAISS.from_documents(
        documents=all_docs,
        embedding=embedding_model
    )
    
    index_path = os.path.join(config.FAISS_INDEX_DIR, "json_index")
    vector_store.save_local(index_path)
    print(f"\n💾 JSON vector store saved → {index_path}")
    print(f"📊 Total: {len(all_docs)} records from {len(json_files)} files\n")
    
    return vector_store


# ═══════════════════════════════════════════════════════════
# CSV INGESTOR — Index CSV/Excel for pandas querying
# ═══════════════════════════════════════════════════════════

def ingest_csv(csv_dir: str = None) -> dict:
    """
    Index CSV files by storing schema + sample data.
    
    Similar to SQL: we don't vectorize every row.
    Instead, we store metadata so the LLM can write pandas code.
    Also creates a small vectorized summary for semantic search.
    """
    csv_dir = csv_dir or config.CSV_DIR
    embedding_model = get_embedding_model()
    
    csv_info = {}
    summary_docs = []
    csv_files = [f for f in os.listdir(csv_dir) if f.lower().endswith((".csv", ".xlsx"))]
    
    if not csv_files:
        print(f"⚠️  No CSV/Excel files found in {csv_dir}")
        return None
    
    for csv_file in csv_files:
        csv_path = os.path.join(csv_dir, csv_file)
        print(f"📊 Loading: {csv_file}")
        
        if csv_file.endswith(".xlsx"):
            df = pd.read_excel(csv_path)
        else:
            df = pd.read_csv(csv_path)
        
        # Store file info
        col_info = []
        for col in df.columns:
            col_info.append({
                "name": col,
                "dtype": str(df[col].dtype),
                "non_null": int(df[col].notna().sum()),
                "unique_values": int(df[col].nunique()),
                "sample_values": [str(v) for v in df[col].dropna().head(3).tolist()]
            })
        
        csv_info[csv_file] = {
            "path": csv_path,
            "columns": col_info,
            "column_names": list(df.columns),
            "row_count": len(df),
            "shape": df.shape,
        }
        
        # Create a text summary for vector search
        summary = f"CSV File: {csv_file}\n"
        summary += f"Rows: {len(df)}, Columns: {len(df.columns)}\n"
        summary += f"Column names: {', '.join(df.columns)}\n"
        summary += f"Sample data:\n{df.head(3).to_string()}"
        
        summary_docs.append(Document(
            page_content=summary,
            metadata={
                "source_type": "csv",
                "file_name": csv_file,
                "row_count": len(df),
                "date_ingested": datetime.now().isoformat(),
            }
        ))
        
        config.SOURCE_REGISTRY["csv"].append(csv_file)
        print(f"   ✅ {len(df)} rows, {len(df.columns)} columns indexed")
    
    # Vectorize summaries for routing
    if summary_docs:
        vector_store = FAISS.from_documents(summary_docs, embedding_model)
        index_path = os.path.join(config.FAISS_INDEX_DIR, "csv_index")
        vector_store.save_local(index_path)
    
    print(f"\n💾 CSV metadata indexed → {len(csv_files)} files\n")
    return csv_info


# ═══════════════════════════════════════════════════════════
# MASTER INGEST — Run all ingestors at once
# ═══════════════════════════════════════════════════════════

def ingest_all():
    """Run all ingestors and return handles to each data store."""
    print("=" * 60)
    print("🚀 MULTI-DOCUMENT INGESTION PIPELINE")
    print("=" * 60 + "\n")
    
    stores = {}
    
    # PDFs → FAISS vector store
    stores["pdf"] = ingest_pdfs()
    
    # SQL → Schema metadata
    stores["sql"] = ingest_sql()
    
    # JSON → FAISS vector store
    stores["json"] = ingest_json()
    
    # CSV → Schema metadata + summary vectors
    stores["csv"] = ingest_csv()
    
    active = [k for k, v in stores.items() if v is not None]
    print("=" * 60)
    print(f"✅ Ingestion complete! Active sources: {', '.join(active)}")
    print(f"📂 Registered files: {config.SOURCE_REGISTRY}")
    print("=" * 60 + "\n")
    
    return stores


if __name__ == "__main__":
    ingest_all()
