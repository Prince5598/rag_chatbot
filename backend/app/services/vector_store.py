"""ChromaDB vector store wrapper with session-based collections."""

import os
from typing import List, Optional, Dict, Any

# CRITICAL: Disable telemetry BEFORE importing chromadb
os.environ["ANONYMIZED_TELEMETRY"] = "False"

import chromadb
from chromadb.config import Settings

from app.models import Chunk
from app.config import settings

# Persistent ChromaDB client
_chroma_client = chromadb.PersistentClient(
    path=settings.chroma_persist_dir,
    settings=Settings(anonymized_telemetry=False),
)


def _get_collection_name(session_id: str) -> str:
    return f"video_chunks_{session_id}"


def create_collection(session_id: str) -> None:
    """Create a new collection for a session."""
    name = _get_collection_name(session_id)
    _chroma_client.get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine"},
    )


def add_chunks(session_id: str, chunks: List[Chunk]) -> None:
    """Add chunks with embeddings to the vector store."""
    if not chunks:
        return

    collection = _chroma_client.get_collection(_get_collection_name(session_id))

    collection.add(
        ids=[c.id for c in chunks],
        embeddings=[c.embedding for c in chunks if c.embedding],
        documents=[c.text for c in chunks],
        metadatas=[
            {
                "video_id": c.video_id,
                "chunk_index": c.chunk_index,
                "start_time": c.start_time,
                "end_time": c.end_time,
                "is_hook": c.is_hook,
            }
            for c in chunks
        ],
    )


def search_chunks(
    session_id: str,
    query_embedding: List[float],
    top_k: int = 10,
    filter_dict: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Search chunks by embedding. Returns list of chunk dicts with metadata."""
    collection = _chroma_client.get_collection(_get_collection_name(session_id))

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=filter_dict,
        include=["documents", "metadatas", "distances"],
    )

    chunks = []
    for i in range(len(results["ids"][0])):
        chunks.append({
            "id": results["ids"][0][i],
            "text": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i],
        })

    return chunks


def delete_session(session_id: str) -> None:
    """Delete a session's collection."""
    try:
        _chroma_client.delete_collection(_get_collection_name(session_id))
    except Exception:
        pass