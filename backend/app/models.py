"""Pydantic models for the entire application."""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class TranscriptSegment(BaseModel):
    text: str
    start: float
    end: float


class VideoMetadata(BaseModel):
    video_id: str = Field(..., pattern="^[AB]$")
    platform: str = Field(..., pattern="^(youtube|instagram)$")
    url: str
    title: str = "Unknown"
    creator: str = "Unknown"
    follower_count: Optional[int] = None
    views: int = 0
    likes: int = 0
    comments: int = 0
    engagement_rate: float = 0.0
    duration: float = 0.0
    upload_date: Optional[str] = None
    hashtags: List[str] = Field(default_factory=list)
    thumbnail_url: Optional[str] = None
    transcript: List[TranscriptSegment] = Field(default_factory=list)


class Chunk(BaseModel):
    id: str
    video_id: str
    chunk_index: int
    text: str
    start_time: float
    end_time: float
    is_hook: bool = False
    embedding: Optional[List[float]] = None


class Citation(BaseModel):
    video_id: str
    chunk_index: int
    start_time: float
    end_time: float
    text: str
    rerank_score: Optional[float] = None


class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str
    citations: List[Citation] = Field(default_factory=list)


class IngestRequest(BaseModel):
    video_a_url: str
    video_b_url: str


class IngestResponse(BaseModel):
    session_id: str
    status: str
    video_a: Optional[VideoMetadata] = None
    video_b: Optional[VideoMetadata] = None


class ChatRequest(BaseModel):
    message: str


class HealthResponse(BaseModel):
    status: str
    groq: bool
    model: str
    timestamp: str