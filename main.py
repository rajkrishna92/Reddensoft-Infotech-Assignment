"""
Financial Document Analyzer Agent - Main Application

This script demonstrates the complete RAG pipeline and LangGraph agent workflow.
"""
import os
from pathlib import Path
from typing import Optional

from src.utils.document_loader import FinancialDocumentLoader
from src.rag.indexing import RAGIndexer, RAGRetriever
from src.agent.graph import FinancialDocumentAgent
from langchain_openai import ChatOpenAI
from config import OPENAI_API_KEY, AGENT_CONFIG

# Initialize LLM if API key is available
# ChatOpenAI automatically reads OPENAI_API_KEY from environment
llm = None
if OPENAI_API_KEY:
    llm = ChatOpenAI(
        model=AGENT_CONFIG.get("llm_model", "gpt-3.5-turbo"),
        temperature=AGENT_CONFIG.get("temperature", 0.0)
    )

class FinancialAnalyzer:
    """
    Main application class for the Financial Document Analyzer.
    """
    
    def __init__(
        self,
        data_dir: str = "data/financial_documents",
        vector_store_path: str = "vector_store",
        use_existing_index: bool = True
    ):
        """
        Initialize the Financial Analyzer.
        
        Args:
            data_dir: Directory containing financial documents
            vector_store_path: Path to save/load vector store
            use_existing_index: If True, try to load existing index; otherwise rebuild
        """
        self.data_dir = data_dir
        self.vector_store_path = vector_store_path
        self.use_existing_index = use_existing_index
        
        self.agent: Optional[FinancialDocumentAgent] = None
        
    def setup(self):
        """
        Setup the complete pipeline: load documents, create index, initialize agent.
        """
        print("\n" + "=" * 80)
        print("Financial Document Analyzer - Setup")
        print("=" * 80)
        
        # Initialize indexer
        indexer = RAGIndexer(
            embedding_model="sentence-transformers/all-mpnet-base-v2",
            chunk_size=1000,
            chunk_overlap=200,
            vector_store_path=self.vector_store_path
        )
        
        # Try to load existing index
        if self.use_existing_index and Path(self.vector_store_path).exists():
            print(f"\n📂 Loading existing vector store...")
            try:
                vector_store = indexer.load_vector_store()
            except Exception as e:
                print(f"⚠️  Failed to load existing index: {e}")
                print("   Building new index...")
                vector_store = self._build_new_index(indexer)
        else:
            vector_store = self._build_new_index(indexer)
        
        # Create retriever
        retriever = RAGRetriever(vector_store, k=4)
        
        # Initialize agent
        print("\n🤖 Initializing LangGraph Agent...")
        self.agent = FinancialDocumentAgent(retriever=retriever, llm=llm)
        
        print("\n" + "=" * 80)
        print("Setup Complete - Ready to Process Queries")
        print("=" * 80 + "\n")
        
    def _build_new_index(self, indexer: RAGIndexer):
        """Build a new vector store index."""
        # Load documents
        loader = FinancialDocumentLoader(self.data_dir)
        documents = loader.load_all_documents()
        
        if not documents:
            raise ValueError(f"No documents found in {self.data_dir}")
        
        # Index documents
        vector_store = indexer.index_documents(documents)
        
        return vector_store
    
    def query(self, question: str) -> dict:
        """
        Process a query through the agent.
        
        Args:
            question: User's question
            
        Returns:
            Agent response dictionary
        """
        if self.agent is None:
            raise RuntimeError("Agent not initialized. Call setup() first.")
        
        result = self.agent.invoke(question)
        return result
    
    def display_result(self, result: dict):
        """
        Display the agent's result in a formatted way.
        
        Args:
            result: Agent result dictionary
        """
        print("\n" + "=" * 80)
        print("ANSWER")
        print("=" * 80)
        print(f"\n{result.get('answer', 'No answer generated')}\n")
        
        if result.get('sources'):
            print("-" * 80)
            print("SOURCES")
            print("-" * 80)
            for source in result['sources']:
                print(f"  • {source}")
            print()
        
        print("=" * 80 + "\n")
    
    def get_graph_info(self):
        """Display information about the agent's graph structure."""
        if self.agent is None:
            raise RuntimeError("Agent not initialized. Call setup() first.")
        
        info = self.agent.get_graph_info()
        
        print("\n" + "=" * 80)
        print("LANGGRAPH AGENT STRUCTURE")
        print("=" * 80)
        print(f"\nNodes: {', '.join(info['nodes'])}")
        print(f"\nEntry Point: {info['entry_point']}")
        print("\nEdges:")
        for node, targets in info['edges'].items():
            print(f"  {node} → {', '.join(targets)}")
        print("\nConditional Edges:")
        for node, details in info['conditional_edges'].items():
            print(f"  {node}:")
            print(f"    Condition: {details['condition']}")
            print(f"    Routes:")
            for condition, target in details['routes'].items():
                print(f"      - {condition} → {target}")
        print("\n" + "=" * 80 + "\n")


def run_example_queries():
    """
    Run example queries demonstrating different capabilities.
    """
    # Initialize analyzer
    analyzer = FinancialAnalyzer(
        data_dir="data/financial_documents",
        vector_store_path="vector_store",
        use_existing_index=True
    )
    
    # Setup
    analyzer.setup()
    
    # Display graph structure
    analyzer.get_graph_info()
    
    # Example queries
    example_queries = [
        # Direct Q&A Examples
        {
            "type": "Direct Q&A",
            "question": "What was the total revenue in Q1 2024?"
        },
        {
            "type": "Direct Q&A",
            "question": "What are the main products or segments mentioned in the financial reports?"
        },
        
        # Multi-Step Calculation Examples
        {
            "type": "Multi-Step Calculation",
            "question": "What was the Net Income in Q1 2024 and what was the Revenue in Q1 2024? Calculate the net profit margin."
        },
        {
            "type": "Multi-Step Calculation",
            "question": "Compare the revenue and operating expenses. Calculate the percentage of operating expenses relative to revenue."
        }
    ]
    
    print("\n" + "=" * 80)
    print("RUNNING EXAMPLE QUERIES")
    print("=" * 80 + "\n")
    
    for i, example in enumerate(example_queries, 1):
        print(f"\n{'#' * 80}")
        print(f"Example {i}: {example['type']}")
        print(f"{'#' * 80}\n")
        
        # Process query
        result = analyzer.query(example['question'])
        
        # Display result
        analyzer.display_result(result)
        
        # Add separator between examples
        if i < len(example_queries):
            print("\n" + "~" * 80 + "\n")


def interactive_mode():
    """
    Run in interactive mode for manual testing.
    """
    # Initialize analyzer
    analyzer = FinancialAnalyzer(
        data_dir="data/financial_documents",
        vector_store_path="vector_store",
        use_existing_index=True
    )
    
    # Setup
    analyzer.setup()
    
    print("\n" + "=" * 80)
    print("INTERACTIVE MODE")
    print("=" * 80)
    print("\nEnter your questions about the financial documents.")
    print("Type 'info' to see the agent graph structure.")
    print("Type 'quit' or 'exit' to stop.\n")
    
    while True:
        try:
            question = input("❓ Your question: ").strip()
            
            if not question:
                continue
            
            if question.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Goodbye!\n")
                break
            
            if question.lower() == 'info':
                analyzer.get_graph_info()
                continue
            
            # Process query
            result = analyzer.query(question)
            
            # Display result
            analyzer.display_result(result)
            
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!\n")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}\n")


if __name__ == "__main__":
    import sys
    
    # Check command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        interactive_mode()
    else:
        run_example_queries()

