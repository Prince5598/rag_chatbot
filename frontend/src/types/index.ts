export interface TranscriptSegment {
  text: string;
  start: number;
  end: number;
}

export interface VideoMetadata {
  video_id: "A" | "B";
  platform: "youtube" | "instagram";
  url: string;
  title: string;
  creator: string;
  follower_count: number | null;
  views: number;
  likes: number;
  comments: number;
  engagement_rate: number;
  duration: number;
  upload_date: string | null;
  hashtags: string[];
  thumbnail_url: string | null;
  transcript: TranscriptSegment[];
}

export interface Citation {
  video_id: "A" | "B";
  chunk_index: number;
  start_time: number;
  end_time: number;
  text: string;
  rerank_score?: number;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  citations: Citation[];
  isStreaming?: boolean;
}

export interface IngestResponse {
  session_id: string;
  status: string;
  video_a?: VideoMetadata;
  video_b?: VideoMetadata;
}

export interface IngestStatus {
  session_id: string;
  status: "processing" | "complete" | "error";
  progress: number;
  step?: string;  // <-- ADD THIS
  video_a?: VideoMetadata;
  video_b?: VideoMetadata;
  error?: string;
}