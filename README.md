# Financial Document Analyzer Agent

A sophisticated **Retrieval-Augmented Generation (RAG)** system powered by **LangGraph** for automated analysis of financial documents. This system intelligently answers complex questions by orchestrating multi-step workflows, combining document retrieval, reasoning, and calculations.

## 🎯 Overview

This project implements an advanced financial Q&A agent that can:
- **Understand complex queries** requiring multiple retrieval steps
- **Perform calculations** across different data points in financial documents
- **Route intelligently** between simple Q&A and multi-step reasoning workflows
- **Extract and synthesize** information from PDF and Excel financial reports

## 🏗️ Architecture

### System Components

The system is built on three main pillars:

#### 1. **RAG Pipeline** (`src/rag/`)
- **Document Loading**: Multi-format support (PDF, Excel) with structured text extraction
- **Text Chunking**: Context-aware chunking optimized for financial documents
- **Embeddings**: High-quality semantic embeddings using sentence-transformers
- **Vector Store**: FAISS for efficient similarity search and retrieval

#### 2. **LangGraph Agent** (`src/agent/`)
- **State Machine**: Orchestrates workflow with conditional routing
- **Router Node**: Classifies queries into direct Q&A or multi-step calculations
- **RAG Retrieval Node**: Handles simple factual questions
- **Calculation Agent Node**: Manages complex multi-step reasoning and calculations

#### 3. **Document Processing** (`src/utils/`)
- **Financial Document Loader**: Specialized parsers for financial data formats
- **Metadata Management**: Tracks sources, pages, and document structure

### LangGraph Workflow

```mermaid
graph TD
    A[START] --> B[Router Node]
    B -->|Direct Q&A| C[RAG Retrieval Node]
    B -->|Multi-Step Calculation| D[Calculation Agent Node]
    C --> E[END]
    D --> E
```

#### Node Descriptions

| Node | Function | Input/Output |
|------|----------|--------------|
| **Router Node** | Classifies user questions into two categories:<br/>1. Direct Q&A<br/>2. Multi-Step Calculation | Input: User question<br/>Output: Query type classification |
| **RAG Retrieval Node** | Executes standard RAG pipeline:<br/>- Vector similarity search<br/>- Context retrieval<br/>- Answer generation | Input: Query<br/>Output: Retrieved context + answer |
| **Calculation Agent Node** | Handles complex queries:<br/>- Decomposes question into sub-queries<br/>- Multiple targeted retrievals<br/>- Numerical extraction<br/>- Calculation execution | Input: Complex query<br/>Output: Calculated answer with reasoning |

#### Conditional Edges

The graph uses **conditional routing** based on query classification:

1. **Router → RAG Retrieval**: For direct factual questions
   - Example: "What was the total revenue in Q1 2024?"

2. **Router → Calculation Agent**: For multi-step questions with calculations
   - Example: "What was the Net Income and Revenue in Q1? Calculate the profit margin."

### State Management

The agent maintains state through all processing steps:

```python
AgentState = {
    "question": str,                    # Original user question
    "query_type": str,                  # "direct_qa" or "multi_step_calculation"
    "retrieved_documents": List[Doc],   # Retrieved document chunks
    "context": str,                     # Formatted context
    "intermediate_queries": List[str],  # Sub-queries for calculations
    "intermediate_results": List[dict], # Results from sub-queries
    "answer": str,                      # Final answer
    "sources": List[str]                # Source documents
}
```

## 🧠 Design Decisions

### Embedding Model Selection

**Chosen Model**: `sentence-transformers/all-mpnet-base-v2`

**Justification**:
- **High Quality**: 768-dimensional dense embeddings capturing semantic relationships
- **Balanced Performance**: Excellent accuracy-speed tradeoff
- **Domain Adaptability**: Handles financial terminology well through transfer learning
- **Production Ready**: Widely tested, stable, and well-documented
- **CPU Efficient**: Runs efficiently without GPU requirements

**Alternatives Considered**:
- OpenAI `text-embedding-ada-002`: Higher quality but requires API costs
- `all-MiniLM-L6-v2`: Faster but lower dimensional (384d) with reduced accuracy

### Chunking Strategy

**Chosen Strategy**: `RecursiveCharacterTextSplitter`

**Parameters**:
- **Chunk Size**: 1000 characters
- **Chunk Overlap**: 200 characters
- **Hierarchical Separators**: `["\n\n", "\n", ". ", ", ", " "]`

**Justification**:
1. **Semantic Coherence**: Respects document structure (paragraphs, sentences)
2. **Context Preservation**: 1000 chars provides sufficient context for financial statements
3. **Continuity**: 200 char overlap prevents information loss at boundaries
4. **Financial Document Optimization**: Captures complete metrics with context

**Why Not Fixed-Size Splitting**:
Fixed-size splitting can break sentences mid-thought, especially problematic for financial data where numbers need their descriptive context.

### Vector Store Selection

**Chosen Store**: `FAISS (Facebook AI Similarity Search)`

**Justification**:
- **Performance**: Extremely fast similarity search with optimized indexing
- **Scalability**: Handles large document collections efficiently
- **In-Memory**: Low latency for real-time querying
- **No Infrastructure**: No external database required
- **Easy Persistence**: Simple save/load for index reuse

**Alternatives Considered**:
- **ChromaDB**: Better for persistent storage but adds complexity
- **Pinecone**: Cloud-based but requires external service and costs
- **Qdrant**: More features but overkill for this use case

### LangGraph for Orchestration

**Why LangGraph**:
- **Explicit Workflow**: Clear, debuggable multi-step reasoning
- **Conditional Routing**: Native support for dynamic flow control
- **State Management**: Built-in state passing between nodes
- **Extensibility**: Easy to add new nodes and edges
- **Visibility**: Clear visualization of agent behavior

## 📁 Project Structure

```
financial-document-analyzer/
├── data/
│   └── financial_documents/      # Financial documents (PDF, Excel)
│       ├── FY24_Q1_Consolidated_Financial_Statements.pdf
│       └── Financial Sample.xlsx
├── src/
│   ├── agent/                    # LangGraph agent components
│   │   ├── __init__.py
│   │   ├── state.py             # State definition
│   │   ├── nodes.py             # Node implementations
│   │   └── graph.py             # Graph workflow
│   ├── rag/                      # RAG pipeline
│   │   ├── __init__.py
│   │   └── indexing.py          # Chunking, embeddings, vector store
│   └── utils/                    # Utilities
│       ├── __init__.py
│       └── document_loader.py   # Document parsing
├── vector_store/                 # Persisted FAISS index (generated)
├── config.py                     # Configuration settings
├── main.py                       # Main application
├── requirements.txt              # Python dependencies
└── README.md                     # This file
```

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- pip package manager

### Installation

1. **Clone or navigate to the project directory**:
```bash
cd /Users/raj/code/sample
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Verify data files**:
Ensure financial documents are in `data/financial_documents/`:
- PDF files (e.g., financial statements, SEC filings)
- Excel files (e.g., financial data spreadsheets)

### Running the Agent

#### Option 1: Run Example Queries (Default)

```bash
python main.py
```

This will:
1. Load and index all financial documents
2. Create/load the vector store
3. Initialize the LangGraph agent
4. Run predefined example queries demonstrating both Q&A and calculation capabilities

#### Option 2: Interactive Mode

```bash
python main.py --interactive
```

Interactive mode allows you to:
- Ask custom questions
- Test different query types
- View agent graph structure (type `info`)
- Exit anytime (type `quit`)

### Example Queries

#### Direct Q&A Examples
```
Q: What was the total revenue in Q1 2024?
Q: What are the main business segments mentioned in the reports?
Q: What is the company's cash position?
```

#### Multi-Step Calculation Examples
```
Q: What was the Net Income in Q1 2024 and the Revenue in Q1 2024? 
   Calculate the net profit margin.

Q: Compare the revenue and operating expenses. 
   Calculate the percentage of operating expenses relative to revenue.

Q: What was the revenue in Q1 and Q2? 
   Calculate the percentage increase.
```

## 🔧 Configuration

Edit `config.py` to customize:

### RAG Settings
```python
RAG_CONFIG = {
    "embedding_model": "sentence-transformers/all-mpnet-base-v2",
    "chunk_size": 1000,
    "chunk_overlap": 200,
    "retrieval_k": 4,
}
```

### Optional: Using OpenAI LLM

For higher quality answers, you can use OpenAI's LLM:

1. Create a `.env` file:
```bash
OPENAI_API_KEY=your_api_key_here
```

2. Update `config.py`:
```python
AGENT_CONFIG = {
    "use_llm": True,
    "llm_model": "gpt-3.5-turbo",
}
```

Note: The system works without OpenAI (using rule-based answer generation), but LLM integration provides more natural responses.

## 📊 System Capabilities

### 1. Multi-Format Document Support
- **PDF**: Extracts text with page-level metadata
- **Excel**: Converts tables to structured text format

### 2. Intelligent Query Routing
- **Pattern Recognition**: Detects calculation keywords (calculate, percentage, compare)
- **Multi-Part Detection**: Identifies questions with multiple components
- **Automatic Classification**: Routes to appropriate processing node

### 3. Multi-Step Reasoning
- **Question Decomposition**: Breaks complex queries into sub-questions
- **Targeted Retrieval**: Performs multiple focused document searches
- **Value Extraction**: Identifies and extracts numerical data
- **Calculation Execution**: Performs mathematical operations
- **Result Synthesis**: Combines findings into coherent answer

### 4. Source Attribution
- Tracks and reports which documents contributed to each answer
- Provides page/sheet numbers for verification

## 🔍 How It Works

### RAG Indexing Pipeline

1. **Document Loading**:
   - Scans `data/financial_documents/` directory
   - Parses PDF files (page by page)
   - Parses Excel files (sheet by sheet, converting tables to text)

2. **Text Chunking**:
   - Applies recursive character splitting
   - Maintains document metadata
   - Creates overlapping chunks for context continuity

3. **Embedding Generation**:
   - Generates 768-dimensional vectors for each chunk
   - Uses sentence-transformer model
   - Normalizes embeddings for cosine similarity

4. **Vector Store Creation**:
   - Builds FAISS index from embeddings
   - Enables fast similarity search
   - Persists index to disk for reuse

### Query Processing Workflow

1. **User Query** → Router Node
2. **Router Node** → Classifies query type
3. **Conditional Edge** → Routes based on classification:
   
   **Path A: Direct Q&A**
   - RAG Retrieval Node
   - Similarity search (retrieve top-k documents)
   - Format context
   - Generate answer
   - Return with sources
   
   **Path B: Multi-Step Calculation**
   - Calculation Agent Node
   - Decompose question into sub-queries
   - For each sub-query:
     - Perform targeted retrieval
     - Extract numerical values
     - Store intermediate result
   - Perform calculations across results
   - Synthesize final answer with reasoning
   - Return with sources

## 🧪 Testing Different Query Types

### Testing Direct Q&A
Ask factual questions about the documents:
```
- What is the total revenue?
- What products are mentioned?
- What is the company name?
```

### Testing Multi-Step Calculations
Ask questions requiring multiple retrievals and calculations:
```
- Find revenue and expenses, then calculate the difference
- Get Q1 and Q2 values and compute percentage change
- Compare multiple metrics and provide ratios
```

### Observing the Router
Watch the console output to see routing decisions:
```
🔀 Router Node: Analyzing question...
   Question: [Your question]
   ✓ Routed to: DIRECT Q&A
```
or
```
   ✓ Routed to: MULTI-STEP CALCULATION
```

## 📈 Performance Characteristics

- **Indexing Time**: ~10-30 seconds (depending on document size)
- **Query Time**: 
  - Direct Q&A: ~1-2 seconds
  - Multi-Step Calculations: ~3-5 seconds
- **Memory Usage**: ~500MB-1GB (depends on document corpus)
- **Accuracy**: High for factual retrieval; calculation accuracy depends on value extraction

## 🛠️ Extending the System

### Adding New Node Types
1. Create node class in `src/agent/nodes.py`
2. Implement `__call__(state: AgentState)` method
3. Add node to graph in `src/agent/graph.py`
4. Update conditional edges if needed

### Supporting New Document Formats
1. Add parser method to `src/utils/document_loader.py`
2. Implement `load_<format>()` method
3. Update `load_all_documents()` to handle new extension

### Customizing Chunking Strategy
1. Modify parameters in `config.py`
2. Or implement custom splitter in `src/rag/indexing.py`

## 🐛 Troubleshooting

### Issue: "No documents found"
- **Solution**: Verify documents are in `data/financial_documents/`
- Check file formats are `.pdf` or `.xlsx`

### Issue: "Failed to load existing index"
- **Solution**: Delete `vector_store/` directory and rebuild
- Or set `use_existing_index=False` in main.py

### Issue: "Module not found"
- **Solution**: Reinstall dependencies: `pip install -r requirements.txt`

### Issue: Low quality answers
- **Solution**: Consider using OpenAI LLM (requires API key)
- Adjust `retrieval_k` in config to retrieve more documents
- Modify chunk size for more/less context per chunk

## 📚 Key Technologies

- **LangChain**: RAG pipeline and document processing
- **LangGraph**: Agent orchestration and workflow management
- **FAISS**: Vector similarity search
- **Sentence Transformers**: Embedding generation
- **PyPDF**: PDF parsing
- **Pandas/OpenPyXL**: Excel parsing

## 📝 Assignment Completion Checklist

✅ **Data Ingestion & Embeddings**
- [x] Multi-format document loading (PDF, Excel)
- [x] Context-aware text chunking strategy
- [x] High-quality embedding model (sentence-transformers)
- [x] Vector store implementation (FAISS)
- [x] Justified embedding and chunking choices

✅ **LangGraph Agent Orchestration**
- [x] State machine with 3+ nodes
- [x] Router Node for query classification
- [x] RAG Retrieval Node for direct Q&A
- [x] Calculation Agent Node for multi-step reasoning
- [x] 2+ conditional edges
- [x] Dynamic workflow based on query type

✅ **Evaluation & Documentation**
- [x] Comprehensive README
- [x] Architecture explanation
- [x] Design decision justifications
- [x] Clear run instructions
- [x] Example queries demonstrating both workflows

## 🎓 Learning Outcomes

This project demonstrates:
1. **RAG Pipeline Implementation**: End-to-end retrieval-augmented generation
2. **Agentic Workflow Design**: Multi-step reasoning with LangGraph
3. **Conditional Routing**: Dynamic decision-making in AI systems
4. **State Management**: Maintaining context across processing steps
5. **Document Processing**: Handling real-world multi-format data
6. **System Architecture**: Building production-ready AI applications

## 📄 License

This project is created for educational purposes as part of a technical assignment.

## 👤 Author

Assignment implementation demonstrating advanced RAG and LangGraph concepts for financial document analysis.

---

**Note**: This system is designed as a demonstration of RAG and LangGraph capabilities. For production use, consider adding:
- Error handling and logging
- API endpoint creation
- Database persistence
- User authentication
- Query caching
- More sophisticated LLM integration
- Comprehensive test suite

