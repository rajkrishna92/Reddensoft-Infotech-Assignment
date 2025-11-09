"""
Example test file demonstrating how to test the Financial Document Analyzer

Run with: pytest tests/test_example.py
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.document_loader import FinancialDocumentLoader
from src.rag.indexing import RAGIndexer
from src.agent.nodes import RouterNode
from src.agent.state import AgentState


class TestDocumentLoader:
    """Test document loading functionality"""
    
    def test_loader_initialization(self):
        """Test that loader initializes with valid directory"""
        loader = FinancialDocumentLoader("data/financial_documents")
        assert loader.data_directory.exists()
    
    def test_pdf_metadata(self):
        """Test that PDF documents have proper metadata"""
        loader = FinancialDocumentLoader("data/financial_documents")
        docs = loader.load_all_documents()
        
        pdf_docs = [d for d in docs if d.metadata.get('file_type') == 'pdf']
        if pdf_docs:
            assert 'source' in pdf_docs[0].metadata
            assert 'page' in pdf_docs[0].metadata
    
    def test_excel_metadata(self):
        """Test that Excel documents have proper metadata"""
        loader = FinancialDocumentLoader("data/financial_documents")
        docs = loader.load_all_documents()
        
        excel_docs = [d for d in docs if d.metadata.get('file_type') == 'excel']
        if excel_docs:
            assert 'source' in excel_docs[0].metadata
            assert 'sheet' in excel_docs[0].metadata


class TestRAGIndexing:
    """Test RAG indexing pipeline"""
    
    def test_indexer_initialization(self):
        """Test that indexer initializes correctly"""
        indexer = RAGIndexer(chunk_size=500, chunk_overlap=100)
        assert indexer.chunk_size == 500
        assert indexer.chunk_overlap == 100
    
    def test_chunking_creates_chunks(self):
        """Test that chunking splits documents"""
        from langchain.docstore.document import Document
        
        indexer = RAGIndexer(chunk_size=100, chunk_overlap=20)
        
        # Create a large document
        long_text = " ".join([f"This is sentence number {i}." for i in range(100)])
        docs = [Document(page_content=long_text)]
        
        chunks = indexer.chunk_documents(docs)
        
        # Should create multiple chunks
        assert len(chunks) > 1
        
        # Each chunk should have metadata
        assert 'chunk_id' in chunks[0].metadata


class TestAgentNodes:
    """Test agent node functionality"""
    
    def test_router_detects_direct_qa(self):
        """Test that router correctly identifies direct Q&A questions"""
        router = RouterNode()
        
        state = AgentState(
            question="What products are mentioned?",
            query_type=None,
            retrieved_documents=None,
            context=None,
            intermediate_queries=None,
            intermediate_results=None,
            answer=None,
            confidence=None,
            sources=None
        )
        
        result = router(state)
        assert result['query_type'] == 'direct_qa'
    
    def test_router_detects_multi_step(self):
        """Test that router correctly identifies multi-step questions"""
        router = RouterNode()
        
        state = AgentState(
            question="What was revenue in Q1 and Q2? Calculate the percentage increase.",
            query_type=None,
            retrieved_documents=None,
            context=None,
            intermediate_queries=None,
            intermediate_results=None,
            answer=None,
            confidence=None,
            sources=None
        )
        
        result = router(state)
        assert result['query_type'] == 'multi_step_calculation'
    
    def test_router_detects_calculation_keywords(self):
        """Test that calculation keywords trigger multi-step routing"""
        router = RouterNode()
        
        calculation_questions = [
            "Calculate the profit margin",
            "What is the percentage change?",
            "Compare revenue and expenses",
            "Compute the growth rate"
        ]
        
        for question in calculation_questions:
            state = AgentState(
                question=question,
                query_type=None,
                retrieved_documents=None,
                context=None,
                intermediate_queries=None,
                intermediate_results=None,
                answer=None,
                confidence=None,
                sources=None
            )
            result = router(state)
            assert result['query_type'] == 'multi_step_calculation', \
                f"Failed for question: {question}"


class TestConfiguration:
    """Test configuration settings"""
    
    def test_config_imports(self):
        """Test that config file can be imported"""
        import config
        
        assert hasattr(config, 'RAG_CONFIG')
        assert hasattr(config, 'AGENT_CONFIG')
    
    def test_rag_config_values(self):
        """Test RAG configuration has required values"""
        import config
        
        assert 'embedding_model' in config.RAG_CONFIG
        assert 'chunk_size' in config.RAG_CONFIG
        assert 'chunk_overlap' in config.RAG_CONFIG
        assert 'retrieval_k' in config.RAG_CONFIG


# To run these tests:
# 1. Install pytest: pip install pytest
# 2. Run: pytest tests/test_example.py -v
# 3. For coverage: pytest tests/test_example.py --cov=src

if __name__ == "__main__":
    print("Run with: pytest tests/test_example.py -v")

