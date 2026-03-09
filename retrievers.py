"""
Retrievers — Source-Specific Retrieval Strategies
===================================================
Each source type gets its own retrieval strategy:
  - PDF:  Hybrid search (vector + keyword) with metadata filtering
  - SQL:  LLM generates SQL query → executes → returns results
  - JSON: Vector similarity on flattened records
  - CSV:  LLM generates pandas code → executes → returns results

This is what makes production RAG different from tutorial RAG.
"""

import os
import json
import sqlite3
import re

import pandas as pd
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.llms import Ollama

import config


def get_llm():
    return Ollama(model=config.LLM_MODEL)


def get_embedding_model():
    return OllamaEmbeddings(model=config.EMBEDDING_MODEL)


# ═══════════════════════════════════════════════════════════
# PDF RETRIEVER — Hybrid search with metadata filtering
# ═══════════════════════════════════════════════════════════

class PDFRetriever:
    """
    YOUR BASIC RAG:
        retriever = vector.as_retriever(search_kwargs={"k": 3})
        docs = retriever.get_relevant_documents(query)
    
    THIS UPGRADE:
        - Hybrid search: vector similarity + keyword matching
        - Metadata filtering: filter by file name, page range, date
        - Re-ranking: score and sort results by relevance
    """
    
    def __init__(self, vector_store: FAISS = None):
        if vector_store:
            self.vector_store = vector_store
        else:
            index_path = os.path.join(config.FAISS_INDEX_DIR, "pdf_index")
            if os.path.exists(index_path):
                self.vector_store = FAISS.load_local(
                    index_path,
                    get_embedding_model(),
                    allow_dangerous_deserialization=True
                )
            else:
                self.vector_store = None
    
    def retrieve(self, query: str, top_k: int = None, filters: dict = None) -> list:
        """
        Retrieve relevant PDF chunks with optional metadata filtering.
        
        Args:
            query: User's question
            top_k: Number of results to return
            filters: Optional dict like {"file_name": "report.pdf", "page_number": 5}
        
        Returns:
            List of dicts with 'content', 'metadata', 'score'
        """
        if not self.vector_store:
            return []
        
        top_k = top_k or config.TOP_K_RESULTS
        
        # Vector similarity search with scores
        results_with_scores = self.vector_store.similarity_search_with_score(
            query, k=top_k * 2  # Fetch extra, then filter
        )
        
        results = []
        for doc, score in results_with_scores:
            # Apply metadata filters if provided
            if filters:
                skip = False
                for key, value in filters.items():
                    if key in doc.metadata and str(doc.metadata[key]) != str(value):
                        skip = True
                        break
                if skip:
                    continue
            
            results.append({
                "content": doc.page_content,
                "metadata": doc.metadata,
                "score": round(float(score), 4),
                "source_type": "pdf"
            })
        
        # Keyword boost: if query words appear in content, boost the score
        query_words = set(query.lower().split())
        for result in results:
            content_words = set(result["content"].lower().split())
            keyword_overlap = len(query_words & content_words) / max(len(query_words), 1)
            # Lower score = better in FAISS (L2 distance), so subtract the boost
            result["score"] = result["score"] - (keyword_overlap * 0.1)
        
        # Sort by score (lower = more relevant for FAISS L2)
        results.sort(key=lambda x: x["score"])
        
        return results[:top_k]


# ═══════════════════════════════════════════════════════════
# SQL RETRIEVER — Natural Language to SQL
# ═══════════════════════════════════════════════════════════

class SQLRetriever:
    """
    Converts natural language questions into SQL queries.
    This is a Text-to-SQL pipeline — a key production skill.
    
    Flow: Question → LLM writes SQL → Execute on SQLite → Return results
    """
    
    def __init__(self, sql_info: dict = None):
        self.sql_info = sql_info
        self.llm = get_llm()
    
    def _build_schema_prompt(self) -> str:
        """Build a schema description for the LLM."""
        if not self.sql_info:
            return ""
        
        schema_text = "DATABASE SCHEMA:\n\n"
        for table, info in self.sql_info["schema"].items():
            schema_text += f"Table: {table}\n"
            schema_text += f"  Columns:\n"
            for col in info["columns"]:
                pk = " (PRIMARY KEY)" if col["primary_key"] else ""
                schema_text += f"    - {col['name']} ({col['type']}{pk})\n"
            schema_text += f"  Row count: {info['row_count']}\n"
            if info["sample_rows"]:
                schema_text += f"  Sample row: {json.dumps(info['sample_rows'][0])}\n"
            schema_text += "\n"
        
        return schema_text
    
    def retrieve(self, query: str) -> list:
        """
        Convert natural language to SQL, execute, and return results.
        """
        if not self.sql_info:
            return []
        
        schema_prompt = self._build_schema_prompt()
        
        sql_generation_prompt = f"""You are a SQL expert. Given the database schema below, 
write a SQLite query to answer the user's question.

{schema_prompt}

RULES:
- Return ONLY the SQL query, nothing else
- Use SQLite syntax
- Do NOT use markdown code blocks
- If the question cannot be answered from this schema, return: NO_MATCH

User Question: {query}

SQL Query:"""
        
        generated_sql = self.llm.invoke(sql_generation_prompt).strip()
        
        # Clean up the response
        generated_sql = generated_sql.replace("```sql", "").replace("```", "").strip()
        
        if "NO_MATCH" in generated_sql:
            return []
        
        # Safety check: only allow SELECT queries
        if not generated_sql.upper().startswith("SELECT"):
            return [{
                "content": f"⚠️ Safety: Only SELECT queries are allowed. Generated: {generated_sql}",
                "metadata": {"source_type": "sql", "query": generated_sql},
                "score": 0,
                "source_type": "sql"
            }]
        
        # Execute the query
        try:
            conn = sqlite3.connect(self.sql_info["db_path"])
            cursor = conn.cursor()
            cursor.execute(generated_sql)
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            conn.close()
            
            # Format results as readable text
            if not rows:
                result_text = "Query returned no results."
            else:
                result_text = f"Query: {generated_sql}\n\n"
                result_text += f"Columns: {', '.join(columns)}\n"
                result_text += f"Results ({len(rows)} rows):\n"
                for row in rows[:20]:  # Limit to 20 rows
                    row_dict = dict(zip(columns, row))
                    result_text += f"  {json.dumps(row_dict)}\n"
            
            return [{
                "content": result_text,
                "metadata": {
                    "source_type": "sql",
                    "generated_query": generated_sql,
                    "row_count": len(rows),
                    "columns": columns,
                },
                "score": 0,
                "source_type": "sql",
                "raw_data": [dict(zip(columns, row)) for row in rows[:20]]
            }]
            
        except Exception as e:
            return [{
                "content": f"SQL execution error: {str(e)}\nGenerated query: {generated_sql}",
                "metadata": {"source_type": "sql", "error": str(e)},
                "score": 0,
                "source_type": "sql"
            }]


# ═══════════════════════════════════════════════════════════
# JSON RETRIEVER — Vector search on structured data
# ═══════════════════════════════════════════════════════════

class JSONRetriever:
    """
    Retrieve from vectorized JSON records.
    Uses the same FAISS approach as PDFs but on flattened JSON.
    """
    
    def __init__(self, vector_store: FAISS = None):
        if vector_store:
            self.vector_store = vector_store
        else:
            index_path = os.path.join(config.FAISS_INDEX_DIR, "json_index")
            if os.path.exists(index_path):
                self.vector_store = FAISS.load_local(
                    index_path,
                    get_embedding_model(),
                    allow_dangerous_deserialization=True
                )
            else:
                self.vector_store = None
    
    def retrieve(self, query: str, top_k: int = None) -> list:
        if not self.vector_store:
            return []
        
        top_k = top_k or config.TOP_K_RESULTS
        results_with_scores = self.vector_store.similarity_search_with_score(query, k=top_k)
        
        results = []
        for doc, score in results_with_scores:
            results.append({
                "content": doc.page_content,
                "metadata": doc.metadata,
                "score": round(float(score), 4),
                "source_type": "json"
            })
        
        return results


# ═══════════════════════════════════════════════════════════
# CSV RETRIEVER — LLM generates pandas code
# ═══════════════════════════════════════════════════════════

class CSVRetriever:
    """
    Converts natural language to pandas operations on CSV data.
    Similar to SQL retriever but for tabular files.
    
    Flow: Question → LLM writes pandas code → Execute → Return results
    """
    
    def __init__(self, csv_info: dict = None):
        self.csv_info = csv_info
        self.llm = get_llm()
    
    def _build_csv_context(self, target_file: str = None) -> str:
        """Build a description of available CSVs for the LLM."""
        if not self.csv_info:
            return ""
        
        context = "AVAILABLE CSV FILES:\n\n"
        for fname, info in self.csv_info.items():
            if target_file and fname != target_file:
                continue
            context += f"File: {fname}\n"
            context += f"  Shape: {info['row_count']} rows x {len(info['columns'])} columns\n"
            context += f"  Columns:\n"
            for col in info["columns"]:
                samples = ", ".join(col["sample_values"][:3])
                context += f"    - {col['name']} (type: {col['dtype']}, samples: {samples})\n"
            context += "\n"
        
        return context
    
    def _find_best_csv(self, query: str) -> str:
        """Find which CSV file is most relevant to the query."""
        if not self.csv_info:
            return None
        
        if len(self.csv_info) == 1:
            return list(self.csv_info.keys())[0]
        
        # Ask LLM to pick the right file
        files_desc = self._build_csv_context()
        pick_prompt = f"""Given these CSV files:
{files_desc}

Which file is most relevant to answer: "{query}"
Return ONLY the filename, nothing else."""
        
        chosen = self.llm.invoke(pick_prompt).strip()
        
        # Match to actual filename
        for fname in self.csv_info:
            if fname.lower() in chosen.lower() or chosen.lower() in fname.lower():
                return fname
        
        return list(self.csv_info.keys())[0]
    
    def retrieve(self, query: str) -> list:
        if not self.csv_info:
            return []
        
        target_file = self._find_best_csv(query)
        if not target_file or target_file not in self.csv_info:
            return []
        
        file_info = self.csv_info[target_file]
        csv_context = self._build_csv_context(target_file)
        
        pandas_prompt = f"""You are a pandas expert. Given this CSV file info:
{csv_context}

Write Python pandas code to answer: "{query}"

RULES:
- The DataFrame is already loaded as `df`
- Return ONLY the Python code, no explanations
- Store the final answer in a variable called `result`
- Do NOT use markdown code blocks
- Do NOT use print() — just assign to `result`

Example:
result = df.groupby('category')['revenue'].sum().sort_values(ascending=False)

Python code:"""
        
        generated_code = self.llm.invoke(pandas_prompt).strip()
        generated_code = generated_code.replace("```python", "").replace("```", "").strip()
        
        # Execute the pandas code safely
        try:
            csv_path = file_info["path"]
            if csv_path.endswith(".xlsx"):
                df = pd.read_excel(csv_path)
            else:
                df = pd.read_csv(csv_path)
            
            local_vars = {"df": df, "pd": pd}
            exec(generated_code, {"__builtins__": {}}, local_vars)
            
            result = local_vars.get("result", "No result variable found")
            
            if isinstance(result, pd.DataFrame):
                result_text = f"Query on {target_file}:\n{result.head(20).to_string()}"
            elif isinstance(result, pd.Series):
                result_text = f"Query on {target_file}:\n{result.head(20).to_string()}"
            else:
                result_text = f"Query on {target_file}: {result}"
            
            return [{
                "content": result_text,
                "metadata": {
                    "source_type": "csv",
                    "file_name": target_file,
                    "generated_code": generated_code,
                },
                "score": 0,
                "source_type": "csv"
            }]
            
        except Exception as e:
            return [{
                "content": f"Pandas execution error: {str(e)}\nGenerated code: {generated_code}",
                "metadata": {"source_type": "csv", "error": str(e)},
                "score": 0,
                "source_type": "csv"
            }]
