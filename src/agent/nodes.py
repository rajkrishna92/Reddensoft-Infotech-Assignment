"""
LangGraph Agent Nodes
Implements Router, RAG Retrieval, and Calculation nodes
"""
import re
from typing import List, Dict, Any
from langchain.docstore.document import Document
from langchain_community.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema import HumanMessage, SystemMessage

from .state import AgentState
from ..rag.indexing import RAGRetriever


class RouterNode:
    """
    Router Node: Classifies user questions into query types.
    
    Routes questions to either:
    1. Direct Q&A - Simple factual questions answerable with single retrieval
    2. Multi-Step Calculation - Complex questions requiring multiple retrievals
                                and numerical calculations
    """
    
    def __init__(self, llm=None):
        """
        Initialize the router node.
        
        Args:
            llm: Language model for classification (optional, uses simple rules if None)
        """
        self.llm = llm
        
        # Keywords that suggest multi-step calculations
        self.calculation_keywords = [
            'calculate', 'compute', 'percentage', 'increase', 'decrease',
            'difference', 'ratio', 'compare', 'growth', 'change',
            'sum', 'total', 'average', 'mean', 'multiply', 'divide'
        ]
        
        # Keywords that suggest multi-step queries
        self.multi_step_keywords = [
            'and', 'then', 'also', 'additionally', 'both', 'multiple'
        ]
    
    def __call__(self, state: AgentState) -> AgentState:
        """
        Route the question to appropriate processing path.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state with query_type set
        """
        question = state['question'].lower()
        
        print(f"\n🔀 Router Node: Analyzing question...")
        print(f"   Question: {state['question']}")
        
        # Check if question requires calculations
        has_calculation = any(keyword in question for keyword in self.calculation_keywords)
        
        # Check if question has multiple parts
        has_multiple_parts = any(keyword in question for keyword in self.multi_step_keywords)
        
        # Check for question marks indicating multiple questions
        question_count = question.count('?')
        
        # Decision logic
        if has_calculation or (has_multiple_parts and question_count > 1):
            query_type = "multi_step_calculation"
            print(f"   ✓ Routed to: MULTI-STEP CALCULATION")
        else:
            query_type = "direct_qa"
            print(f"   ✓ Routed to: DIRECT Q&A")
        
        state['query_type'] = query_type
        return state


class RAGRetrievalNode:
    """
    RAG Retrieval Node: Handles simple Q&A with single retrieval.
    
    Executes standard RAG pipeline:
    1. Retrieve relevant documents from vector store
    2. Generate answer using retrieved context
    """
    
    def __init__(self, retriever: RAGRetriever, llm=None):
        """
        Initialize the RAG retrieval node.
        
        Args:
            retriever: RAG retriever instance
            llm: Language model for answer generation (optional)
        """
        self.retriever = retriever
        self.llm = llm
    
    def __call__(self, state: AgentState) -> AgentState:
        """
        Execute RAG retrieval and answer generation.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state with retrieved context and answer
        """
        question = state['question']
        
        print(f"\n📚 RAG Retrieval Node: Processing...")
        
        # Retrieve relevant documents
        retrieved_docs = self.retriever.retrieve(question, k=4)
        
        print(f"   ✓ Retrieved {len(retrieved_docs)} relevant documents")
        
        # Combine context
        context = self._format_context(retrieved_docs)
        
        # Generate answer
        answer = self._generate_answer(question, context)
        
        # Extract sources
        sources = list(set([doc.metadata.get('source', 'Unknown') for doc in retrieved_docs]))
        
        state['retrieved_documents'] = retrieved_docs
        state['context'] = context
        state['answer'] = answer
        state['sources'] = sources
        
        print(f"   ✓ Answer generated")
        
        return state
    
    def _format_context(self, documents: List[Document]) -> str:
        """Format retrieved documents into context string."""
        context_parts = []
        for i, doc in enumerate(documents, 1):
            source = doc.metadata.get('source', 'Unknown')
            page = doc.metadata.get('page', doc.metadata.get('sheet', 'N/A'))
            context_parts.append(
                f"[Source {i}: {source}, Page/Sheet: {page}]\n{doc.page_content}\n"
            )
        return "\n---\n".join(context_parts)
    
    def _generate_answer(self, question: str, context: str) -> str:
        """Generate answer from context."""
        if self.llm:
            return self._generate_with_llm(question, context)
        else:
            return self._generate_simple_answer(question, context)
    
    def _generate_with_llm(self, question: str, context: str) -> str:
        """Generate answer using LLM."""
        prompt = f"""Based on the following context from financial documents, answer the question.
If the information is not in the context, say so.

Context:
{context}

Question: {question}

Answer:"""
        
        response = self.llm.invoke([HumanMessage(content=prompt)])
        return response.content
    
    def _generate_simple_answer(self, question: str, context: str) -> str:
        """Generate simple answer by returning relevant context."""
        return f"Based on the retrieved documents:\n\n{context[:1000]}...\n\n[Note: Using a full LLM would provide a more concise answer]"


class CalculationAgentNode:
    """
    Calculation Agent Node: Handles multi-step calculations.
    
    For complex questions requiring:
    1. Multiple targeted RAG retrievals
    2. Extraction of numerical values
    3. Mathematical calculations
    4. Synthesis of final answer
    """
    
    def __init__(self, retriever: RAGRetriever, llm=None):
        """
        Initialize the calculation agent node.
        
        Args:
            retriever: RAG retriever instance
            llm: Language model for reasoning and calculation
        """
        self.retriever = retriever
        self.llm = llm
    
    def __call__(self, state: AgentState) -> AgentState:
        """
        Execute multi-step calculation workflow.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state with calculation results and final answer
        """
        question = state['question']
        
        print(f"\n🧮 Calculation Agent Node: Processing...")
        
        # Step 1: Decompose the question into sub-queries
        sub_queries = self._decompose_question(question)
        print(f"   ✓ Decomposed into {len(sub_queries)} sub-queries")
        
        # Step 2: Execute targeted retrieval for each sub-query
        intermediate_results = []
        for i, sub_query in enumerate(sub_queries, 1):
            print(f"   → Processing sub-query {i}: {sub_query}")
            result = self._execute_sub_query(sub_query)
            intermediate_results.append(result)
        
        # Step 3: Perform calculations
        final_answer = self._perform_calculations(question, intermediate_results)
        
        # Extract all sources
        all_sources = []
        for result in intermediate_results:
            all_sources.extend(result.get('sources', []))
        sources = list(set(all_sources))
        
        state['intermediate_queries'] = sub_queries
        state['intermediate_results'] = intermediate_results
        state['answer'] = final_answer
        state['sources'] = sources
        
        print(f"   ✓ Calculation complete")
        
        return state
    
    def _decompose_question(self, question: str) -> List[str]:
        """
        Decompose complex question into sub-queries.
        
        Args:
            question: Original complex question
            
        Returns:
            List of sub-queries
        """
        # Simple decomposition based on keywords and structure
        sub_queries = []
        
        # Look for patterns like "X in Q1 and Y in Q2"
        # Pattern 1: Questions with "and"
        if " and " in question.lower():
            parts = re.split(r'\s+and\s+', question, flags=re.IGNORECASE)
            
            # Extract entities and metrics
            for part in parts:
                part = part.strip().rstrip('?').rstrip('.')
                if part:
                    sub_queries.append(part + "?")
        
        # Pattern 2: Questions asking for specific values to calculate
        if "calculate" in question.lower() or "percentage" in question.lower():
            # Extract key financial terms
            terms = self._extract_financial_terms(question)
            for term in terms:
                sub_queries.append(f"What is the {term}?")
        
        # If no decomposition worked, use original question
        if not sub_queries:
            sub_queries = [question]
        
        return sub_queries
    
    def _extract_financial_terms(self, question: str) -> List[str]:
        """Extract financial metrics from question."""
        # Common financial terms
        financial_terms = [
            'revenue', 'net income', 'gross profit', 'operating income',
            'earnings', 'sales', 'assets', 'liabilities', 'equity',
            'cash flow', 'ebitda', 'eps', 'profit margin'
        ]
        
        found_terms = []
        question_lower = question.lower()
        for term in financial_terms:
            if term in question_lower:
                found_terms.append(term)
        
        return found_terms
    
    def _execute_sub_query(self, sub_query: str) -> Dict[str, Any]:
        """
        Execute a single sub-query with targeted retrieval.
        
        Args:
            sub_query: Individual question to answer
            
        Returns:
            Dictionary with query, context, extracted value, and sources
        """
        # Retrieve relevant documents
        retrieved_docs = self.retriever.retrieve(sub_query, k=3)
        
        # Format context
        context = "\n\n".join([doc.page_content for doc in retrieved_docs])
        
        # Extract numerical values
        numbers = self._extract_numbers(context)
        
        # Get sources
        sources = [doc.metadata.get('source', 'Unknown') for doc in retrieved_docs]
        
        result = {
            'query': sub_query,
            'context': context[:500],  # Truncate for storage
            'numbers': numbers,
            'sources': sources
        }
        
        return result
    
    def _extract_numbers(self, text: str) -> List[float]:
        """Extract numerical values from text."""
        # Pattern for numbers with optional currency symbols and commas
        pattern = r'[\$€£]?\s*(\d{1,3}(?:,\d{3})*(?:\.\d+)?)'
        
        matches = re.findall(pattern, text)
        numbers = []
        
        for match in matches:
            try:
                # Remove commas and convert to float
                num = float(match.replace(',', ''))
                numbers.append(num)
            except ValueError:
                continue
        
        return numbers
    
    def _perform_calculations(
        self, 
        original_question: str, 
        intermediate_results: List[Dict[str, Any]]
    ) -> str:
        """
        Perform final calculations based on intermediate results.
        
        Args:
            original_question: Original user question
            intermediate_results: Results from sub-queries
            
        Returns:
            Final answer with calculations
        """
        if self.llm:
            return self._calculate_with_llm(original_question, intermediate_results)
        else:
            return self._calculate_simple(original_question, intermediate_results)
    
    def _calculate_with_llm(
        self, 
        question: str, 
        results: List[Dict[str, Any]]
    ) -> str:
        """Use LLM to perform calculations."""
        results_text = "\n\n".join([
            f"Query: {r['query']}\nExtracted Numbers: {r['numbers']}\nContext: {r['context']}"
            for r in results
        ])
        
        prompt = f"""You are a financial analyst. Based on the following information retrieved from financial documents, answer the question and perform any necessary calculations.

Retrieved Information:
{results_text}

Original Question: {question}

Provide a clear answer with:
1. The relevant values you found
2. The calculation performed
3. The final result

Answer:"""
        
        response = self.llm.invoke([HumanMessage(content=prompt)])
        return response.content
    
    def _calculate_simple(
        self, 
        question: str, 
        results: List[Dict[str, Any]]
    ) -> str:
        """Perform simple calculations without LLM."""
        answer_parts = ["Based on the retrieved information:\n"]
        
        for i, result in enumerate(results, 1):
            answer_parts.append(f"\n{i}. {result['query']}")
            if result['numbers']:
                answer_parts.append(f"   Found values: {result['numbers'][:5]}")
            else:
                answer_parts.append(f"   Context: {result['context'][:200]}...")
        
        # Attempt simple calculation if we have numbers
        all_numbers = []
        for result in results:
            all_numbers.extend(result['numbers'])
        
        if len(all_numbers) >= 2:
            if "percentage" in question.lower() or "increase" in question.lower():
                # Calculate percentage change
                val1, val2 = all_numbers[0], all_numbers[1]
                pct_change = ((val2 - val1) / val1) * 100
                answer_parts.append(f"\n\nCalculation: Percentage change = (({val2} - {val1}) / {val1}) × 100 = {pct_change:.2f}%")
            elif "difference" in question.lower():
                val1, val2 = all_numbers[0], all_numbers[1]
                diff = abs(val2 - val1)
                answer_parts.append(f"\n\nCalculation: Difference = |{val2} - {val1}| = {diff:,.2f}")
        
        answer_parts.append("\n\n[Note: Using a full LLM would provide more sophisticated reasoning]")
        
        return "\n".join(answer_parts)

