"""Video ingestion router with parallel processing."""

import uuid
import asyncio
from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import JSONResponse

from app.models import IngestRequest, IngestResponse
from app.services.youtube import extract_youtube
from app.services.chunker import chunk_transcript, embed_chunks, create_knowledge_chunks
from app.services.vector_store import create_collection, add_chunks

router = APIRouter(prefix="/api/ingest", tags=["ingest"])

_sessions: dict = {}


def get_session(session_id: str):
    return _sessions.get(session_id)


def set_session(session_id: str, data: dict):
    _sessions[session_id] = data


def _update_progress(session_id: str, progress: int, step: str):
    session = get_session(session_id)
    if session:
        session["progress"] = progress
        session["step"] = step
        set_session(session_id, session)
        print(f"[PROGRESS] {session_id}: {progress}% - {step}")


async def _process_video_async(url: str, label: str):
    """Async wrapper for video extraction."""
    if "youtube.com" in url or "youtu.be" in url:
        # Run CPU-bound extraction in thread pool
        loop = asyncio.get_event_loop()
        video, video_desc, channel_info, comment_texts = await loop.run_in_executor(
            None, extract_youtube, url, label
        )
        return video, video_desc, channel_info, comment_texts
    else:
        raise ValueError(f"Unsupported URL: {url}")


async def _process_ingest(session_id: str, video_a_url: str, video_b_url: str):
    """Background task with parallel processing."""
    try:
        set_session(session_id, {
            "status": "processing",
            "progress": 5,
            "step": "Initializing...",
            "video_a": None,
            "video_b": None,
            "messages": [],
        })

        # STEP 1: Fetch BOTH videos in parallel (2x speed)
        _update_progress(session_id, 10, "Fetching metadata for both videos...")
        
        video_a_task = _process_video_async(video_a_url, "A")
        video_b_task = _process_video_async(video_b_url, "B")
        
        (video_a, vid_a_desc, ch_a_info, comments_a), \
        (video_b, vid_b_desc, ch_b_info, comments_b) = await asyncio.gather(video_a_task, video_b_task)
        
        set_session(session_id, {**get_session(session_id), "video_a": video_a, "video_b": video_b})
        _update_progress(session_id, 40, f"Metadata ready | A: {video_a.comments} comments | B: {video_b.comments} comments")

        # STEP 2: Create vector collection
        _update_progress(session_id, 45, "Creating vector database...")
        create_collection(session_id)

        # STEP 3: Chunk + embed BOTH in parallel
        _update_progress(session_id, 50, "Chunking & embedding both videos...")
        
        def build_chunks(video, ch_info, vid_desc):
            chunks = []
            chunks.extend(chunk_transcript(video.transcript, video.video_id))
            chunks.extend(create_knowledge_chunks(video, ch_info, vid_desc))
            return chunks
        
        # Build chunks for both in parallel
        loop = asyncio.get_event_loop()
        chunks_a_future = loop.run_in_executor(None, build_chunks, video_a, ch_a_info, vid_a_desc)
        chunks_b_future = loop.run_in_executor(None, build_chunks, video_b, ch_b_info, vid_b_desc)
        
        all_chunks_a, all_chunks_b = await asyncio.gather(chunks_a_future, chunks_b_future)
        
        _update_progress(session_id, 70, f"Embedding {len(all_chunks_a) + len(all_chunks_b)} chunks...")

        # Embed both in parallel
        embed_a_future = loop.run_in_executor(None, embed_chunks, all_chunks_a)
        embed_b_future = loop.run_in_executor(None, embed_chunks, all_chunks_b)
        
        all_chunks_a, all_chunks_b = await asyncio.gather(embed_a_future, embed_b_future)
        
        _update_progress(session_id, 85, "Indexing in vector database...")

        # Store both
        add_chunks(session_id, all_chunks_a)
        add_chunks(session_id, all_chunks_b)
        
        _update_progress(session_id, 95, "Analysis ready!")

        # Complete
        set_session(session_id, {
            **get_session(session_id),
            "status": "complete",
            "progress": 100,
            "step": "Analysis ready!",
            "video_a": video_a,
            "video_b": video_b,
            "messages": [],
        })
        print(f"[PROGRESS] {session_id}: 100% - Complete")

    except Exception as e:
        print(f"[DEBUG] Ingest failed: {e}")
        import traceback
        traceback.print_exc()
        set_session(session_id, {
            **get_session(session_id),
            "status": "error",
            "error": str(e),
        })


@router.post("", response_model=IngestResponse)
async def ingest_videos(request: IngestRequest, background_tasks: BackgroundTasks):
    """Start async ingestion of two videos."""
    session_id = str(uuid.uuid4())

    if not request.video_a_url or not request.video_b_url:
        raise HTTPException(400, "Both URLs required")

    # Validate YouTube URLs
    for url in [request.video_a_url, request.video_b_url]:
        if "youtube.com" not in url and "youtu.be" not in url:
            raise HTTPException(400, f"Invalid YouTube URL: {url}")

    background_tasks.add_task(
        _process_ingest,
        session_id,
        request.video_a_url,
        request.video_b_url,
    )

    return IngestResponse(
        session_id=session_id,
        status="processing",
    )


@router.get("/{session_id}/status")
async def get_status(session_id: str):
    """Poll ingestion status with step details."""
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    return {
        "session_id": session_id,
        "status": session.get("status"),
        "progress": session.get("progress", 0),
        "step": session.get("step", "Processing..."),
        "video_a": session.get("video_a"),
        "video_b": session.get("video_b"),
        "error": session.get("error"),
    }