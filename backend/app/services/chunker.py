"""Chunking + BGE-Large-EN-v1.5 embeddings."""

from typing import List
from sentence_transformers import SentenceTransformer

from app.models import Chunk, TranscriptSegment, VideoMetadata
from app.config import settings

_EMBED_MODEL = SentenceTransformer("BAAI/bge-large-en-v1.5")


def _token_count(text: str) -> int:
    return len(text.split())


def chunk_transcript(
    transcript: List[TranscriptSegment],
    video_id: str,
    chunk_size: int = None,
    overlap: int = None,
) -> List[Chunk]:
    chunk_size = chunk_size or settings.chunk_size
    overlap = overlap or settings.chunk_overlap

    chunks: List[Chunk] = []
    current_texts: List[str] = []
    current_start: float = 0.0
    token_count: int = 0

    for seg in transcript:
        seg_tokens = _token_count(seg.text)
        if token_count + seg_tokens > chunk_size and current_texts:
            full_text = " ".join(current_texts)
            chunks.append(
                Chunk(
                    id=f"{video_id}_{len(chunks)}",
                    video_id=video_id,
                    chunk_index=len(chunks),
                    text=full_text,
                    start_time=current_start,
                    end_time=seg.start,
                    is_hook=current_start < 5.0,
                )
            )
            overlap_text = full_text.split()
            current_texts = [" ".join(overlap_text[-overlap:])] if len(overlap_text) > overlap else overlap_text
            token_count = _token_count(current_texts[0]) if current_texts else 0
            current_start = seg.start

        current_texts.append(seg.text)
        token_count += seg_tokens

    if current_texts:
        full_text = " ".join(current_texts)
        last_end = transcript[-1].end if transcript else 0.0
        chunks.append(
            Chunk(
                id=f"{video_id}_{len(chunks)}",
                video_id=video_id,
                chunk_index=len(chunks),
                text=full_text,
                start_time=current_start,
                end_time=last_end,
                is_hook=current_start < 5.0,
            )
        )

    return chunks


def create_knowledge_chunks(
    video: VideoMetadata,
    channel_description: str,
    video_description: str,
) -> List[Chunk]:
    """Create chunks for creator info, description, and metadata. NO comment text chunks."""
    chunks: List[Chunk] = []

    # Creator profile chunk (for "who is X" questions)
    if channel_description or video.creator:
        bio_text = f"Creator Name: {video.creator}. "
        if video.follower_count:
            bio_text += f"Follower/Subscriber Count: {video.follower_count:,}. "
        if channel_description:
            bio_text += f"Channel Bio: {channel_description[:1000]}"
        
        chunks.append(
            Chunk(
                id=f"{video.video_id}_creator_profile",
                video_id=video.video_id,
                chunk_index=-1,
                text=bio_text[:2000],
                start_time=0,
                end_time=0,
                is_hook=False,
            )
        )

    # Video description chunks
    if video_description:
        desc_words = video_description.split()
        chunk_size = 300
        for i in range(0, len(desc_words), chunk_size):
            part = " ".join(desc_words[i:i + chunk_size])
            chunks.append(
                Chunk(
                    id=f"{video.video_id}_desc_{i}",
                    video_id=video.video_id,
                    chunk_index=-2,
                    text=f"Video Description: {part}",
                    start_time=0,
                    end_time=0,
                    is_hook=False,
                )
            )

    # METADATA chunk (for factual questions — contains all numbers)
    metadata_text = (
        f"Video {video.video_id} Metadata: "
        f"Title: {video.title}. "
        f"Creator: {video.creator}. "
        f"Views: {video.views:,}. "
        f"Likes: {video.likes:,}. "
        f"Comments: {video.comments:,}. "
        f"Engagement Rate: {video.engagement_rate:.2f}%. "
        f"Duration: {video.duration}s. "
        f"Upload Date: {video.upload_date or 'Unknown'}. "
        f"Followers: {video.follower_count or 'Unknown'}."
    )
    chunks.append(
        Chunk(
            id=f"{video.video_id}_metadata",
            video_id=video.video_id,
            chunk_index=-3,
            text=metadata_text,
            start_time=0,
            end_time=0,
            is_hook=False,
        )
    )

    return chunks


def embed_chunks(chunks: List[Chunk]) -> List[Chunk]:
    if not chunks:
        return chunks

    texts = [c.text for c in chunks]
    embeddings = _EMBED_MODEL.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
        batch_size=32,
        show_progress_bar=False,
    )

    for chunk, emb in zip(chunks, embeddings):
        chunk.embedding = emb.tolist()

    return chunks