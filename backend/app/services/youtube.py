"""YouTube video extraction: metadata + transcript + comments. 100% free."""

import json
import os
import tempfile
import subprocess
import re
import requests
import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound
from faster_whisper import WhisperModel

from app.models import VideoMetadata, TranscriptSegment

_WHISPER = WhisperModel("base", device="cpu", compute_type="int8")
_MAX_WHISPER_DURATION = 300  # Skip whisper for videos > 5 minutes (too slow on CPU)


def _extract_video_id(url: str) -> str:
    if "v=" in url:
        return url.split("v=")[1].split("&")[0]
    if "youtu.be/" in url:
        return url.split("youtu.be/")[1].split("?")[0]
    return url.split("/")[-1].split("?")[0]


def compute_engagement(likes: int, comments: int, views: int) -> float:
    if views == 0:
        return 0.0
    return round(((likes + comments) / views) * 100, 2)


def _scrape_comment_count(video_id: str) -> int:
    """Fast HTML scrape for comment count. 3-second fallback."""
    try:
        url = f"https://www.youtube.com/watch?v={video_id}"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        resp = requests.get(url, headers=headers, timeout=3)
        
        match = re.search(r'"commentCount":\s*{\s*"simpleText":\s*"([\d,]+)"', resp.text)
        if match:
            return int(match.group(1).replace(",", ""))
        
        match = re.search(r'"commentCount":\s*(\d+)', resp.text)
        if match:
            return int(match.group(1))
    except Exception:
        pass
    return 0


def _extract_comments_fast(video_id_raw: str) -> tuple[int, list[str]]:
    """Extract top 20 comments with 15s timeout."""
    comment_texts = []
    comment_count = 0
    
    # Get comment count quickly
    try:
        cmd = [
            "yt-dlp", "--print", "%(comment_count)s",
            "--no-download", "--quiet", "--no-warnings",
            f"https://youtube.com/watch?v={video_id_raw}",
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            count_str = result.stdout.strip().split("\n")[0]
            if count_str.isdigit():
                comment_count = int(count_str)
                print(f"[YouTube] Comment count: {comment_count}")
    except Exception as e:
        print(f"[YouTube] Comment count fetch failed: {e}")
    
    if comment_count == 0:
        comment_count = _scrape_comment_count(video_id_raw)
    
    # Get comment texts (limited, fast)
    if comment_count > 0:
        try:
            cmd = [
                "yt-dlp", "--dump-json", "--no-download",
                "--quiet", "--no-warnings",
                "--extractor-args", "youtube:max_comments=20",
                f"https://youtube.com/watch?v={video_id_raw}",
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            
            if result.returncode == 0 and result.stdout:
                lines = result.stdout.strip().split("\n")
                for line in lines:
                    if not line.strip():
                        continue
                    try:
                        data = json.loads(line)
                        comments = data.get("comments", [])
                        for c in comments[:20]:
                            text = c.get("text", "") if isinstance(c, dict) else str(c)
                            if text and len(text) > 3:
                                comment_texts.append(text[:500])
                        
                        if comment_texts:
                            print(f"[YouTube] Fetched {len(comment_texts)} comment texts")
                            return comment_count, comment_texts
                        break
                    except json.JSONDecodeError:
                        continue
        except subprocess.TimeoutExpired:
            print("[YouTube] Comment text timed out, using count only")
        except Exception as e:
            print(f"[YouTube] Comment text failed: {e}")
    
    if comment_count > 0:
        return comment_count, [f"[{comment_count} comments on this video]"]
    
    return 0, []


def _extract_transcript_via_whisper(video_id_raw: str, duration: int) -> list[TranscriptSegment]:
    """Audio+whisper fallback. SKIPPED if video > 5 minutes (too slow on CPU)."""
    
    if duration > _MAX_WHISPER_DURATION:
        print(f"[YouTube] Video is {duration}s, skipping whisper (max {_MAX_WHISPER_DURATION}s)")
        return []
    
    print(f"[YouTube] audio+whisper fallback for {video_id_raw} (duration: {duration}s)...")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Download audio with strict 60s timeout
        cmd = [
            "yt-dlp",
            "-f", "worstaudio",  # Smallest audio file = fastest download
            "--extract-audio",
            "--audio-format", "wav",
            "-o", os.path.join(tmpdir, "audio.%(ext)s"),
            "--no-warnings", "--quiet",
            f"https://youtube.com/watch?v={video_id_raw}",
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if result.returncode != 0:
                print(f"[YouTube] Audio download failed: {result.stderr[:100]}")
                return []
            
            # Find audio file
            wav_path = None
            for f in os.listdir(tmpdir):
                if f.startswith("audio."):
                    wav_path = os.path.join(tmpdir, f)
                    break
            
            if not wav_path or not os.path.exists(wav_path):
                print("[YouTube] No audio file found")
                return []
            
            # Transcribe (30s timeout for short videos)
            segments, _ = _WHISPER.transcribe(wav_path, beam_size=1, word_timestamps=True)
            transcript = [TranscriptSegment(text=s.text.strip(), start=s.start, end=s.end) for s in segments]
            print(f"[YouTube] Whisper: {len(transcript)} segments")
            return transcript
            
        except subprocess.TimeoutExpired:
            print("[YouTube] Audio download timed out (60s)")
            return []
        except Exception as e:
            print(f"[YouTube] Whisper failed: {e}")
            return []


def _extract_transcript(video_id_raw: str, duration: int) -> list[TranscriptSegment]:
    """Try API first, then whisper (only for short videos)."""
    try:
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id_raw)
        if transcript_list and len(transcript_list) > 0:
            print(f"[YouTube] transcript-api: {len(transcript_list)} segments")
            return [TranscriptSegment(**t) for t in transcript_list]
    except (TranscriptsDisabled, NoTranscriptFound):
        print("[YouTube] transcript-api: no captions")
    except Exception as e:
        print(f"[YouTube] transcript-api error: {e}")
    
    return _extract_transcript_via_whisper(video_id_raw, duration)


def extract_youtube(url: str, video_label: str):
    """Extract metadata, transcript, comments, channel info."""
    video_id_raw = _extract_video_id(url)
    
    # Step 1: Metadata (always fast)
    ydl_opts = {
        "quiet": True,
        "skip_download": True,
        "no_warnings": True,
    }
    
    info = {}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False) or {}
    except Exception as e:
        print(f"[YouTube] Metadata warning: {e}")
    
    duration = info.get("duration", 0) or 0
    
    # Step 2: Comments (fast, 15s max)
    comment_count, comment_texts = _extract_comments_fast(video_id_raw)
    
    # Fallback to metadata comment count
    meta_comment_count = info.get("comment_count", 0) or 0
    if comment_count == 0 and meta_comment_count > 0:
        comment_count = meta_comment_count
        comment_texts = [f"[{comment_count} comments]"]
    
    # Step 3: Transcript (API first, whisper only for short videos)
    transcript = _extract_transcript(video_id_raw, duration)
    
    # Engagement
    likes = info.get("like_count") or 0
    views = info.get("view_count") or 1
    
    # Channel info
    creator = info.get("uploader") or info.get("channel") or "Unknown"
    follower_count = info.get("channel_follower_count")
    
    channel_info = f"Creator: {creator}. "
    if follower_count:
        channel_info += f"Subscribers: {follower_count:,}. "
    
    channel_desc = info.get("channel_description") or info.get("uploader_description") or ""
    video_desc = info.get("description") or ""
    
    video = VideoMetadata(
        video_id=video_label,
        platform="youtube",
        url=url,
        title=info.get("title", "Unknown"),
        creator=creator,
        follower_count=follower_count,
        views=views,
        likes=likes,
        comments=comment_count,
        engagement_rate=compute_engagement(likes, comment_count, views),
        duration=duration,
        upload_date=info.get("upload_date"),
        hashtags=info.get("tags", []),
        thumbnail_url=info.get("thumbnail"),
        transcript=transcript,
    )
    
    return video, video_desc, channel_info, comment_texts