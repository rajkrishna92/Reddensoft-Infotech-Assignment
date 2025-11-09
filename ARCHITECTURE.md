# System Architecture - Financial Document Analyzer

## Overview

This document provides a deep dive into the architectural decisions and implementation details of the Financial Document Analyzer Agent.

## Architecture Layers

### 1. Document Processing Layer

**Components**:
- `FinancialDocumentLoader`: Multi-format document parser
- PDF extraction via `pypdf`
- Excel parsing via `pandas` and `openpyxl`

**Design Rationale**:
- **Unified Interface**: All document types convert to LangChain `Document` objects
- **Metadata Preservation**: Source, page/sheet, file type tracked for attribution
- **Structured Text for Tables**: Excel data converted to readable text format optimized for LLM understanding

**Data Flow**:
```
Raw Documents (PDF/Excel) 
  → Parser 
  → Document Objects (with metadata) 
  → Chunking Pipeline
```

### 2. RAG (Retrieval-Augmented Generation) Layer

**Components**:
- `RAGIndexer`: Orchestrates indexing pipeline
- `RecursiveCharacterTextSplitter`: Context-aware chunking
- `HuggingFaceEmbeddings`: Semantic embedding generation
- `FAISS`: Vector similarity search
- `RAGRetriever`: Query interface to vector store

**Design Rationale**:

#### Embedding Model Selection

**Choice**: `sentence-transformers/all-mpnet-base-v2`

**Technical Specifications**:
- Architecture: Microsoft MPNet (Masked and Permuted Pre-training)
- Dimensions: 768
- Max Sequence Length: 384 tokens
- Model Size: ~420MB

**Why This Model**:

1. **Quality**: 
   - Trained on 1B+ sentence pairs
   - State-of-the-art performance on semantic textual similarity benchmarks
   - Better than BERT and RoBERTa-based models on average

2. **Balance**:
   - Not as large as models like `sentence-t5-xxl` (4.5GB)
   - More accurate than smaller models like `all-MiniLM-L6-v2`
   - Sweet spot for accuracy vs. resource usage

3. **Financial Domain**:
   - General-purpose training includes diverse text
   - Captures relationships between financial terms
   - Good at understanding numerical context

4. **Production Readiness**:
   - Widely deployed in production systems
   - Well-maintained and documented
   - No API costs (local inference)

**Alternatives Evaluated**:

| Model | Dimensions | Pros | Cons | Decision |
|-------|-----------|------|------|----------|
| `text-embedding-ada-002` (OpenAI) | 1536 | Highest quality | API costs, latency | Rejected (cost) |
| `all-MiniLM-L6-v2` | 384 | Fast, small | Lower accuracy | Rejected (quality) |
| `instructor-xl` | 768 | Task-specific | Complex setup | Rejected (complexity) |
| `all-mpnet-base-v2` | 768 | **Balanced** | - | ✅ **Selected** |

#### Chunking Strategy

**Choice**: `RecursiveCharacterTextSplitter`

**Parameters**:
```python
chunk_size = 1000        # characters
chunk_overlap = 200      # characters
separators = ["\n\n", "\n", ". ", ", ", " "]
```

**Why This Strategy**:

1. **Semantic Coherence**:
   - Respects natural text boundaries (paragraphs → sentences → words)
   - Avoids breaking mid-sentence or mid-number
   - Critical for financial data where "Revenue: $5" must stay together

2. **Chunk Size (1000 chars)**:
   - ≈ 200-250 tokens (well within model context)
   - Captures complete financial statements/metrics with context
   - Not too large (avoiding diluted relevance)
   - Not too small (avoiding fragmented information)

3. **Overlap (200 chars)**:
   - 20% overlap prevents information loss at boundaries
   - Ensures questions spanning chunk edges get answered
   - Example: "Q1 revenue was $X, leading to..." won't be split

4. **Hierarchical Separators**:
   - Tries "\n\n" (paragraph break) first → most semantic
   - Falls back to "\n" (line break)
   - Then ". " (sentence end)
   - Finally " " (word boundary) as last resort

**Alternatives Evaluated**:

| Strategy | Pros | Cons | Decision |
|----------|------|------|----------|
| Fixed-size splitting | Simple, fast | Breaks semantics | Rejected |
| Semantic chunking (LLM-based) | Best coherence | Slow, expensive | Rejected (overkill) |
| Token-based splitting | Token-aware | Still arbitrary breaks | Rejected |
| **Recursive character** | **Balance** | - | ✅ **Selected** |

#### Vector Store Selection

**Choice**: `FAISS` (Facebook AI Similarity Search)

**Technical Specifications**:
- Index Type: Flat (exact search)
- Distance Metric: L2 (Euclidean) / Cosine similarity
- Persistence: Local file system
- Memory: In-memory index for fast queries

**Why FAISS**:

1. **Performance**:
   - Optimized C++ implementation
   - Sub-millisecond search on 10K+ vectors
   - Efficient memory usage

2. **Simplicity**:
   - No external services or databases
   - Easy serialization (save/load)
   - No configuration overhead

3. **Accuracy**:
   - Flat index = exact nearest neighbor search
   - No approximation errors
   - Perfect for datasets under 1M vectors

4. **Deployment**:
   - Single-file persistence
   - No infrastructure dependencies
   - Works offline

**Alternatives Evaluated**:

| Store | Pros | Cons | Decision |
|-------|------|------|----------|
| **FAISS** | **Fast, simple, local** | No persistence layer | ✅ **Selected** |
| ChromaDB | Built-in persistence | Heavier dependency | Rejected (overkill) |
| Pinecone | Managed, scalable | External service, cost | Rejected (infra) |
| Qdrant | Feature-rich | Complex setup | Rejected (complexity) |
| Weaviate | Production-grade | Requires Docker | Rejected (infra) |

### 3. Agent Orchestration Layer (LangGraph)

**Components**:
- `AgentState`: Typed state dictionary
- `RouterNode`: Query classification
- `RAGRetrievalNode`: Simple Q&A execution
- `CalculationAgentNode`: Multi-step reasoning
- `StateGraph`: Workflow orchestration

**Design Rationale**:

#### Why LangGraph vs Alternatives

**LangGraph Advantages**:

1. **Explicit Workflows**:
   - Graph structure makes logic visible
   - Easy to debug (see which node failed)
   - Clear data flow through states

2. **Conditional Routing**:
   - Native support for branching logic
   - Type-safe routing functions
   - No complex if-else chains

3. **State Management**:
   - Automatic state passing
   - Typed state for safety
   - Immutable updates (functional)

4. **Extensibility**:
   - Add nodes without rewriting logic
   - Modify edges independently
   - Compose sub-graphs

**Alternatives Considered**:

| Framework | Pros | Cons | Decision |
|-----------|------|------|----------|
| **LangGraph** | **Explicit, visual, flexible** | - | ✅ **Selected** |
| LangChain LCEL | Composable chains | Hard to visualize | Rejected |
| Custom code | Full control | Reinventing wheel | Rejected |
| AutoGPT-style | Autonomous | Less control | Rejected |

#### Node Design

**Router Node**:
- **Function**: Binary classification (direct_qa vs multi_step_calculation)
- **Method**: Rule-based keyword detection
- **Why not LLM**: Faster, cheaper, reliable for clear patterns
- **Keywords Tracked**:
  - Calculation: `calculate, percentage, increase, decrease, compare`
  - Multi-step: `and, then, both, also`

**RAG Retrieval Node**:
- **Function**: Standard RAG pipeline
- **Steps**:
  1. Query → Vector store (k=4)
  2. Format context with metadata
  3. Generate answer (LLM or rule-based)
  4. Extract sources
- **Optimization**: Batched embedding for multiple queries

**Calculation Agent Node**:
- **Function**: Multi-step reasoning workflow
- **Steps**:
  1. Decompose question → sub-queries
  2. For each sub-query:
     - Targeted retrieval (k=3)
     - Extract numerical values
     - Store intermediate result
  3. Perform calculation
  4. Synthesize final answer
- **Numerical Extraction**: Regex pattern matching currency/numbers
- **Calculation Logic**: Pattern-based (percentage, difference, ratio)

#### State Flow

```python
AgentState:
  question: str                      # User input
  query_type: str                    # Router output
  retrieved_documents: List[Doc]     # RAG retrieval output
  context: str                       # Formatted context
  intermediate_queries: List[str]    # Calc agent decomposition
  intermediate_results: List[dict]   # Calc agent sub-results
  answer: str                        # Final answer
  sources: List[str]                 # Attribution
```

**State Design Principles**:
1. **Immutability**: Each node returns new state (functional)
2. **Completeness**: All info needed for any node present
3. **Traceability**: Can reconstruct entire reasoning path
4. **Type Safety**: TypedDict for IDE support and validation

#### Conditional Edges

**Implementation**:
```python
def _route_query(state: AgentState) -> Literal["direct_qa", "multi_step_calculation"]:
    return state['query_type']

workflow.add_conditional_edges(
    "router",
    _route_query,
    {
        "direct_qa": "rag_retrieval",
        "multi_step_calculation": "calculation_agent"
    }
)
```

**Design Benefits**:
- Type-safe routing with Literal types
- Centralized routing logic
- Easy to add new paths
- Clear mapping in code

### 4. Application Layer

**Components**:
- `FinancialAnalyzer`: Main application class
- `main.py`: CLI interface
- `config.py`: Configuration management

**Design Patterns**:

1. **Facade Pattern**: `FinancialAnalyzer` provides simple interface
2. **Strategy Pattern**: Configurable embedding and LLM choices
3. **Builder Pattern**: Step-by-step setup with `setup()`

## Data Flow

### Indexing Pipeline

```
1. Document Loading
   data/financial_documents/*.{pdf,xlsx}
   → FinancialDocumentLoader
   → List[Document]

2. Text Chunking
   List[Document]
   → RecursiveCharacterTextSplitter
   → List[Document] (chunked, with metadata)

3. Embedding Generation
   List[Document]
   → HuggingFaceEmbeddings.embed_documents()
   → List[Vector(768)]

4. Index Creation
   List[Vector] + List[Document]
   → FAISS.from_documents()
   → FAISS index

5. Persistence
   FAISS index
   → save_local()
   → vector_store/index.faiss + vector_store/index.pkl
```

### Query Pipeline

```
1. User Query
   "What was revenue in Q1?"
   → AgentState(question=...)

2. Router Node
   AgentState
   → Keyword analysis
   → query_type = "direct_qa"

3. Conditional Edge
   query_type
   → Route to RAG Retrieval Node

4. RAG Retrieval Node
   a. Embedding: question → Vector(768)
   b. Search: FAISS.similarity_search(vector, k=4)
   c. Retrieve: List[Document(4)]
   d. Format: Documents → context string
   e. Generate: context + question → answer

5. End
   AgentState(answer=..., sources=...)
   → Display to user
```

### Multi-Step Calculation Pipeline

```
1. User Query
   "What was revenue in Q1 and Q2? Calculate the change."
   → AgentState(question=...)

2. Router Node
   → Detects "and", "calculate"
   → query_type = "multi_step_calculation"

3. Conditional Edge
   → Route to Calculation Agent Node

4. Calculation Agent Node
   a. Decompose:
      "What was revenue in Q1 and Q2? Calculate the change."
      → ["What was revenue in Q1?", "What was revenue in Q2?"]
   
   b. Execute Sub-Query 1:
      - Retrieval: "revenue Q1" → k=3 docs
      - Extract: regex → [5000000, 5.0, ...]
      - Store: {query: "...", numbers: [...], context: "..."}
   
   c. Execute Sub-Query 2:
      - Retrieval: "revenue Q2" → k=3 docs
      - Extract: regex → [6000000, 6.0, ...]
      - Store: {query: "...", numbers: [...], context: "..."}
   
   d. Calculate:
      - Pattern: "calculate the change"
      - Numbers: [5000000, 6000000]
      - Compute: (6000000 - 5000000) / 5000000 * 100 = 20%
   
   e. Synthesize:
      "Q1 Revenue: $5,000,000
       Q2 Revenue: $6,000,000
       Change: +20% increase"

5. End
   AgentState(
     answer="...",
     intermediate_queries=[...],
     intermediate_results=[...],
     sources=[...]
   )
```

## Performance Considerations

### Indexing Performance

**Bottlenecks**:
1. PDF parsing: ~1-2 sec/page (CPU-bound)
2. Embedding generation: ~0.1 sec/chunk (model inference)
3. Index creation: ~0.01 sec/1000 vectors (fast)

**Optimizations**:
- Batch embedding generation (default in sentence-transformers)
- Cache parsed documents
- Persist index to avoid re-indexing

**Scalability**:
- Current: ~100 documents, ~1000 chunks
- Limit: ~100K chunks before FAISS flat index becomes slow
- Solution: Use FAISS IVF (inverted file) index for larger datasets

### Query Performance

**Latency Breakdown** (typical):
```
Router Node:          ~0.01s  (keyword matching)
Vector Search:        ~0.05s  (FAISS lookup)
Context Formatting:   ~0.01s  (string operations)
Answer Generation:    ~0.5s   (local) or ~1-2s (LLM API)
──────────────────────────────
Total (Direct Q&A):   ~0.57s  (local) or ~1.5s (LLM)

Multi-step (3 steps): ~1.5s   (local) or ~4s (LLM)
```

**Optimization Opportunities**:
1. **Caching**: Cache embeddings for common queries
2. **Parallel Retrieval**: Multi-thread sub-queries in calc agent
3. **Model Quantization**: Use quantized embeddings (384d vs 768d)
4. **Approximate Search**: FAISS HNSW for large datasets

### Memory Usage

**Components**:
```
Embedding Model:      ~420 MB  (model weights)
FAISS Index:          ~3 MB    (per 1000 chunks * 768d * 4 bytes)
Document Store:       ~1 MB    (per 1000 chunks * 1KB avg)
Runtime Overhead:     ~100 MB  (Python + libraries)
──────────────────────────────
Total (1000 chunks):  ~524 MB
```

**Scalability**:
- Linear growth with document count
- 10K documents ≈ 50K chunks ≈ 1.5 GB memory

## Security Considerations

### Current Implementation

1. **Data Privacy**: All processing local (no external API calls by default)
2. **Input Validation**: Basic type checking on queries
3. **File Access**: Limited to configured data directory

### Production Hardening

For production deployment, add:

1. **Input Sanitization**:
   - Validate query length
   - Filter malicious patterns
   - Rate limiting

2. **File Security**:
   - Verify file types before parsing
   - Scan for malware
   - Restrict file access

3. **API Security** (if exposing as API):
   - Authentication (JWT, API keys)
   - Authorization (role-based access)
   - HTTPS only

4. **Data Encryption**:
   - Encrypt vector store at rest
   - Encrypt sensitive document content
   - Secure API keys in secrets manager

## Testing Strategy

### Unit Tests (Recommended)

```python
# test_document_loader.py
def test_pdf_loading():
    loader = FinancialDocumentLoader("test_data")
    docs = loader.load_pdf("sample.pdf")
    assert len(docs) > 0
    assert docs[0].metadata['file_type'] == 'pdf'

# test_rag_indexing.py
def test_chunking():
    indexer = RAGIndexer()
    docs = [Document(page_content="x" * 2000)]
    chunks = indexer.chunk_documents(docs)
    assert len(chunks) >= 2  # Should split

# test_agent_nodes.py
def test_router_classification():
    router = RouterNode()
    state = {"question": "Calculate the percentage change"}
    result = router(state)
    assert result['query_type'] == 'multi_step_calculation'
```

### Integration Tests

```python
def test_end_to_end_qa():
    analyzer = FinancialAnalyzer()
    analyzer.setup()
    result = analyzer.query("What is the revenue?")
    assert result['answer'] is not None
    assert len(result['sources']) > 0
```

### Performance Tests

```python
def test_query_latency():
    analyzer = FinancialAnalyzer()
    analyzer.setup()
    
    start = time.time()
    result = analyzer.query("What is the revenue?")
    latency = time.time() - start
    
    assert latency < 2.0  # Should complete in 2s
```

## Future Enhancements

### 1. Advanced RAG Techniques

- **Hybrid Search**: Combine dense (vector) + sparse (BM25) retrieval
- **Re-ranking**: Use cross-encoder for better relevance
- **Query Expansion**: Generate multiple query variations
- **Parent Document Retrieval**: Retrieve chunks but return full context

### 2. Better LLM Integration

- **Function Calling**: Use native tool calling APIs
- **Streaming**: Stream answers token-by-token
- **Fine-tuning**: Fine-tune on financial domain
- **Local LLM**: Use Llama 2 or Mistral for privacy

### 3. Enhanced Calculations

- **Expression Parser**: Parse mathematical expressions from text
- **Tool Integration**: Use Python REPL or calculator tools
- **Unit Awareness**: Handle currency conversion, percentages correctly
- **Validation**: Cross-check extracted values for consistency

### 4. User Experience

- **Web UI**: React/Streamlit interface
- **Visualization**: Charts for financial metrics
- **History**: Save query history
- **Feedback Loop**: Learn from user corrections

### 5. Production Features

- **API**: REST API with FastAPI
- **Monitoring**: Prometheus metrics, logging
- **A/B Testing**: Compare different configurations
- **CI/CD**: Automated testing and deployment

## Conclusion

This architecture demonstrates a production-ready approach to building RAG-powered agents with LangGraph. The design prioritizes:

1. **Modularity**: Clear separation of concerns
2. **Extensibility**: Easy to add features
3. **Debuggability**: Explicit workflows and state
4. **Performance**: Optimized for speed and accuracy
5. **Maintainability**: Clean code, well-documented

The system successfully handles both simple Q&A and complex multi-step reasoning, making it suitable for real-world financial document analysis tasks.

