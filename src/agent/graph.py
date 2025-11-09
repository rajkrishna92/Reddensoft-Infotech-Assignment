"""
LangGraph State Machine
Orchestrates the multi-step workflow with conditional routing
"""
from typing import Literal
from langgraph.graph import StateGraph, END

from .state import AgentState
from .nodes import RouterNode, RAGRetrievalNode, CalculationAgentNode
from ..rag.indexing import RAGRetriever


class FinancialDocumentAgent:
    """
    Financial Document Q&A Agent using LangGraph.
    
    Implements a state machine with:
    - 3 Nodes: Router, RAG Retrieval, Calculation Agent
    - 2 Conditional Edges: Routing based on query type
    
    Workflow:
    1. Router Node classifies the question
    2. Conditional edge routes to either:
       a. RAG Retrieval Node (for direct Q&A)
       b. Calculation Agent Node (for multi-step calculations)
    3. Both processing nodes lead to END
    """
    
    def __init__(self, retriever: RAGRetriever, llm=None):
        """
        Initialize the agent.
        
        Args:
            retriever: RAG retriever for document lookup
            llm: Language model for answer generation (optional)
        """
        self.retriever = retriever
        self.llm = llm
        
        # Initialize nodes
        self.router = RouterNode(llm=llm)
        self.rag_retrieval = RAGRetrievalNode(retriever=retriever, llm=llm)
        self.calculation_agent = CalculationAgentNode(retriever=retriever, llm=llm)
        
        # Build the graph
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """
        Build the LangGraph state machine.
        
        Graph Structure:
        
                    [START]
                       |
                       v
                  [Router Node]
                       |
                       |---(conditional edge)---
                       |                         |
                 query_type?              query_type?
                       |                         |
            direct_qa  |                         |  multi_step_calculation
                       v                         v
              [RAG Retrieval Node]    [Calculation Agent Node]
                       |                         |
                       v                         v
                     [END]                     [END]
        
        Returns:
            Compiled StateGraph
        """
        # Create state graph
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("router", self.router)
        workflow.add_node("rag_retrieval", self.rag_retrieval)
        workflow.add_node("calculation_agent", self.calculation_agent)
        
        # Set entry point
        workflow.set_entry_point("router")
        
        # Add conditional edges from router
        workflow.add_conditional_edges(
            "router",
            self._route_query,
            {
                "direct_qa": "rag_retrieval",
                "multi_step_calculation": "calculation_agent"
            }
        )
        
        # Add edges to END
        workflow.add_edge("rag_retrieval", END)
        workflow.add_edge("calculation_agent", END)
        
        # Compile graph
        return workflow.compile()
    
    def _route_query(self, state: AgentState) -> Literal["direct_qa", "multi_step_calculation"]:
        """
        Conditional routing function.
        
        Determines which processing node to route to based on the
        query_type set by the Router Node.
        
        Args:
            state: Current agent state
            
        Returns:
            Next node identifier
        """
        query_type = state.get('query_type', 'direct_qa')
        return query_type
    
    def invoke(self, question: str) -> dict:
        """
        Process a question through the agent workflow.
        
        Args:
            question: User's question
            
        Returns:
            Final state dictionary with answer and metadata
        """
        print("\n" + "=" * 80)
        print("Financial Document Agent - Processing Query")
        print("=" * 80)
        print(f"\n❓ Question: {question}\n")
        
        # Create initial state
        initial_state = AgentState(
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
        
        # Execute graph
        final_state = self.graph.invoke(initial_state)
        
        print("\n" + "=" * 80)
        print("Processing Complete")
        print("=" * 80 + "\n")
        
        return final_state
    
    def stream(self, question: str):
        """
        Stream the agent's processing steps.
        
        Args:
            question: User's question
            
        Yields:
            State updates at each step
        """
        initial_state = AgentState(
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
        
        for state in self.graph.stream(initial_state):
            yield state
    
    def visualize(self, output_path: str = "agent_graph.png"):
        """
        Visualize the graph structure (requires pygraphviz).
        
        Args:
            output_path: Path to save the visualization
        """
        try:
            from langgraph.graph import draw_mermaid
            mermaid_code = draw_mermaid(self.graph)
            print(f"\nGraph Mermaid Diagram:\n{mermaid_code}")
        except ImportError:
            print("Visualization requires pygraphviz. Install with: pip install pygraphviz")
    
    def get_graph_info(self) -> dict:
        """
        Get information about the graph structure.
        
        Returns:
            Dictionary with graph metadata
        """
        return {
            "nodes": ["router", "rag_retrieval", "calculation_agent"],
            "edges": {
                "router": ["rag_retrieval", "calculation_agent"],
                "rag_retrieval": ["END"],
                "calculation_agent": ["END"]
            },
            "conditional_edges": {
                "router": {
                    "condition": "query_type",
                    "routes": {
                        "direct_qa": "rag_retrieval",
                        "multi_step_calculation": "calculation_agent"
                    }
                }
            },
            "entry_point": "router"
        }

