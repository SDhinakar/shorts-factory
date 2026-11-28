"""Stage 01a: Global multi-platform discovery radar & convergence scoring."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common import (
    clean_headline,
    fetch_rss_entries,
    load_json,
    normalize_whitespace,
    request_with_backoff,
    save_json,
)

VISUAL_KEYWORDS: dict[str, float] = {
    "black hole": 2.5,
    "galaxy": 2.0,
    "nebula": 2.0,
    "asteroid": 2.0,
    "eclipse": 2.0,
    "volcano": 2.2,
    "earthquake": 2.0,
    "tectonic": 2.0,
    "tsunami": 2.0,
    "glacier": 1.8,
    "ocean": 1.6,
    "deep sea": 2.2,
    "quantum": 1.9,
    "laser": 1.8,
    "fusion": 2.1,
    "magnet": 1.8,
    "cell": 1.8,
    "neuron": 2.1,
    "dna": 2.0,
    "protein": 1.8,
    "virus": 1.8,
    "fossil": 1.8,
    "pyramid": 1.8,
    "battery": 1.7,
    "turbine": 1.7,
    "rocket": 2.0,
    "telescope": 1.9,
    "nasa": 1.4,
    "esa": 1.4,
    "cern": 1.6,
}

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "over",
    "after", "about", "what", "when", "where", "which", "how", "why",
    "new", "are", "was", "were", "has", "have", "had", "not", "but",
}


def _tokenize_title(title: str) -> set[str]:
    cleaned = clean_headline(title)
    words = re.findall(r"[a-z0-9]{3,}", cleaned.lower())
    return {w for w in words if w not in STOPWORDS}


def _visualizability_score(text: str) -> float:
    lowered = (text or "").lower()
    score = 0.0
    for kw, weight in VISUAL_KEYWORDS.items():
        if kw in lowered:
            score += weight
    return round(min(score, 8.0), 2)


def fetch_gdelt(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Fetch trending articles from GDELT DOC 2.0 API (no key required)."""
    if not cfg.get("enabled", True):
        return []
    items: list[dict[str, Any]] = []
    endpoint = cfg["endpoint"]
    for query in cfg.get("queries", []):
        params = {
            "query": query,
            "mode": "artlist",
            "format": "json",
            "timespan": cfg.get("timespan", "24h"),
            "maxrecords": cfg.get("maxrecords", 50),
            "sort": "HybridRel",
        }
        resp = request_with_backoff(
            "GET", endpoint, params=params, timeout_sec=10, max_retries=2
        )
        resp.raise_for_status()
        payload = resp.json()
        for art in payload.get("articles", []):
            title = clean_headline(art.get("title", ""))
            url = art.get("url", "")
            if not title or not url:
                continue
            items.append(
                {
                    "title": title,
                    "url": url,
                    "summary": title,
                    "published_date": art.get("seendate", ""),
                    "source_platform": "gdelt",
                    "source_name": art.get("domain", "gdelt"),
                    "is_boost_only": False,
                }
            )
    return items


def fetch_newsdata(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Fetch articles from NewsData.io if NEWSDATA_API_KEY is configured."""
    if not cfg.get("enabled", True):
        return []
    api_key = os.environ.get("NEWSDATA_API_KEY", "").strip()
    if not api_key:
        print("[WARN] NEWSDATA_API_KEY not set; skipping NewsData.io.")
        return []

    params = {
        "apikey": api_key,
        "language": cfg.get("language", "en"),
        "category": ",".join(cfg.get("categories", ["science", "technology"])),
    }
    resp = request_with_backoff("GET", cfg["endpoint"], params=params, timeout_sec=25)
    resp.raise_for_status()
    payload = resp.json()
    items: list[dict[str, Any]] = []
    for art in payload.get("results", []):
        title = normalize_whitespace(art.get("title", ""))
        url = art.get("link", "")
        if not title or not url:
            continue
        items.append(
            {
                "title": title,
                "url": url,
                "summary": normalize_whitespace(art.get("description") or title),
                "published_date": art.get("pubDate", ""),
                "source_platform": "newsdata",
                "source_name": art.get("source_id", "newsdata"),
                "is_boost_only": False,
            }
        )
    return items


def fetch_currents(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Fetch articles from Currents API if CURRENTS_API_KEY is configured."""
    if not cfg.get("enabled", True):
        return []
    api_key = os.environ.get("CURRENTS_API_KEY", "").strip()
    if not api_key:
        print("[WARN] CURRENTS_API_KEY not set; skipping Currents API.")
        return []

    params = {"apiKey": api_key, "language": cfg.get("language", "en")}
    resp = request_with_backoff("GET", cfg["endpoint"], params=params, timeout_sec=25)
    resp.raise_for_status()
    payload = resp.json()
    items: list[dict[str, Any]] = []
    for art in payload.get("news", []):
        title = normalize_whitespace(art.get("title", ""))
        url = art.get("url", "")
        if not title or not url:
            continue
        items.append(
            {
                "title": title,
                "url": url,
                "summary": normalize_whitespace(art.get("description") or title),
                "published_date": art.get("published", ""),
                "source_platform": "currents",
                "source_name": "currents",
                "is_boost_only": False,
            }
        )
    return items


def fetch_wikimedia_top(cfg: dict[str, Any], target_date: dt.date | None = None) -> list[dict[str, Any]]:
    """Fetch daily Top viewed English Wikipedia pages using compliant User-Agent."""
    if not cfg.get("enabled", True):
        return []
    day = target_date or (dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1))
    url = cfg["endpoint_template"].format(
        year=f"{day.year:04d}", month=f"{day.month:02d}", day=f"{day.day:02d}"
    )
    headers = {"User-Agent": cfg["user_agent"]}
    resp = request_with_backoff("GET", url, headers=headers, timeout_sec=10, max_retries=2)
    resp.raise_for_status()
    payload = resp.json()

    excludes = tuple(cfg.get("exclude_prefixes", []))
    max_items = int(cfg.get("max_items", 40))
    items: list[dict[str, Any]] = []
    for entry in payload.get("items", [{}])[0].get("articles", []):
        article = entry.get("article", "")
        if not article or article.startswith(excludes):
            continue
        title = article.replace("_", " ")
        items.append(
            {
                "title": title,
                "url": f"https://en.wikipedia.org/wiki/{article}",
                "summary": f"Wikipedia top viewed ({entry.get('views', 0)} views): {title}",
                "published_date": day.isoformat(),
                "source_platform": "wikimedia",
                "source_name": "en.wikipedia",
                "views": entry.get("views", 0),
                "is_boost_only": False,
            }
        )
        if len(items) >= max_items:
            break
    return items


def fetch_hacker_news(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Fetch top stories from the public Hacker News Firebase API."""
    if not cfg.get("enabled", True):
        return []
    resp = request_with_backoff(
        "GET", cfg["topstories_url"], timeout_sec=10, max_retries=2
    )
    resp.raise_for_status()
    story_ids = resp.json()[: int(cfg.get("max_items", 30))]

    items: list[dict[str, Any]] = []
    template = cfg["item_url_template"]
    for sid in story_ids:
        try:
            item_resp = request_with_backoff(
                "GET", template.format(item_id=sid), timeout_sec=10, max_retries=1
            )
        except Exception:  # noqa: BLE001
            continue
        if item_resp.status_code != 200:
            continue
        story = item_resp.json() or {}
        title = normalize_whitespace(story.get("title", ""))
        url = story.get("url") or f"https://news.ycombinator.com/item?id={sid}"
        if not title:
            continue
        items.append(
            {
                "title": title,
                "url": url,
                "summary": title,
                "published_date": str(story.get("time", "")),
                "source_platform": "hacker_news",
                "source_name": "hacker_news",
                "score": story.get("score", 0),
                "is_boost_only": False,
            }
        )
    return items


def fetch_tier_rss_feeds(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Ingest Tier-1 & Tier-2 science/news RSS feeds once per run as verified seeds."""
    if not cfg.get("enabled", True):
        return []
    max_per_feed = int(cfg.get("max_items_per_feed", 15))
    items: list[dict[str, Any]] = []

    for feed in cfg.get("feeds", []):
        feed_url = feed.get("url", "")
        feed_name = feed.get("name", feed_url)
        if not feed_url:
            continue
        try:
            for entry in fetch_rss_entries(
                feed_url, max_items=max_per_feed, timeout_sec=10, max_retries=2
            ):
                items.append(
                    {
                        **entry,
                        "source_platform": f"rss_tier{feed.get('tier', 2)}",
                        "source_name": feed_name,
                        "is_boost_only": False,
                    }
                )
        except Exception as exc:  # noqa: BLE001 - non-critical feed
            print(f"[WARN] RSS feed '{feed_name}' failed ({exc}); continuing.")
    return items


def fetch_google_trends_rss(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Fetch Google Trends RSS as an optional discovery boost signal only."""
    if not cfg.get("enabled", True):
        return []
    resp = request_with_backoff("GET", cfg["endpoint"], timeout_sec=10, max_retries=2)
    resp.raise_for_status()
    root = ET.fromstring(resp.text)
    items: list[dict[str, Any]] = []
    for item_el in root.findall(".//item"):
        title = normalize_whitespace(item_el.findtext("title") or "")
        link = normalize_whitespace(item_el.findtext("link") or "")
        if not title:
            continue
        items.append(
            {
                "title": title,
                "url": link or cfg["endpoint"],
                "summary": title,
                "published_date": normalize_whitespace(item_el.findtext("pubDate") or ""),
                "source_platform": "google_trends_rss",
                "source_name": "google_trends",
                "is_boost_only": True,
            }
        )
    return items


def fetch_youtube_boost(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Fetch optional YouTube Data API trending boost if YOUTUBE_DATA_API_KEY is set."""
    if not cfg.get("enabled", False):
        return []
    api_key = os.environ.get("YOUTUBE_DATA_API_KEY", "").strip()
    if not api_key:
        print("[WARN] YOUTUBE_DATA_API_KEY not set; skipping YouTube boost.")
        return []
    params = {
        "part": "snippet",
        "chart": "mostPopular",
        "videoCategoryId": "28",  # Science & Technology
        "maxResults": 20,
        "key": api_key,
    }
    resp = request_with_backoff("GET", cfg["endpoint"], params=params, timeout_sec=20)
    resp.raise_for_status()
    items: list[dict[str, Any]] = []
    for vid in resp.json().get("items", []):
        snip = vid.get("snippet", {})
        title = normalize_whitespace(snip.get("title", ""))
        if not title:
            continue
        items.append(
            {
                "title": title,
                "url": f"https://www.youtube.com/watch?v={vid.get('id', '')}",
                "summary": normalize_whitespace(snip.get("description", "")[:300]),
                "published_date": snip.get("publishedAt", ""),
                "source_platform": "youtube_trending",
                "source_name": "youtube",
                "is_boost_only": True,
            }
        )
    return items


def cluster_and_rank_candidates(
    raw_items: list[dict[str, Any]], *, top_n: int = 5
) -> list[dict[str, Any]]:
    """Cluster items by title token overlap and rank by convergence + 3D visualizability."""
    clusters: list[dict[str, Any]] = []

    for item in raw_items:
        tokens = _tokenize_title(item["title"])
        if not tokens:
            continue

        matched_cluster: dict[str, Any] | None = None
        best_jaccard = 0.0
        for cluster in clusters:
            union = tokens | cluster["tokens"]
            if not union:
                continue
            jaccard = len(tokens & cluster["tokens"]) / len(union)
            if jaccard >= 0.30 and jaccard > best_jaccard:
                best_jaccard = jaccard
                matched_cluster = cluster

        if matched_cluster is None:
            clusters.append(
                {
                    "primary_title": item["title"],
                    "tokens": set(tokens),
                    "items": [item],
                    "platforms": {item["source_platform"]},
                    "non_boost_platforms": (
                        set() if item.get("is_boost_only") else {item["source_platform"]}
                    ),
                    "boost_platforms": (
                        {item["source_platform"]} if item.get("is_boost_only") else set()
                    ),
                }
            )
        else:
            matched_cluster["items"].append(item)
            matched_cluster["tokens"] |= tokens
            matched_cluster["platforms"].add(item["source_platform"])
            if item.get("is_boost_only"):
                matched_cluster["boost_platforms"].add(item["source_platform"])
            else:
                matched_cluster["non_boost_platforms"].add(item["source_platform"])

    ranked: list[dict[str, Any]] = []
    for cluster in clusters:
        # Boost-only signals (Trends / YouTube) may NEVER be a sole trigger.
        if not cluster["non_boost_platforms"]:
            continue

        combined_text = " ".join(
            f"{it['title']} {it.get('summary', '')}" for it in cluster["items"][:5]
        )
        convergence_score = (
            len(cluster["non_boost_platforms"]) * 3.0
            + len(cluster["boost_platforms"]) * 1.0
            + min(len(cluster["items"]), 6) * 0.4
        )
        visual_score = _visualizability_score(combined_text)
        total_score = round(convergence_score + visual_score, 3)

        # Prefer non-boost item as representative headline.
        rep = next(
            (it for it in cluster["items"] if not it.get("is_boost_only")),
            cluster["items"][0],
        )
        ranked.append(
            {
                "candidate_id": f"cand_{len(ranked) + 1:03d}",
                "topic_title": rep["title"],
                "total_score": total_score,
                "convergence_score": round(convergence_score, 3),
                "visualizability_score": visual_score,
                "platforms": sorted(cluster["platforms"]),
                "non_boost_platforms": sorted(cluster["non_boost_platforms"]),
                "urls": [it["url"] for it in cluster["items"]],
                "evidence_items": cluster["items"][:10],
            }
        )

    ranked.sort(key=lambda c: c["total_score"], reverse=True)
    return ranked[:top_n]


def run_radar(config_dir: Path, work_dir: Path) -> dict[str, Any]:
    """Run all optional discovery sources and write radar_candidates.json."""
    sources = load_json(config_dir / "sources.json")
    radar_cfg = sources["radar"]

    # Reddit must remain disabled unless explicitly configured with OAuth.
    if radar_cfg.get("reddit", {}).get("enabled", False):
        print("[WARN] Reddit flag enabled in config, but unauthenticated scraping is forbidden; skipping.")

    fetchers = [
        ("gdelt_doc", fetch_gdelt),
        ("tier_rss_feeds", fetch_tier_rss_feeds),
        ("newsdata", fetch_newsdata),
        ("currents", fetch_currents),
        ("wikimedia_pageviews", fetch_wikimedia_top),
        ("hacker_news", fetch_hacker_news),
        ("google_trends_rss", fetch_google_trends_rss),
        ("youtube_trending", fetch_youtube_boost),
    ]

    all_items: list[dict[str, Any]] = []
    source_status: dict[str, Any] = {}
    for key, fn in fetchers:
        try:
            fetched = fn(radar_cfg.get(key, {}))
            all_items.extend(fetched)
            source_status[key] = {"ok": True, "count": len(fetched)}
        except Exception as exc:  # noqa: BLE001 - discovery sources are optional
            print(f"[WARN] Discovery source '{key}' failed and was skipped: {exc}")
            source_status[key] = {"ok": False, "error": str(exc), "count": 0}

    top_candidates = cluster_and_rank_candidates(all_items, top_n=5)
    result = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "total_raw_items": len(all_items),
        "source_status": source_status,
        "candidates": top_candidates,
    }
    save_json(work_dir / "radar_candidates.json", result)
    print(f"[INFO] Radar produced {len(top_candidates)} ranked candidates from {len(all_items)} raw items.")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 01a: Global Discovery Radar")
    parser.add_argument("--config-dir", type=Path, default=Path("config"))
    parser.add_argument("--work-dir", type=Path, default=Path("work"))
    args = parser.parse_args()
    run_radar(args.config_dir, args.work_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
