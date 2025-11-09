"""
Configuration file for the Financial Document Analyzer
"""
import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data" / "financial_documents"
VECTOR_STORE_DIR = BASE_DIR / "vector_store"

# RAG Configuration
RAG_CONFIG = {
    # Embedding Model
    # Using sentence-transformers/all-mpnet-base-v2 because:
    # - High quality: 768-dimensional embeddings
    # - Balanced: Good performance on semantic similarity tasks
    # - Efficient: Fast inference on CPU
    # - Well-tested: Widely used in production
    "embedding_model": "sentence-transformers/all-mpnet-base-v2",
    
    # Chunking Strategy
    # Using RecursiveCharacterTextSplitter with these parameters because:
    # - chunk_size=1000: Provides enough context for financial statements
    # - chunk_overlap=200: Maintains continuity across chunk boundaries
    # - Hierarchical separators: Respects document structure (paragraphs, sentences)
    "chunk_size": 1000,
    "chunk_overlap": 200,
    
    # Retrieval
    "retrieval_k": 4,  # Number of documents to retrieve
}

# Agent Configuration
AGENT_CONFIG = {
    "use_llm": False,  # Set to True to use OpenAI LLM (requires API key)
    "llm_model": "gpt-3.5-turbo",
    "temperature": 0.0,
}

# LLM API Keys (optional)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")


def get_embedding_model_info():
    """Get information about the chosen embedding model."""
    return {
        "model": RAG_CONFIG["embedding_model"],
        "dimensions": 768,
        "max_sequence_length": 384,
        "justification": (
            "The all-mpnet-base-v2 model is chosen for its excellent balance of "
            "quality and performance. It produces 768-dimensional dense embeddings "
            "that capture semantic meaning well, which is crucial for understanding "
            "financial terminology and relationships. The model has been trained on "
            "a large corpus and performs well on semantic similarity tasks, making "
            "it ideal for RAG applications where we need to find relevant context "
            "based on meaning rather than just keyword matching."
        )
    }


def get_chunking_strategy_info():
    """Get information about the chosen chunking strategy."""
    return {
        "strategy": "RecursiveCharacterTextSplitter",
        "chunk_size": RAG_CONFIG["chunk_size"],
        "chunk_overlap": RAG_CONFIG["chunk_overlap"],
        "justification": (
            "The RecursiveCharacterTextSplitter is chosen because financial documents "
            "have clear hierarchical structure (sections, paragraphs, sentences). "
            "This splitter respects these boundaries by using a hierarchy of separators, "
            "ensuring chunks contain complete thoughts rather than cutting mid-sentence. "
            "The 1000-character chunk size is large enough to contain complete financial "
            "statements or metrics with context, while the 200-character overlap ensures "
            "that information spanning chunk boundaries is not lost. This is particularly "
            "important for financial data where a metric might be referenced across "
            "multiple sentences."
        )
    }

