import logging
from datetime import datetime, timezone
from typing import Any

import feedparser
import httpx

logger = logging.getLogger(__name__)


def fetch_external_trends(region: str = "US", limit: int = 12) -> list[dict[str, Any]]:
    """
    Fetch real, timestamped trend items from legitimate public feeds:
    1. Google Trends Daily RSS
    2. Hacker News Top Stories (public Firebase API) for tech/creator/AI overlap
    Never fabricates trends if sources are unreachable.
    """
    observed_at = datetime.now(timezone.utc).isoformat()
    items: list[dict[str, Any]] = []

    # Source 1: Google Trends RSS
    geo = (region or "US").upper()[:2]
    gt_url = f"https://trends.google.com/trending/rss?geo={geo}"
    try:
        with httpx.Client(timeout=8.0, follow_redirects=True) as client:
            resp = client.get(gt_url, headers={"User-Agent": "CreatorMindAI/1.0"})
            if resp.status_code == 200:
                parsed = feedparser.parse(resp.text)
                for entry in parsed.entries[:limit]:
                    items.append(
                        {
                            "title": entry.get("title", "").strip(),
                            "source_name": f"Google Trends RSS ({geo})",
                            "source_url": entry.get("link", gt_url),
                            "observed_at": observed_at,
                            "traffic": entry.get("ht_approx_traffic", ""),
                            "summary": entry.get("summary", "")[:300],
                        }
                    )
    except Exception as exc:
        logger.warning("Google Trends RSS fetch failed (%s): %s", gt_url, exc)

    # Source 2: Hacker News Top Stories (legitimate public API)
    try:
        with httpx.Client(timeout=8.0) as client:
            ids_resp = client.get("https://hacker-news.firebaseio.com/v0/topstories.json")
            if ids_resp.status_code == 200:
                top_ids = ids_resp.json()[:6]
                for story_id in top_ids:
                    s_resp = client.get(f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json")
                    if s_resp.status_code == 200:
                        story = s_resp.json() or {}
                        title = story.get("title", "").strip()
                        if title:
                            items.append(
                                {
                                    "title": title,
                                    "source_name": "Hacker News Top Stories",
                                    "source_url": story.get("url") or f"https://news.ycombinator.com/item?id={story_id}",
                                    "observed_at": observed_at,
                                    "score": story.get("score", 0),
                                    "summary": f"Score: {story.get('score', 0)}, Comments: {story.get('descendants', 0)}",
                                }
                            )
    except Exception as exc:
        logger.warning("Hacker News public API fetch failed: %s", exc)

    return [it for it in items if it.get("title")]
