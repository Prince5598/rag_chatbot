"""Compile the LangGraph RAG pipeline."""

from langgraph.graph import StateGraph, END

from app.graph.nodes import retrieve_node, rerank_node, reason_node


def build_rag_graph():
    """Build RAG graph WITHOUT checkpointer — state passed fresh each time."""
    workflow = StateGraph(dict)

    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("rerank", rerank_node)
    workflow.add_node("reason", reason_node)

    workflow.set_entry_point("retrieve")
    workflow.add_edge("retrieve", "rerank")
    workflow.add_edge("rerank", "reason")
    workflow.add_edge("reason", END)

    # NO checkpointer — we manage session state in FastAPI
    return workflow.compile()


# Global singleton
rag_graph = build_rag_graph()