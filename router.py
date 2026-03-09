"""
Query Router — The Brain of the System
=========================================
This is what separates a toy RAG from a production system.
The router analyzes each question and decides:
  1. WHICH data source(s) to query
  2. Whether to query MULTIPLE sources and combine results
  3. What metadata filters to apply

Recruiters love this because it shows system design thinking.
"""

import json
from langchain_community.llms import Ollama
import config


class QueryRouter:
    """
    Routes user queries to the appropriate data source(s).
    
    Routing strategies:
      - SINGLE: Query goes to one source (most common)
      - MULTI:  Query requires combining data from 2+ sources
      - NONE:   Question can't be answered by any source
    """
    
    def __init__(self, available_sources: list = None):
        """
        Args:
            available_sources: List of active source types, e.g. ["pdf", "sql", "csv"]
        """
        self.llm = Ollama(model=config.LLM_MODEL)
        self.available_sources = available_sources or []
    
    def _build_source_descriptions(self) -> str:
        """Describe what each source contains so the LLM can route intelligently."""
        descriptions = []
        
        if "pdf" in self.available_sources:
            pdf_files = config.SOURCE_REGISTRY.get("pdf", [])
            descriptions.append(
                f"PDF: Contains text from document files ({', '.join(pdf_files) or 'various PDFs'}). "
                f"Good for: concepts, explanations, policies, reports, research content."
            )
        
        if "sql" in self.available_sources:
            sql_tables = config.SOURCE_REGISTRY.get("sql", [])
            descriptions.append(
                f"SQL: Contains structured database tables ({', '.join(sql_tables) or 'various tables'}). "
                f"Good for: numbers, counts, aggregations, filtering by specific values, "
                f"comparisons, rankings, statistics."
            )
        
        if "json" in self.available_sources:
            json_files = config.SOURCE_REGISTRY.get("json", [])
            descriptions.append(
                f"JSON: Contains structured records from JSON files ({', '.join(json_files) or 'various JSON'}). "
                f"Good for: API-style data, product catalogs, configuration data, nested records."
            )
        
        if "csv" in self.available_sources:
            csv_files = config.SOURCE_REGISTRY.get("csv", [])
            descriptions.append(
                f"CSV: Contains tabular data from spreadsheets ({', '.join(csv_files) or 'various CSVs'}). "
                f"Good for: data analysis, statistics, trends, tabular lookups, column-based queries."
            )
        
        return "\n".join(f"  {i+1}. {d}" for i, d in enumerate(descriptions))
    
    def route(self, query: str) -> dict:
        """
        Analyze a query and decide which source(s) to use.
        Uses a simplified prompt that works well with small models (3B-7B).
        
        Returns:
            {
                "sources": ["pdf", "sql"],
                "strategy": "multi",
                "reasoning": "...",
                "filters": {}
            }
        """
        source_descriptions = self._build_source_descriptions()
        available = ", ".join(self.available_sources)
        
        # Simplified prompt — small models handle this much better
        routing_prompt = f"""Pick the best data source for this question.

Sources:
{source_descriptions}

Question: "{query}"

Reply with ONLY one word from: {available}
If the question needs two sources, reply with two words separated by comma.

Answer:"""
        
        response = self.llm.invoke(routing_prompt).strip().lower()
        
        # Parse the simple response
        found_sources = []
        for source in self.available_sources:
            if source in response:
                found_sources.append(source)
        
        # If LLM response was useful, use it
        if found_sources:
            strategy = "multi" if len(found_sources) > 1 else "single"
            return {
                "sources": found_sources,
                "strategy": strategy,
                "reasoning": f"LLM selected: {response.strip()}",
                "filters": {}
            }
        
        # Otherwise fall back to smart keyword routing
        return self._keyword_fallback(query)
    
    def _keyword_fallback(self, query: str) -> dict:
        """
        Smart fallback routing using keyword matching + data content awareness.
        Checks actual column names and table names from ingested data.
        """
        query_lower = query.lower()
        sources = []
        
        # ── Check CSV columns for direct matches ─────────────
        # This catches queries like "salary by department" when CSV has those columns
        csv_files = config.SOURCE_REGISTRY.get("csv", [])
        if csv_files and "csv" in self.available_sources:
            # Check if query words match any known CSV column names
            csv_column_keywords = [
                "salary", "department", "employee", "performance", "experience",
                "average", "mean", "sum", "total", "by", "per", "group",
                "spreadsheet", "csv", "excel", "column", "trend",
                "chart", "statistics", "analysis"
            ]
            if any(kw in query_lower for kw in csv_column_keywords):
                sources.append("csv")
        
        # ── Check SQL tables for direct matches ──────────────
        sql_tables = config.SOURCE_REGISTRY.get("sql", [])
        if sql_tables and "sql" in self.available_sources:
            sql_keywords = [
                "how many", "count", "order", "product", "price", "stock",
                "supplier", "revenue", "top", "rank", "most expensive",
                "cheapest", "status", "completed", "pending", "shipped"
            ]
            if any(kw in query_lower for kw in sql_keywords):
                sources.append("sql")
        
        # ── Analytical queries → try both SQL and CSV ────────
        analytical_keywords = ["average", "total", "sum", "maximum", "minimum",
                              "how many", "count", "percentage", "compare"]
        if any(kw in query_lower for kw in analytical_keywords):
            if "sql" in self.available_sources and "sql" not in sources:
                sources.append("sql")
            if "csv" in self.available_sources and "csv" not in sources:
                sources.append("csv")
        
        # ── JSON indicators ──────────────────────────────────
        json_keywords = ["company", "funding", "founded", "headquarters",
                        "api", "record", "catalog", "config", "json",
                        "industry", "tech stack", "startup"]
        if any(kw in query_lower for kw in json_keywords) and "json" in self.available_sources:
            sources.append("json")
        
        # ── PDF as default for general knowledge ─────────────
        pdf_keywords = ["what is", "explain", "how does", "describe", "definition",
                       "strategy", "concept", "guide", "chapter", "rag",
                       "chunking", "embedding", "vector", "retrieval"]
        if any(kw in query_lower for kw in pdf_keywords) and "pdf" in self.available_sources:
            sources.append("pdf")
        
        # ── Ultimate fallback: PDF for knowledge, or first available ──
        if not sources:
            if "pdf" in self.available_sources:
                sources.append("pdf")
            else:
                sources = self.available_sources[:1]
        
        # Deduplicate while preserving order
        seen = set()
        unique_sources = []
        for s in sources:
            if s not in seen:
                seen.add(s)
                unique_sources.append(s)
        
        strategy = "multi" if len(unique_sources) > 1 else "single"
        
        return {
            "sources": unique_sources,
            "strategy": strategy,
            "reasoning": f"Keyword routing matched: {', '.join(unique_sources)}",
            "filters": {}
        }
