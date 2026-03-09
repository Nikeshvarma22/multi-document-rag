"""
Demo Data Generator
=====================
Creates sample data for all 4 source types so you can demo the system
immediately without needing your own datasets.

Run this ONCE before the first demo:
    python setup_demo_data.py
"""

import os
import json
import sqlite3
import csv

import config


def create_sample_csv():
    """Create a sample employee performance CSV."""
    csv_path = os.path.join(config.CSV_DIR, "employee_performance.csv")
    
    data = [
        ["emp_id", "name", "department", "role", "salary", "performance_score", "years_experience", "projects_completed", "quarter"],
        [1, "Ananya Sharma", "Engineering", "Senior Developer", 1200000, 4.5, 6, 12, "Q3-2024"],
        [2, "Rahul Verma", "Engineering", "Junior Developer", 600000, 3.8, 2, 5, "Q3-2024"],
        [3, "Priya Patel", "Marketing", "Marketing Manager", 950000, 4.2, 5, 8, "Q3-2024"],
        [4, "Vikram Singh", "Sales", "Sales Lead", 850000, 4.7, 4, 15, "Q3-2024"],
        [5, "Sneha Gupta", "Engineering", "Tech Lead", 1500000, 4.8, 8, 20, "Q3-2024"],
        [6, "Arjun Reddy", "Marketing", "Content Writer", 500000, 3.5, 1, 4, "Q3-2024"],
        [7, "Kavitha Nair", "HR", "HR Manager", 900000, 4.0, 7, 6, "Q3-2024"],
        [8, "Deepak Kumar", "Sales", "Sales Executive", 550000, 4.1, 3, 10, "Q3-2024"],
        [9, "Meera Joshi", "Engineering", "DevOps Engineer", 1100000, 4.3, 5, 9, "Q3-2024"],
        [10, "Amit Tiwari", "Finance", "Financial Analyst", 800000, 3.9, 4, 7, "Q3-2024"],
        [11, "Ritu Agarwal", "Engineering", "ML Engineer", 1400000, 4.6, 6, 11, "Q3-2024"],
        [12, "Sanjay Mishra", "Sales", "Regional Manager", 1100000, 4.4, 9, 18, "Q3-2024"],
    ]
    
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(data)
    
    print(f"  ✅ CSV created: {csv_path}")


def create_sample_sql():
    """Create a sample SQLite database with product & order tables."""
    db_path = config.SQL_DB_PATH
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Products table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT,
            price REAL,
            stock_quantity INTEGER,
            supplier TEXT
        )
    """)
    
    products = [
        (1, "AI Fundamentals Course", "Education", 2999.00, 500, "SkillBoost"),
        (2, "Python Masterclass", "Education", 1999.00, 800, "CodeAcademy"),
        (3, "Data Science Toolkit", "Software", 4999.00, 200, "DataMinds"),
        (4, "Cloud Computing Guide", "Education", 3499.00, 350, "CloudPro"),
        (5, "ML Model Deployment Kit", "Software", 7999.00, 100, "MLOps Inc"),
        (6, "SQL Complete Reference", "Education", 999.00, 1200, "DBMasters"),
        (7, "Kubernetes in Production", "Software", 5999.00, 150, "CloudPro"),
        (8, "LLM Fine-Tuning Workshop", "Education", 8999.00, 75, "AI Research Lab"),
        (9, "RAG System Builder", "Software", 6499.00, 120, "VectorAI"),
        (10, "DevOps Bootcamp", "Education", 4499.00, 300, "CloudPro"),
    ]
    
    cursor.executemany(
        "INSERT OR REPLACE INTO products VALUES (?, ?, ?, ?, ?, ?)", products
    )
    
    # Orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY,
            product_id INTEGER,
            customer_name TEXT,
            quantity INTEGER,
            order_date TEXT,
            total_amount REAL,
            status TEXT,
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        )
    """)
    
    orders = [
        (1001, 1, "Rohan Mehta", 1, "2024-07-15", 2999.00, "completed"),
        (1002, 3, "Aisha Khan", 2, "2024-07-18", 9998.00, "completed"),
        (1003, 2, "Karthik Rajan", 1, "2024-08-01", 1999.00, "completed"),
        (1004, 5, "Neha Bansal", 1, "2024-08-05", 7999.00, "completed"),
        (1005, 8, "Vishal Rao", 3, "2024-08-10", 26997.00, "completed"),
        (1006, 1, "Sunita Devi", 1, "2024-08-15", 2999.00, "pending"),
        (1007, 4, "Rajesh Iyer", 2, "2024-09-01", 6998.00, "completed"),
        (1008, 6, "Pooja Sharma", 5, "2024-09-05", 4995.00, "completed"),
        (1009, 9, "Manish Jain", 1, "2024-09-12", 6499.00, "shipped"),
        (1010, 7, "Divya Nath", 1, "2024-09-18", 5999.00, "completed"),
        (1011, 2, "Arjun Pillai", 2, "2024-09-22", 3998.00, "completed"),
        (1012, 10, "Swati Kulkarni", 1, "2024-09-25", 4499.00, "pending"),
        (1013, 8, "Rahul Chopra", 1, "2024-10-01", 8999.00, "completed"),
        (1014, 3, "Lakshmi Iyer", 1, "2024-10-05", 4999.00, "shipped"),
        (1015, 5, "Vivek Sinha", 2, "2024-10-10", 15998.00, "completed"),
    ]
    
    cursor.executemany(
        "INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)", orders
    )
    
    conn.commit()
    conn.close()
    print(f"  ✅ SQL database created: {db_path}")
    print(f"     Tables: products (10 rows), orders (15 rows)")


def create_sample_json():
    """Create a sample JSON file with tech company profiles."""
    json_path = os.path.join(config.JSON_DIR, "company_profiles.json")
    
    data = [
        {
            "company_name": "TechNova AI",
            "industry": "Artificial Intelligence",
            "founded": 2021,
            "headquarters": "Bangalore, India",
            "employees": 250,
            "funding_stage": "Series B",
            "total_funding_usd": 45000000,
            "description": "TechNova AI builds enterprise RAG solutions for healthcare and legal industries. Their flagship product, DocuMind, processes over 10 million documents daily for Fortune 500 clients. They use a proprietary chunking algorithm that achieves 94% retrieval accuracy.",
            "tech_stack": ["Python", "LangChain", "Pinecone", "FastAPI", "AWS"],
            "key_products": ["DocuMind", "LegalRAG", "MedQuery"],
            "revenue_2024": "INR 120 Crore"
        },
        {
            "company_name": "DataBridge Solutions",
            "industry": "Data Analytics",
            "founded": 2019,
            "headquarters": "Hyderabad, India",
            "employees": 180,
            "funding_stage": "Series A",
            "total_funding_usd": 15000000,
            "description": "DataBridge Solutions specializes in real-time data pipeline orchestration. Their platform connects SQL databases, streaming APIs, and data lakes into unified query interfaces. Used by 50+ Indian enterprises for business intelligence.",
            "tech_stack": ["Spark", "Kafka", "PostgreSQL", "dbt", "Snowflake"],
            "key_products": ["StreamSync", "QueryHub", "DataLens"],
            "revenue_2024": "INR 45 Crore"
        },
        {
            "company_name": "CloudMinds Technologies",
            "industry": "Cloud Infrastructure",
            "founded": 2020,
            "headquarters": "Pune, India",
            "employees": 320,
            "funding_stage": "Series C",
            "total_funding_usd": 80000000,
            "description": "CloudMinds provides GPU cloud infrastructure optimized for AI workloads. They operate 3 data centers across India and offer managed Kubernetes clusters with auto-scaling for ML training jobs. Their pricing is 40% lower than AWS for GPU instances.",
            "tech_stack": ["Kubernetes", "Terraform", "Go", "NVIDIA CUDA", "Docker"],
            "key_products": ["GPUCloud", "TrainScale", "InferenceEdge"],
            "revenue_2024": "INR 200 Crore"
        },
        {
            "company_name": "LangFlow Labs",
            "industry": "Developer Tools",
            "founded": 2023,
            "headquarters": "Delhi NCR, India",
            "employees": 45,
            "funding_stage": "Seed",
            "total_funding_usd": 3000000,
            "description": "LangFlow Labs builds open-source tools for LLM application development. Their visual workflow builder lets developers create complex RAG pipelines, agent chains, and evaluation frameworks without writing boilerplate code. 15K GitHub stars.",
            "tech_stack": ["TypeScript", "React", "Python", "LangChain", "ChromaDB"],
            "key_products": ["FlowBuilder", "EvalKit", "PromptStudio"],
            "revenue_2024": "INR 5 Crore"
        },
        {
            "company_name": "SecureAI Systems",
            "industry": "AI Security",
            "founded": 2022,
            "headquarters": "Mumbai, India",
            "employees": 90,
            "funding_stage": "Series A",
            "total_funding_usd": 22000000,
            "description": "SecureAI Systems provides guardrails and safety layers for production LLM deployments. Their product detects prompt injection, data leakage, and hallucinations in real-time. Deployed by 3 major Indian banks and 2 government agencies.",
            "tech_stack": ["Python", "Rust", "FastAPI", "Redis", "Prometheus"],
            "key_products": ["GuardRail", "HallucinationDetector", "PromptShield"],
            "revenue_2024": "INR 35 Crore"
        }
    ]
    
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"  ✅ JSON created: {json_path}")
    print(f"     Records: {len(data)} company profiles")


def create_sample_pdf():
    """Create a sample PDF about AI/ML concepts (using reportlab or text file fallback)."""
    pdf_path = os.path.join(config.PDF_DIR, "ai_engineering_guide.pdf")
    
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.units import inch
        
        doc = SimpleDocTemplate(pdf_path, pagesize=A4)
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle', parent=styles['Title'], fontSize=20, spaceAfter=20
        )
        heading_style = ParagraphStyle(
            'CustomHeading', parent=styles['Heading2'], fontSize=14, spaceAfter=10
        )
        body_style = ParagraphStyle(
            'CustomBody', parent=styles['Normal'], fontSize=11, spaceAfter=8, leading=16
        )
        
        content = []
        
        content.append(Paragraph("AI Engineering: A Comprehensive Guide", title_style))
        content.append(Paragraph("Author: Dr. Raj Krishnamurthy | Date: October 2024", body_style))
        content.append(Spacer(1, 0.3 * inch))
        
        sections = [
            ("Chapter 1: What is Retrieval-Augmented Generation (RAG)?",
             """Retrieval-Augmented Generation (RAG) is an AI framework that enhances Large Language Model 
             responses by grounding them in external knowledge. Instead of relying solely on the model's 
             training data, RAG systems retrieve relevant documents from a knowledge base and use them as 
             context for generation. This dramatically reduces hallucination and enables the model to access 
             up-to-date, domain-specific information. The standard RAG pipeline consists of three phases: 
             indexing (chunking and embedding documents), retrieval (finding relevant chunks using vector 
             similarity), and generation (producing answers grounded in retrieved context). Production RAG 
             systems typically achieve 85-95% factual accuracy compared to 60-70% for vanilla LLM responses."""),
            
            ("Chapter 2: Vector Databases and Embeddings",
             """Vector databases are specialized storage systems optimized for similarity search over high-dimensional 
             vectors. Popular options include FAISS (by Meta, best for local/small-scale), Pinecone (managed, 
             best for production), ChromaDB (open-source, developer-friendly), and Weaviate (hybrid search). 
             Text embeddings convert words and sentences into numerical vectors that capture semantic meaning. 
             Models like OpenAI's text-embedding-3-small (1536 dimensions), Cohere embed-v3, and open-source 
             alternatives like nomic-embed-text provide different trade-offs between quality and cost. 
             The choice of embedding model significantly impacts retrieval quality — dimension size, training 
             data domain, and maximum token length all matter."""),
            
            ("Chapter 3: Chunking Strategies for Production RAG",
             """How you split documents into chunks is arguably the most impactful design decision in a RAG system. 
             Fixed-size chunking (e.g., 1000 characters with 200 overlap) is simple but breaks semantic boundaries. 
             Recursive character splitting respects paragraph and sentence boundaries. Semantic chunking groups 
             sentences by embedding similarity. Document-aware chunking uses headers, sections, and structure. 
             The optimal chunk size depends on your use case: smaller chunks (200-500 tokens) work better for 
             precise factual retrieval, while larger chunks (500-1500 tokens) preserve more context for complex 
             questions. Always add metadata (source, page, date, author) to chunks for filtering during retrieval. 
             Metadata filtering can improve retrieval precision by 30-40% in multi-document scenarios."""),
            
            ("Chapter 4: Query Routing and Multi-Source RAG",
             """In real-world applications, data is rarely stored in a single format. A production RAG system 
             needs to handle PDFs, databases, APIs, spreadsheets, and more. Query routing is the process of 
             analyzing a user's question and directing it to the appropriate data source. An LLM-based router 
             classifies the intent (e.g., factual lookup vs. data analysis vs. comparison) and selects the 
             retrieval strategy. For SQL sources, the system generates and executes queries. For unstructured 
             text, it performs vector similarity search. For structured data like JSON or CSV, it may use a 
             combination of schema-aware parsing and semantic search. The key challenge is handling queries 
             that span multiple sources — the system must retrieve from several sources and synthesize a 
             coherent answer without introducing contradictions."""),
            
            ("Chapter 5: Evaluation and Hallucination Prevention",
             """Evaluating RAG systems requires measuring both retrieval quality and generation quality. 
             Key metrics include: Context Relevance (are retrieved chunks actually relevant?), Faithfulness 
             (does the answer stick to the context?), Answer Relevance (does the answer address the question?), 
             and Groundedness (can every claim be traced to a source?). Tools like RAGAS, TruLens, and 
             LangSmith provide automated evaluation frameworks. To prevent hallucination: always instruct 
             the LLM to cite sources, use temperature 0 for factual queries, implement confidence scoring, 
             and add a verification step that checks if the answer is supported by retrieved context. 
             Production systems should log all queries, retrievals, and generations for debugging and 
             continuous improvement."""),
            
            ("Chapter 6: Deployment and Scaling",
             """Deploying a RAG system involves several components: an API layer (FastAPI or Flask), 
             a vector database (self-hosted FAISS or managed Pinecone), an LLM inference endpoint 
             (local Ollama, OpenAI API, or self-hosted vLLM), and a monitoring stack. For scaling, 
             consider: caching frequent queries (Redis), batching embedding requests, using async 
             processing for multi-source retrieval, and implementing rate limiting. A well-designed 
             RAG system should handle 100+ queries per minute on modest hardware. Cost optimization 
             strategies include using smaller embedding models for initial retrieval, re-ranking with 
             larger models, and caching LLM responses for repeated queries."""),
        ]
        
        for heading, body in sections:
            content.append(Paragraph(heading, heading_style))
            content.append(Paragraph(body, body_style))
            content.append(Spacer(1, 0.2 * inch))
        
        doc.build(content)
        print(f"  ✅ PDF created: {pdf_path}")
        
    except ImportError:
        # Fallback: create a text file if reportlab not available
        txt_path = pdf_path.replace(".pdf", ".txt")
        with open(txt_path, "w") as f:
            f.write("AI Engineering Guide\n\nInstall reportlab to generate PDF: pip install reportlab\n")
        print(f"  ⚠️  reportlab not installed. Run: pip install reportlab --break-system-packages")
        print(f"     Then re-run this script to generate the PDF.")


def main():
    print("=" * 60)
    print("📦 SETTING UP DEMO DATA")
    print("=" * 60 + "\n")
    
    create_sample_pdf()
    create_sample_sql()
    create_sample_json()
    create_sample_csv()
    
    print(f"\n{'='*60}")
    print("✅ All demo data created!")
    print(f"\nData directory: {os.path.abspath(config.DATA_DIR)}")
    print("\nYou can now run:")
    print("  python rag_engine.py      # CLI mode")
    print("  streamlit run app.py      # Web UI")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
