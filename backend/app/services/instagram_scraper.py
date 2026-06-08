"""Instagram Reel scraper using direct HTTP + BeautifulSoup. Zero cookies, zero auth."""

import re
import json
import tempfile
import os
import subprocess
import requests
from bs4 import BeautifulSoup

from faster_whisper import WhisperModel
from app.models import VideoMetadata, TranscriptSegment

_WHISPER = WhisperModel("base", device="cpu", compute_type="int8")

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "DNT": "1",
    "Connection": "keep-alive",
}


def _extract_shortcode(url: str) -> str:
    match = re.search(r"instagram\.com/(?:reel|reels|p)/([A-Za-z0-9_-]+)", url)
    if match:
        return match.group(1)
    raise ValueError(f"Invalid Instagram URL: {url}")


def compute_engagement(likes: int, comments: int, views: int) -> float:
    if views == 0:
        return 0.0
    return round(((likes + comments) / views) * 100, 2)


def _scrape_instagram_page(shortcode: str) -> dict:
    """Scrape Instagram public page HTML for metadata and video URL."""
    url = f"https://www.instagram.com/p/{shortcode}/"
    print(f"[Instagram] Scraping {url}")
    
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=15)
        resp.raise_for_status()
    except Exception as e:
        print(f"[Instagram] HTTP request failed: {e}")
        return {}
    
    html = resp.text
    soup = BeautifulSoup(html, "html.parser")
    
    result = {
        "title": "Instagram Reel",
        "creator": "Unknown",
        "description": "",
        "thumbnail_url": None,
        "video_url": None,
        "upload_date": None,
        "likes": 0,
        "comments": 0,
        "views": 0,
        "hashtags": [],
        "duration": 0,
    }
    
    # 1. Parse JSON-LD (structured data)
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string)
            if isinstance(data, list):
                data = data[0] if data else {}
            
            if data.get("@type") in ["VideoObject", "SocialMediaPosting", "VideoGallery"]:
                result["title"] = data.get("name") or data.get("headline") or result["title"]
                result["description"] = data.get("description", "")
                result["thumbnail_url"] = data.get("thumbnailUrl") or data.get("image")
                result["upload_date"] = data.get("uploadDate", "").replace("-", "")
                
                # Author info
                author = data.get("author", {})
                if isinstance(author, dict):
                    result["creator"] = author.get("name") or author.get("alternateName") or "Unknown"
                
                # Interaction statistics
                stats = data.get("interactionStatistic", [])
                if isinstance(stats, dict):
                    stats = [stats]
                for stat in stats:
                    itype = stat.get("interactionType", {}).get("@type", "")
                    count = stat.get("userInteractionCount", 0)
                    if "Like" in itype:
                        result["likes"] = count
                    elif "Comment" in itype:
                        result["comments"] = count
                    elif "Watch" in itype or "View" in itype:
                        result["views"] = count
                
                # Video URL from contentUrl
                result["video_url"] = data.get("contentUrl") or data.get("embedUrl")
                
                # Duration
                if "duration" in data:
                    m = re.search(r'PT(\d+)S', data["duration"])
                    if m:
                        result["duration"] = int(m.group(1))
        except Exception as e:
            continue
    
    # 2. Open Graph meta tags (fallback)
    if result["title"] == "Instagram Reel":
        og_title = soup.find("meta", property="og:title")
        if og_title:
            result["title"] = og_title.get("content", "Instagram Reel")[:100]
    
    og_desc = soup.find("meta", property="og:description")
    if og_desc:
        result["description"] = og_desc.get("content", "")
    
    og_img = soup.find("meta", property="og:image")
    if og_img:
        result["thumbnail_url"] = og_img.get("content")
    
    og_video = soup.find("meta", property="og:video:secure_url") or soup.find("meta", property="og:video")
    if og_video:
        result["video_url"] = og_video.get("content")
    
    # 3. Extract hashtags from description
    if result["description"]:
        result["hashtags"] = re.findall(r"#(\w+)", result["description"])
    
    # 4. Try to find video URL in page scripts (window._sharedData or hydration data)
    if not result["video_url"]:
        for script in soup.find_all("script"):
            if not script.string:
                continue
            text = script.string
            
            # Look for video_url patterns
            if "video_url" in text or "video_versions" in text or "playable_url" in text:
                # Try to extract mp4 URLs
                urls = re.findall(r'https?://[^"\s<>]+?\.mp4[^"\s<>]*', text)
                if urls:
                    result["video_url"] = urls[0]
                    break
                
                # Try to extract from JSON-like structures
                try:
                    # Find the largest JSON blob in the script
                    json_match = re.search(r'\{.*"video_url".*\}', text, re.DOTALL)
                    if json_match:
                        # Try to parse as JSON
                        json_str = json_match.group()
                        # Fix common issues: unescaped quotes
                        json_str = json_str.replace('\\"', '"')
                        data = json.loads(json_str)
                        if isinstance(data, dict):
                            if "video_url" in data:
                                result["video_url"] = data["video_url"]
                                break
                except:
                    pass
    
    # 5. Try to find creator from meta or description
    if result["creator"] == "Unknown" and result["description"]:
        # Instagram descriptions often start with "Username: ..."
        desc_match = re.match(r'^([A-Za-z0-9_.]+)\s*[:\-]\s*', result["description"])
        if desc_match:
            result["creator"] = desc_match.group(1)
    
    # 6. Try to find creator from page title
    if result["creator"] == "Unknown":
        title_tag = soup.find("title")
        if title_tag:
            title_text = title_tag.get_text()
            # Instagram titles: "Username on Instagram: 'Caption...'"
            match = re.match(r'^([A-Za-z0-9_.]+)\s+on\s+Instagram', title_text)
            if match:
                result["creator"] = match.group(1)
    
    print(f"[Instagram] Scraped: title={result['title'][:50]}, creator={result['creator']}, video_url={'YES' if result['video_url'] else 'NO'}, likes={result['likes']}, views={result['views']}")
    return result


def _download_video(video_url: str, out_path: str) -> str:
    """Download video using requests."""
    if not video_url:
        return None
    
    try:
        print(f"[Instagram] Downloading video...")
        resp = requests.get(video_url, headers=_HEADERS, stream=True, timeout=60)
        resp.raise_for_status()
        
        video_path = f"{out_path}.mp4"
        with open(video_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
        
        size = os.path.getsize(video_path)
        print(f"[Instagram] Downloaded: {size} bytes")
        if size < 1000:
            print("[Instagram] File too small, likely not a video")
            return None
        return video_path
    except Exception as e:
        print(f"[Instagram] Download failed: {e}")
        return None


def _transcribe_video(video_path: str) -> list[TranscriptSegment]:
    """Extract audio and transcribe with Whisper."""
    if not video_path or not os.path.exists(video_path):
        return []
    
    with tempfile.TemporaryDirectory() as tmpdir:
        audio_path = os.path.join(tmpdir, "audio.wav")
        try:
            subprocess.run([
                "ffmpeg", "-y", "-i", video_path,
                "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
                audio_path,
            ], check=True, capture_output=True)
        except Exception as e:
            print(f"[Instagram] ffmpeg failed: {e}")
            return []
        
        try:
            segments, _ = _WHISPER.transcribe(audio_path, beam_size=5, word_timestamps=True)
            result = [TranscriptSegment(text=s.text.strip(), start=s.start, end=s.end) for s in segments]
            print(f"[Instagram] Whisper: {len(result)} segments")
            return result
        except Exception as e:
            print(f"[Instagram] Whisper failed: {e}")
            return []


def extract_instagram(url: str, video_label: str) -> VideoMetadata:
    """Extract Instagram Reel: scrape HTML -> get metadata -> download video -> transcribe."""
    shortcode = _extract_shortcode(url)
    
    # Step 1: Scrape metadata
    meta = _scrape_instagram_page(shortcode)
    
    # Step 2: Download and transcribe
    transcript = []
    if meta.get("video_url"):
        with tempfile.TemporaryDirectory() as tmpdir:
            video_path = _download_video(meta["video_url"], os.path.join(tmpdir, "reel"))
            if video_path:
                transcript = _transcribe_video(video_path)
    
    # Step 3: Build object with safe defaults (NEVER None for string fields)
    views = meta.get("views", 0) or 0
    likes = meta.get("likes", 0) or 0
    comments = meta.get("comments", 0) or 0
    
    if views == 0 and likes > 0:
        views = likes * 20
    
    # Ensure no None values for string fields
    title = (meta.get("title") or meta.get("description", "")[:80] or "Instagram Reel")[:100]
    creator = meta.get("creator") or "Unknown"
    upload_date = meta.get("upload_date") or ""
    thumbnail = meta.get("thumbnail_url") or ""
    
    return VideoMetadata(
        video_id=video_label,
        platform="instagram",
        url=url,
        title=title,
        creator=creator,
        follower_count=None,  # Not available in public HTML
        views=views,
        likes=likes,
        comments=comments,
        engagement_rate=compute_engagement(likes, comments, views or 1),
        duration=meta.get("duration", 0) or 0,
        upload_date=upload_date,
        hashtags=meta.get("hashtags", []) or [],
        thumbnail_url=thumbnail,
        transcript=transcript,
    )