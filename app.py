"""
Streamlit Web UI — Visual Demo for Portfolio
===============================================
This is what recruiters will actually SEE. A clean interface
that demonstrates the routing, retrieval, and answering pipeline.

Run: streamlit run app.py
"""

import streamlit as st
import json
import time

from rag_engine import MultiDocRAG
import config


# ── Page Config ──────────────────────────────────────────
st.set_page_config(
    page_title="Multi-Document RAG System",
    page_icon="🧠",
    layout="wide"
)

# ── Custom CSS ──────────────────────────────────────────
st.markdown("""
<style>
    .source-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 16px;
        font-size: 13px;
        font-weight: 600;
        margin-right: 8px;
        margin-bottom: 4px;
    }
    .badge-pdf { background: #fef3c7; color: #92400e; }
    .badge-sql { background: #dbeafe; color: #1e40af; }
    .badge-json { background: #d1fae5; color: #065f46; }
    .badge-csv { background: #ede9fe; color: #5b21b6; }
    .routing-box {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 16px;
        margin: 8px 0;
    }
</style>
""", unsafe_allow_html=True)


# ── Initialize RAG System ────────────────────────────────

@st.cache_resource
def init_rag():
    """Initialize and ingest data (cached so it only runs once)."""
    rag = MultiDocRAG()
    active = rag.ingest()
    return rag, active


# ── Sidebar ──────────────────────────────────────────────
with st.sidebar:
    st.title("🧠 Multi-Doc RAG")
    st.caption("AI Engineer Portfolio Project")
    
    st.divider()
    
    st.subheader("System Status")
    
    with st.spinner("Loading data sources..."):
        rag, active_sources = init_rag()
    
    for source in ["pdf", "sql", "json", "csv"]:
        files = config.SOURCE_REGISTRY.get(source, [])
        if source in active_sources:
            st.success(f"**{source.upper()}** — {len(files)} source(s)")
            for f in files:
                st.caption(f"  └─ {f}")
        else:
            st.warning(f"**{source.upper()}** — No data")
    
    st.divider()
    
    st.subheader("Models")
    st.caption(f"🔤 Embeddings: `{config.EMBEDDING_MODEL}`")
    st.caption(f"🤖 LLM: `{config.LLM_MODEL}`")
    
    st.divider()
    
    st.subheader("How It Works")
    st.markdown("""
    1. **You ask** a question
    2. **Router** classifies which source(s) to query
    3. **Retriever** fetches relevant data
    4. **Generator** produces a cited answer
    """)
    
    st.divider()
    st.caption("Built with LangChain + FAISS + Ollama")


# ── Main Area ────────────────────────────────────────────
st.title("Multi-Document RAG System")
st.markdown("Ask questions across **PDFs**, **SQL databases**, **JSON files**, and **CSVs** — the system automatically routes to the right source.")

# Example queries
st.markdown("##### Try these example queries:")
col1, col2 = st.columns(2)

example_queries = {
    "📄 PDF": "What are the best chunking strategies for RAG?",
    "🗄️ SQL": "What are the top 3 most expensive products?",
    "📋 JSON": "Which company has the highest funding?",
    "📊 CSV": "What is the average salary by department?",
    "🔀 Multi": "Compare the tech stacks mentioned in the PDF guide with the companies in the JSON data",
}

selected_example = None
for i, (label, query) in enumerate(example_queries.items()):
    col = col1 if i % 2 == 0 else col2
    if col.button(f"{label}: _{query[:50]}..._" if len(query) > 50 else f"{label}: _{query}_", 
                  use_container_width=True):
        selected_example = query


# ── Query Input ──────────────────────────────────────────
query = st.text_input(
    "🔍 Ask a question:",
    value=selected_example or "",
    placeholder="e.g., How many orders were completed in September 2024?"
)

if query:
    with st.spinner("🧭 Routing query → Retrieving → Generating answer..."):
        start_time = time.time()
        response = rag.query(query, verbose=False)
        elapsed = time.time() - start_time
    
    # ── Routing Decision ─────────────────────────────────
    route = response["routing_decision"]
    
    st.markdown("---")
    
    # Routing info
    cols = st.columns([2, 1])
    with cols[0]:
        st.markdown("#### 🧭 Query Routing")
        badges = ""
        badge_classes = {"pdf": "badge-pdf", "sql": "badge-sql", "json": "badge-json", "csv": "badge-csv"}
        for src in response["sources_used"]:
            cls = badge_classes.get(src, "")
            badges += f'<span class="source-badge {cls}">{src.upper()}</span>'
        
        st.markdown(f"""
        <div class="routing-box">
            <strong>Sources selected:</strong> {badges}<br>
            <strong>Strategy:</strong> {route.get('strategy', 'N/A')}<br>
            <strong>Reasoning:</strong> {route.get('reasoning', 'N/A')}
        </div>
        """, unsafe_allow_html=True)
    
    with cols[1]:
        st.metric("Response Time", f"{elapsed:.1f}s")
        st.metric("Sources Queried", len(response["sources_used"]))
        st.metric("Citations", len(response["citations"]))
    
    # ── Answer ───────────────────────────────────────────
    st.markdown("#### 🤖 Answer")
    st.markdown(response["answer"])
    
    # ── Citations ────────────────────────────────────────
    if response["citations"]:
        with st.expander(f"📑 View {len(response['citations'])} Source Citations", expanded=False):
            for cite in response["citations"]:
                src_type = cite["source_type"]
                badge_cls = badge_classes.get(src_type, "")
                st.markdown(f"""
                **[Source {cite['source_number']}]** 
                <span class="source-badge {badge_cls}">{src_type.upper()}</span> — {cite['reference']}
                """, unsafe_allow_html=True)
    
    # ── Retrieved Context (Debug View) ───────────────────
    if response["retrieved_context"]:
        with st.expander("🔍 View Retrieved Context (Debug)", expanded=False):
            for i, ctx in enumerate(response["retrieved_context"]):
                st.markdown(f"**Chunk {i+1}** ({ctx['source_type'].upper()}) — Score: {ctx.get('score', 'N/A')}")
                st.code(ctx["content"][:500] + ("..." if len(ctx["content"]) > 500 else ""), language="text")
                st.json(ctx["metadata"])
                st.divider()
    
    # ── Raw Response JSON ────────────────────────────────
    with st.expander("📦 Raw Response JSON", expanded=False):
        # Remove large content for display
        display_response = {
            "question": response["question"],
            "sources_used": response["sources_used"],
            "routing_decision": response["routing_decision"],
            "citation_count": len(response["citations"]),
            "elapsed_seconds": round(elapsed, 2)
        }
        st.json(display_response)
