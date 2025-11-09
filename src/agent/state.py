"""
Agent State Definition
"""
from typing import TypedDict, List, Optional, Literal
from langchain.docstore.document import Document


class AgentState(TypedDict):
    """
    State object passed between nodes in the LangGraph workflow.
    
    This state maintains all information needed throughout the
    multi-step reasoning process.
    """
    # Input
    question: str
    
    # Router decision
    query_type: Optional[Literal["direct_qa", "multi_step_calculation"]]
    
    # Retrieved context
    retrieved_documents: Optional[List[Document]]
    context: Optional[str]
    
    # For multi-step calculations
    intermediate_queries: Optional[List[str]]
    intermediate_results: Optional[List[dict]]
    
    # Final output
    answer: Optional[str]
    
    # Metadata
    confidence: Optional[float]
    sources: Optional[List[str]]

