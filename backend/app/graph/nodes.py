"""LangGraph nodes: Retrieve, Rerank, Reason."""

from typing import List, Dict, Any
from sentence_transformers import CrossEncoder

from app.config import settings
from app.services.vector_store import search_chunks
from app.services.chunker import _EMBED_MODEL
from app.services.groq_client import chat_complete
from app.graph.prompts import build_system_prompt, build_reasoning_prompt

# Load BGE-Reranker once
_RERANKER = CrossEncoder("BAAI/bge-reranker-base")


def _get_last_question(state: dict) -> str:
    """Safely extract the last user question from state."""
    messages = state.get("messages", [])
    if not messages:
        print(f"[DEBUG] _get_last_question: messages empty")
        return ""
    last = messages[-1]
    result = ""
    if isinstance(last, dict):
        result = last.get("content", "") or last.get("text", "")
    elif hasattr(last, "content"):
        result = str(last.content)
    else:
        result = str(last)
    print(f"[DEBUG] _get_last_question: '{result[:60]}...' (type: {type(last).__name__})")
    return result


def retrieve_node(state: dict) -> dict:
    """Retrieve top-K chunks from ChromaDB using BGE embeddings."""
    session_id = state.get("session_id", "")
    question = _get_last_question(state)

    if not question:
        print(f"[DEBUG] retrieve_node: empty question")
        return {"retrieved_chunks": [], "intent": "general"}

    # Intent detection for hook queries
    intent = "general"
    q_lower = question.lower()
    if any(w in q_lower for w in ["hook", "first 5", "opening", "start", "beginning"]):
        intent = "hook"
        where_filter = {"is_hook": True}
    else:
        where_filter = None

    # Embed query with BGE
    try:
        query_embed = _EMBED_MODEL.encode(
            [question],
            normalize_embeddings=True,
            convert_to_numpy=True,
        ).tolist()[0]
    except Exception as e:
        print(f"[DEBUG] Embedding failed: {e}")
        return {"retrieved_chunks": [], "intent": intent}

    # Retrieve from ChromaDB
    try:
        chunks = search_chunks(
            session_id=session_id,
            query_embedding=query_embed,
            top_k=settings.top_k_retrieve,
            filter_dict=where_filter,
        )
        print(f"[DEBUG] retrieve_node: found {len(chunks)} chunks")
    except Exception as e:
        print(f"[DEBUG] ChromaDB search failed: {e}")
        chunks = []

    return {"retrieved_chunks": chunks, "intent": intent}


def rerank_node(state: dict) -> dict:
    """Rerank retrieved chunks with BGE cross-encoder. Return top 5."""
    question = _get_last_question(state)
    chunks = state.get("retrieved_chunks", [])
    
    print(f"[DEBUG] rerank_node: question='{question[:50]}...', chunks={len(chunks)}")

    if not chunks:
        print(f"[DEBUG] rerank_node: no chunks to rerank")
        return {"ranked_chunks": []}
    
    if not question:
        print(f"[DEBUG] rerank_node: empty question, returning chunks as-is")
        # Return chunks without reranking if question is somehow missing
        for c in chunks:
            c["rerank_score"] = 1.0
        return {"ranked_chunks": chunks[:settings.top_k_rerank]}

    # Prepare pairs for cross-encoder
    try:
        pairs = [[question, c.get("text", "")] for c in chunks]
        scores = _RERANKER.predict(pairs)
    except Exception as e:
        print(f"[DEBUG] Reranker failed: {e}, returning chunks as-is")
        for c in chunks:
            c["rerank_score"] = 1.0
        return {"ranked_chunks": chunks[:settings.top_k_rerank]}

    # Sort by score descending
    scored = [(float(score), chunk) for score, chunk in zip(scores, chunks)]
    scored.sort(reverse=True, key=lambda x: x[0])

    # Take top K
    top_chunks = []
    for score, chunk in scored[:settings.top_k_rerank]:
        chunk["rerank_score"] = score
        top_chunks.append(chunk)

    print(f"[DEBUG] rerank_node: returned {len(top_chunks)} ranked chunks")
    return {"ranked_chunks": top_chunks}


async def reason_node(state: dict) -> dict:
    """Generate reasoning with Groq Llama using ranked chunks."""
    question = _get_last_question(state)
    ranked_chunks = state.get("ranked_chunks", [])
    
    video_a = state.get("video_a")
    video_b = state.get("video_b")
    
    if not video_a or not video_b:
        return {"reasoning_output": "Video data not available."}

    # Build history string
    messages = state.get("messages", [])
    history_str = ""
    for msg in messages[:-1][-6:]:
        if isinstance(msg, dict):
            role = "User" if msg.get("role") == "user" else "Assistant"
            content = msg.get("content", "")
        else:
            role = "User" if getattr(msg, "type", "") == "human" else "Assistant"
            content = getattr(msg, "content", "")
        history_str += f"{role}: {content}\n"

    system = build_system_prompt(video_a, video_b)
    user_prompt = build_reasoning_prompt(question, ranked_chunks, history_str)

    print(f"[DEBUG] reason_node: {len(ranked_chunks)} chunks, prompt length: {len(user_prompt)}")

    try:
        response = await chat_complete(
            system_prompt=system,
            user_message=user_prompt,
        )
    except Exception as e:
        print(f"[DEBUG] LLM failed: {e}")
        response = f"Error generating response: {str(e)}"

    return {"reasoning_output": response}