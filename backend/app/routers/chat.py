"""Chat router with SSE streaming."""

import re
import json
import asyncio
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.models import ChatRequest, Citation
from app.routers.ingest import get_session
from app.graph.graph import rag_graph
from app.services.groq_client import stream_chat
from app.graph.prompts import build_system_prompt, build_reasoning_prompt

router = APIRouter(prefix="/api/chat", tags=["chat"])

CITATION_RE = re.compile(r"\[Video\s+([AB])\s*-\s*Chunk\s+(\d+)\]")


def _find_chunk(session_id: str, video_id: str, chunk_idx: int):
    """Find chunk metadata from session store."""
    session = get_session(session_id)
    if not session:
        return None
    
    # Try to find in video transcript by approximating chunk boundaries
    video = session.get(f"video_{video_id.lower()}")
    if not video or not hasattr(video, "transcript"):
        return None

    transcript = video.transcript
    if not transcript or chunk_idx < 0:
        return None

    # Approximate: each chunk is ~500 tokens / ~30-40 seconds
    # Return segment around the chunk index
    seg_index = min(chunk_idx * 2, len(transcript) - 1)
    if seg_index < len(transcript):
        seg = transcript[seg_index]
        return {
            "video_id": video_id,
            "chunk_index": chunk_idx,
            "start_time": getattr(seg, "start", 0),
            "end_time": getattr(seg, "end", 5),
            "text": getattr(seg, "text", "")[:200],
        }
    return None


@router.post("/{session_id}")
async def chat_stream(session_id: str, request: ChatRequest):
    """Stream chat response with citations via SSE."""
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    if session.get("status") != "complete":
        raise HTTPException(400, "Ingestion not complete")

    # Ensure messages list exists
    if "messages" not in session:
        session["messages"] = []
    
    # Append user message to history
    messages = session["messages"]
    messages.append({"role": "user", "content": request.message})
    session["messages"] = messages

    # Prepare state for LangGraph
    state = {
        "session_id": session_id,
        "messages": messages,  # MUST be here
        "video_a": session.get("video_a"),
        "video_b": session.get("video_b"),
    }
    print(f"[DEBUG] chat state: {len(messages)} messages")

    # Run graph
    try:
        result = await rag_graph.ainvoke(state)  # No config needed without checkpointer
    except Exception as e:
        print(f"[DEBUG] Graph error: {e}")
        async def error_stream():
            yield f"data: {json.dumps({'type': 'token', 'content': f'Analysis error: {str(e)}'})}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(error_stream(), media_type="text/event-stream")

    ranked_chunks = result.get("ranked_chunks", [])
    reasoning = result.get("reasoning_output", "")

    # If reasoning is empty but we have chunks, build a simple response
    if not reasoning and ranked_chunks:
        reasoning = "I found some relevant segments but couldn't generate a full analysis."

    # Build prompts for streaming (re-stream the reasoning with citations)
    system = build_system_prompt(session["video_a"], session["video_b"])
    history_str = ""
    for msg in messages[:-1][-6:]:
        role = "User" if msg.get("role") == "user" else "Assistant"
        history_str += f"{role}: {msg.get('content', '')}\n"

    user_prompt = build_reasoning_prompt(request.message, ranked_chunks, history_str)

    async def event_generator():
        full_response = ""
        buffer = ""
        citations = []

        try:
            async for token in stream_chat(system, user_prompt):
                full_response += token
                buffer += token

                # Check for citation patterns in buffer
                while True:
                    match = CITATION_RE.search(buffer)
                    if not match:
                        break

                    video_id, chunk_idx = match.group(1), int(match.group(2))
                    chunk_meta = _find_chunk(session_id, video_id, chunk_idx)

                    if chunk_meta:
                        citation = Citation(
                            video_id=video_id,
                            chunk_index=chunk_idx,
                            start_time=chunk_meta.get("start_time", 0),
                            end_time=chunk_meta.get("end_time", 0),
                            text=chunk_meta.get("text", ""),
                        )
                        citations.append(citation)

                        # Emit citation event
                        yield f"data: {json.dumps({'type': 'citation', 'citation': citation.model_dump()})}\n\n"

                    # Remove citation from buffer, keep text before it
                    buffer = buffer[:match.start()] + buffer[match.end():]

                # Emit token if buffer has content
                if buffer:
                    yield f"data: {json.dumps({'type': 'token', 'content': buffer})}\n\n"
                    buffer = ""

        except Exception as e:
            # If streaming fails, emit what we have + error
            if buffer:
                yield f"data: {json.dumps({'type': 'token', 'content': buffer})}\n\n"
            yield f"data: {json.dumps({'type': 'token', 'content': f' [Error: {str(e)}]'})}\n\n"

        # Append assistant message to history
        messages.append({"role": "assistant", "content": full_response or reasoning})
        session["messages"] = messages

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )