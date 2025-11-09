"""
RAG Indexing Pipeline
Handles text chunking, embeddings, and vector store creation
"""
from typing import List, Optional
import pickle
from pathlib import Path

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.docstore.document import Document
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings


class RAGIndexer:
    """
    RAG Indexing Pipeline for Financial Documents.
    
    This class implements a full RAG pipeline including:
    - Context-aware text chunking optimized for financial documents
    - High-quality embeddings using sentence-transformers
    - FAISS vector store for efficient similarity search
    """
    
    def __init__(
        self,
        embedding_model: str = "sentence-transformers/all-mpnet-base-v2",
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        vector_store_path: Optional[str] = None
    ):
        """
        Initialize the RAG indexer.
        
        Args:
            embedding_model: Name of the sentence-transformer model to use.
                           Default: all-mpnet-base-v2 (high quality, 768 dimensions)
            chunk_size: Size of text chunks in characters
            chunk_overlap: Overlap between chunks to maintain context
            vector_store_path: Path to save/load the vector store
        """
        self.embedding_model_name = embedding_model
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.vector_store_path = vector_store_path
        
        # Initialize embeddings model
        print(f"\n🔧 Initializing embedding model: {embedding_model}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=embedding_model,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        # Initialize text splitter with financial document-aware settings
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            # Separators optimized for financial documents
            separators=[
                "\n\n",  # Paragraph breaks
                "\n",    # Line breaks
                ". ",    # Sentences
                ", ",    # Clauses
                " ",     # Words
                ""       # Characters
            ],
            keep_separator=True
        )
        
        self.vector_store: Optional[FAISS] = None
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        Split documents into chunks using context-aware chunking.
        
        The recursive character splitter maintains semantic coherence by:
        - Respecting paragraph and sentence boundaries
        - Maintaining overlap between chunks for context continuity
        - Preserving metadata from source documents
        
        Args:
            documents: List of Document objects
            
        Returns:
            List of chunked Document objects
        """
        print(f"\n📄 Chunking {len(documents)} documents...")
        print(f"   Chunk size: {self.chunk_size} characters")
        print(f"   Chunk overlap: {self.chunk_overlap} characters")
        
        chunks = self.text_splitter.split_documents(documents)
        
        # Add chunk metadata
        for i, chunk in enumerate(chunks):
            chunk.metadata['chunk_id'] = i
        
        print(f"✓ Created {len(chunks)} chunks")
        
        return chunks
    
    def create_vector_store(self, chunks: List[Document]) -> FAISS:
        """
        Create FAISS vector store from document chunks.
        
        FAISS (Facebook AI Similarity Search) provides:
        - Fast similarity search using vector embeddings
        - Efficient in-memory indexing
        - Support for various distance metrics
        
        Args:
            chunks: List of chunked Document objects
            
        Returns:
            FAISS vector store
        """
        print(f"\n🔍 Creating vector store with {len(chunks)} chunks...")
        print(f"   Embedding dimension: 768")
        
        # Create FAISS vector store
        vector_store = FAISS.from_documents(
            documents=chunks,
            embedding=self.embeddings
        )
        
        print(f"✓ Vector store created successfully")
        
        self.vector_store = vector_store
        return vector_store
    
    def save_vector_store(self, path: Optional[str] = None):
        """
        Save the vector store to disk.
        
        Args:
            path: Path to save the vector store (uses default if not provided)
        """
        if self.vector_store is None:
            raise ValueError("No vector store to save. Create one first.")
        
        save_path = path or self.vector_store_path
        if save_path is None:
            raise ValueError("No save path specified")
        
        save_path = Path(save_path)
        save_path.mkdir(parents=True, exist_ok=True)
        
        print(f"\n💾 Saving vector store to: {save_path}")
        
        # Save FAISS index
        self.vector_store.save_local(str(save_path))
        
        print("✓ Vector store saved successfully")
    
    def load_vector_store(self, path: Optional[str] = None) -> FAISS:
        """
        Load a vector store from disk.
        
        Args:
            path: Path to load the vector store from
            
        Returns:
            Loaded FAISS vector store
        """
        load_path = path or self.vector_store_path
        if load_path is None:
            raise ValueError("No load path specified")
        
        load_path = Path(load_path)
        if not load_path.exists():
            raise ValueError(f"Vector store not found at: {load_path}")
        
        print(f"\n📂 Loading vector store from: {load_path}")
        
        # Load FAISS index
        self.vector_store = FAISS.load_local(
            str(load_path),
            self.embeddings,
            allow_dangerous_deserialization=True
        )
        
        print("✓ Vector store loaded successfully")
        
        return self.vector_store
    
    def index_documents(self, documents: List[Document]) -> FAISS:
        """
        Complete indexing pipeline: chunk documents and create vector store.
        
        Args:
            documents: List of Document objects to index
            
        Returns:
            Created FAISS vector store
        """
        print("\n" + "=" * 80)
        print("Starting RAG Indexing Pipeline")
        print("=" * 80)
        
        # Step 1: Chunk documents
        chunks = self.chunk_documents(documents)
        
        # Step 2: Create vector store
        vector_store = self.create_vector_store(chunks)
        
        # Step 3: Save if path is specified
        if self.vector_store_path:
            self.save_vector_store()
        
        print("\n" + "=" * 80)
        print("RAG Indexing Pipeline Complete")
        print("=" * 80 + "\n")
        
        return vector_store


class RAGRetriever:
    """
    RAG Retrieval component for querying the vector store.
    """
    
    def __init__(self, vector_store: FAISS, k: int = 4):
        """
        Initialize the retriever.
        
        Args:
            vector_store: FAISS vector store
            k: Number of documents to retrieve
        """
        self.vector_store = vector_store
        self.k = k
    
    def retrieve(self, query: str, k: Optional[int] = None) -> List[Document]:
        """
        Retrieve relevant documents for a query.
        
        Args:
            query: Search query
            k: Number of documents to retrieve (overrides default)
            
        Returns:
            List of relevant Document objects
        """
        k = k or self.k
        results = self.vector_store.similarity_search(query, k=k)
        return results
    
    def retrieve_with_scores(self, query: str, k: Optional[int] = None) -> List[tuple]:
        """
        Retrieve relevant documents with similarity scores.
        
        Args:
            query: Search query
            k: Number of documents to retrieve
            
        Returns:
            List of (Document, score) tuples
        """
        k = k or self.k
        results = self.vector_store.similarity_search_with_score(query, k=k)
        return results

