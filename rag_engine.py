"""
RAG Engine — The Orchestrator
===============================
Ties together: Router → Retrievers → Response Generator

This is the main class you interact with. It:
1. Takes a user question
2. Routes it to the right source(s)
3. Retrieves relevant context
4. Generates a grounded answer with source citations
5. Returns everything in a structured response
"""

import json
from langchain_community.llms import Ollama

import config
from router import QueryRouter
from retrievers import PDFRetriever, SQLRetriever, JSONRetriever, CSVRetriever
from ingestors import ingest_all


class MultiDocRAG:
    """
    Production-grade Multi-Document RAG System.
    
    Usage:
        rag = MultiDocRAG()
        rag.ingest()  # Load all data sources
        response = rag.query("What were the total sales last quarter?")
        print(response["answer"])
        print(response["sources_used"])
    """
    
    def __init__(self):
        self.llm = Ollama(model=config.LLM_MODEL)
        self.stores = {}
        self.retrievers = {}
        self.router = None
        self.is_ingested = False
    
    def ingest(self):
        """Run the full ingestion pipeline and initialize retrievers."""
        self.stores = ingest_all()
        
        # Initialize retrievers for each active source
        active_sources = []
        
        if self.stores.get("pdf"):
            self.retrievers["pdf"] = PDFRetriever(self.stores["pdf"])
            active_sources.append("pdf")
        
        if self.stores.get("sql"):
            self.retrievers["sql"] = SQLRetriever(self.stores["sql"])
            active_sources.append("sql")
        
        if self.stores.get("json"):
            self.retrievers["json"] = JSONRetriever(self.stores["json"])
            active_sources.append("json")
        
        if self.stores.get("csv"):
            self.retrievers["csv"] = CSVRetriever(self.stores["csv"])
            active_sources.append("csv")
        
        # Initialize router with active sources
        self.router = QueryRouter(available_sources=active_sources)
        self.is_ingested = True
        
        return active_sources
    
    def query(self, question: str, verbose: bool = True) -> dict:
        """
        Main query method — the entry point for all questions.
        
        Args:
            question: Natural language question
            verbose: Print intermediate steps
        
        Returns:
            {
                "question": str,
                "answer": str,
                "sources_used": list,
                "routing_decision": dict,
                "retrieved_context": list,
                "citations": list
            }
        """
        if not self.is_ingested:
            return {
                "question": question,
                "answer": "⚠️ No data ingested yet. Call rag.ingest() first.",
                "sources_used": [],
                "routing_decision": {},
                "retrieved_context": [],
                "citations": []
            }
        
        # ── Step 1: Route the query ──────────────────────────
        if verbose:
            print(f"\n{'='*60}")
            print(f"❓ Question: {question}")
            print(f"{'='*60}")
        
        route = self.router.route(question)
        
        if verbose:
            print(f"\n🧭 Router Decision:")
            print(f"   Sources: {route['sources']}")
            print(f"   Strategy: {route['strategy']}")
            print(f"   Reasoning: {route['reasoning']}")
        
        if not route["sources"]:
            return {
                "question": question,
                "answer": "I couldn't determine which data source to query for this question. "
                         "Please rephrase or be more specific about what you're looking for.",
                "sources_used": [],
                "routing_decision": route,
                "retrieved_context": [],
                "citations": []
            }
        
        # ── Step 2: Retrieve from selected source(s) ─────────
        all_results = []
        sources_used = []
        
        for source in route["sources"]:
            if source not in self.retrievers:
                continue
            
            if verbose:
                print(f"\n🔍 Retrieving from: {source.upper()}")
            
            retriever = self.retrievers[source]
            
            if source == "pdf":
                results = retriever.retrieve(question, filters=route.get("filters"))
            elif source in ("sql", "csv"):
                results = retriever.retrieve(question)
            elif source == "json":
                results = retriever.retrieve(question)
            else:
                results = []
            
            if results:
                all_results.extend(results)
                sources_used.append(source)
                if verbose:
                    print(f"   ✅ Got {len(results)} results from {source}")
            else:
                if verbose:
                    print(f"   ⚠️  No results from {source}")
        
        if not all_results:
            return {
                "question": question,
                "answer": "I searched the available data sources but couldn't find "
                         "relevant information to answer this question.",
                "sources_used": sources_used,
                "routing_decision": route,
                "retrieved_context": [],
                "citations": []
            }
        
        # ── Step 3: Generate grounded answer ──────────────────
        if verbose:
            print(f"\n🤖 Generating answer from {len(all_results)} retrieved chunks...")
        
        answer, citations = self._generate_answer(question, all_results)
        
        if verbose:
            print(f"\n{'='*60}")
            print(f"✅ Answer generated with {len(citations)} citations")
            print(f"{'='*60}\n")
        
        return {
            "question": question,
            "answer": answer,
            "sources_used": sources_used,
            "routing_decision": route,
            "retrieved_context": all_results,
            "citations": citations
        }
    
    def _generate_answer(self, question: str, results: list) -> tuple:
        """
        Generate a grounded answer with source citations.
        
        YOUR BASIC RAG:
            prompt = f"Answer using context: {context}\nQuestion: {query}"
            answer = llm.invoke(prompt)
        
        THIS UPGRADE:
            - Numbered source references [Source 1], [Source 2]
            - Explicit instruction to NOT make things up
            - Multi-source synthesis
        """
        # Build numbered context with source labels
        context_parts = []
        citation_map = []
        
        for i, result in enumerate(results, 1):
            source_label = result["source_type"].upper()
            meta = result["metadata"]
            
            # Build a useful source reference
            if result["source_type"] == "pdf":
                ref = f"{meta.get('file_name', 'unknown')} (page {meta.get('page_number', '?')})"
            elif result["source_type"] == "sql":
                ref = f"Database query: {meta.get('generated_query', 'SQL')}"
            elif result["source_type"] == "json":
                ref = f"{meta.get('file_name', 'unknown')} (record {meta.get('record_index', '?')})"
            elif result["source_type"] == "csv":
                ref = f"{meta.get('file_name', 'unknown')}"
            else:
                ref = source_label
            
            context_parts.append(f"[Source {i}] ({source_label} — {ref}):\n{result['content']}")
            citation_map.append({
                "source_number": i,
                "source_type": result["source_type"],
                "reference": ref,
                "metadata": meta
            })
        
        context = "\n\n---\n\n".join(context_parts)
        
        generation_prompt = f"""You are a precise and helpful assistant. Answer the question 
using ONLY the provided sources below. 

RULES:
1. Use ONLY information from the sources — do NOT add outside knowledge
2. Cite your sources using [Source N] notation
3. If sources contain conflicting information, mention both and note the conflict
4. If the sources don't contain enough info to fully answer, say so explicitly
5. Be concise but thorough

SOURCES:
{context}

QUESTION: {question}

ANSWER (with [Source N] citations):"""
        
        answer = self.llm.invoke(generation_prompt)
        
        return answer.strip(), citation_map
    
    def get_status(self) -> dict:
        """Return the current status of the RAG system."""
        return {
            "is_ingested": self.is_ingested,
            "active_sources": list(self.retrievers.keys()),
            "source_registry": config.SOURCE_REGISTRY,
            "models": {
                "embedding": config.EMBEDDING_MODEL,
                "llm": config.LLM_MODEL
            }
        }


# ═══════════════════════════════════════════════════════════
# QUICK TEST — Run directly to test
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    rag = MultiDocRAG()
    
    print("🚀 Starting Multi-Document RAG System...\n")
    active = rag.ingest()
    print(f"\n✅ Active sources: {active}\n")
    
    # Interactive query loop
    print("💬 Ask questions (type 'quit' to exit):\n")
    while True:
        question = input("You: ").strip()
        if question.lower() in ("quit", "exit", "q"):
            break
        if not question:
            continue
        
        response = rag.query(question)
        print(f"\n🤖 Answer:\n{response['answer']}")
        print(f"\n📎 Sources used: {response['sources_used']}")
        if response['citations']:
            print(f"📑 Citations:")
            for cite in response['citations']:
                print(f"   [Source {cite['source_number']}] {cite['source_type']} — {cite['reference']}")
        print()
