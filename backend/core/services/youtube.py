"""Optional live YouTube recommendations (YouTube Data API v3).

Returns [] when YOUTUBE_API_KEY is not configured, so the app works fully offline
using the curated resources stored in the database.
"""
import requests
from django.conf import settings

API_URL = "https://www.googleapis.com/youtube/v3/search"


def search_videos(query: str, max_results: int = 3):
    key = settings.YOUTUBE_API_KEY
    if not key:
        return []
    try:
        resp = requests.get(API_URL, params={
            "part": "snippet", "type": "video", "maxResults": max_results,
            "q": query, "key": key, "videoEmbeddable": "true", "safeSearch": "strict",
        }, timeout=6)
        resp.raise_for_status()
    except requests.RequestException:
        return []
    return [{
        "title": item["snippet"]["title"],
        "url": f"https://www.youtube.com/watch?v={item['id']['videoId']}",
        "provider": item["snippet"]["channelTitle"],
        "resource_type": "video",
        "is_free": True,
    } for item in resp.json().get("items", [])]
