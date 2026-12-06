"""Competitor Radar: query YouTube Data API v3 for top viral 3D engineering Shorts from the last 60 days."""
import argparse
import json
import os
import re
import statistics
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

CORE_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_ROOT = os.path.dirname(CORE_DIR)
DEFAULT_TOKEN = os.path.join(WORKSPACE_ROOT, "client_secrets", "token.json")
DEFAULT_OUT = os.path.join(WORKSPACE_ROOT, "projects", "competitor_vault.json")

DEFAULT_QUERIES = [
    "how it works 3d animation shorts",
    "mechanical paradox 3d shorts",
    "engineering teardown 3d shorts",
]

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "you", "your", "how",
    "why", "what", "when", "into", "about", "are", "was", "were", "can", "will",
    "shorts", "short", "youtube", "video", "animation", "3d", "work", "works",
}

sys.path.insert(0, CORE_DIR)
from youtube_uploader import HeadlessAuthError, get_credentials  # noqa: E402


def parse_iso_duration_sec(iso_dur):
    """Parse YouTube ISO 8601 duration (e.g. 'PT42S' or 'PT1M5S') into integer seconds."""
    m = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", iso_dur or "")
    if not m:
        return 0
    hours = int(m.group(1) or 0)
    mins = int(m.group(2) or 0)
    secs = int(m.group(3) or 0)
    return hours * 3600 + mins * 60 + secs


def _extract_keywords(title, tags):
    raw = " ".join([title or ""] + list(tags or []))
    toks = re.findall(r"[a-z0-9]+", raw.lower())
    return [t for t in toks if len(t) >= 3 and t not in STOPWORDS and not t.isdigit()]


def fetch_competitor_shorts(queries=None, days=60, top_n=20, token_path=DEFAULT_TOKEN):
    """Fetch top viral Shorts across queries using YouTube Data API v3."""
    from googleapiclient.discovery import build

    queries = queries or DEFAULT_QUERIES
    creds = get_credentials(token_path, None, headless=True)
    youtube = build("youtube", "v3", credentials=creds)

    published_after = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    candidates = {}

    for query in queries:
        resp = youtube.search().list(
            part="id",
            q=query,
            type="video",
            videoDuration="short",
            order="viewCount",
            publishedAfter=published_after,
            maxResults=25,
            relevanceLanguage="en",
        ).execute()
        for item in resp.get("items", []):
            vid = item.get("id", {}).get("videoId")
            if vid and vid not in candidates:
                candidates[vid] = query

    all_ids = list(candidates.keys())
    records = []
    for i in range(0, len(all_ids), 50):
        batch = all_ids[i : i + 50]
        if not batch:
            continue
        v_resp = youtube.videos().list(
            part="snippet,contentDetails,statistics",
            id=",".join(batch),
        ).execute()
        for item in v_resp.get("items", []):
            vid = item["id"]
            snip = item.get("snippet", {})
            st = item.get("statistics", {})
            cd = item.get("contentDetails", {})
            dur_iso = cd.get("duration", "PT0S")
            dur_sec = parse_iso_duration_sec(dur_iso)
            # Keep true Shorts-format runtimes (<= 90s)
            if dur_sec <= 0 or dur_sec > 90:
                continue

            views = int(st.get("viewCount", 0))
            likes = int(st.get("likeCount", 0))
            comments = int(st.get("commentCount", 0))
            ratio = round((likes / views), 4) if views > 0 else 0.0
            tags = snip.get("tags", []) or []
            title = snip.get("title", "")

            records.append({
                "video_id": vid,
                "url": f"https://youtu.be/{vid}",
                "title": title,
                "channel_title": snip.get("channelTitle", ""),
                "query": candidates.get(vid, ""),
                "published_at": snip.get("publishedAt", ""),
                "duration_iso": dur_iso,
                "duration_sec": dur_sec,
                "view_count": views,
                "like_count": likes,
                "comment_count": comments,
                "like_to_view_ratio": ratio,
                "tags": tags[:20],
                "description": (snip.get("description", "") or "")[:600],
                "keywords": sorted(set(_extract_keywords(title, tags))),
            })

    records.sort(key=lambda r: r["view_count"], reverse=True)
    top_records = records[:top_n]
    for idx, rec in enumerate(top_records, 1):
        rec["rank"] = idx
    return top_records


def summarize_benchmarks(records):
    """Compute engagement ratios, median runtime, and high-demand keywords across viral Shorts."""
    if not records:
        return {
            "count": 0,
            "median_runtime_sec": 0.0,
            "mean_runtime_sec": 0.0,
            "top5_avg_runtime_sec": 0.0,
            "median_like_to_view_ratio": 0.0,
            "weighted_like_to_view_ratio": 0.0,
            "keyword_demand": {},
        }

    durs = [r["duration_sec"] for r in records]
    ratios = [r["like_to_view_ratio"] for r in records]
    tot_views = sum(r["view_count"] for r in records)
    tot_likes = sum(r["like_count"] for r in records)

    kw_views = Counter()
    for r in records:
        for kw in r.get("keywords", []):
            kw_views[kw] += r["view_count"]

    top5_durs = [r["duration_sec"] for r in records[:5]]
    return {
        "count": len(records),
        "median_runtime_sec": round(float(statistics.median(durs)), 2),
        "mean_runtime_sec": round(sum(durs) / len(durs), 2),
        "top5_avg_runtime_sec": round(sum(top5_durs) / len(top5_durs), 2) if top5_durs else 0.0,
        "median_like_to_view_ratio": round(float(statistics.median(ratios)), 4),
        "weighted_like_to_view_ratio": round((tot_likes / tot_views), 4) if tot_views > 0 else 0.0,
        "keyword_demand": dict(kw_views.most_common(40)),
    }


def run_radar(out_path=DEFAULT_OUT, days=60, top_n=20, dry_run=False, token_path=DEFAULT_TOKEN):
    try:
        top_records = fetch_competitor_shorts(days=days, top_n=top_n, token_path=token_path)
    except HeadlessAuthError as exc:
        print(f"OAuth re-auth required for YouTube Data API v3: {exc}", file=sys.stderr)
        return None

    benchmarks = summarize_benchmarks(top_records)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "lookback_days": days,
        "queries": DEFAULT_QUERIES,
        "benchmarks": benchmarks,
        "videos": top_records,
    }

    if not dry_run:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        print(f"Saved top {len(top_records)} viral Shorts to {out_path}")
    else:
        print(f"[DRY-RUN] Would write {len(top_records)} viral Shorts to {out_path}")

    print(
        f"Benchmarks ({benchmarks['count']} videos): "
        f"median_dur={benchmarks['median_runtime_sec']}s | "
        f"top5_avg_dur={benchmarks['top5_avg_runtime_sec']}s | "
        f"weighted_like/view={benchmarks['weighted_like_to_view_ratio']:.2%} | "
        f"median_like/view={benchmarks['median_like_to_view_ratio']:.2%}"
    )
    print("\nTop 5 Viral Competitor Benchmarks:")
    print("-" * 108)
    print(f"{'#':<3} {'ID':<13} {'Dur':>5} {'Views':>11} {'Likes':>9} {'Ratio':>7}  {'Title'}")
    print("-" * 108)
    for r in top_records[:5]:
        print(
            f"{r['rank']:<3} {r['video_id']:<13} {r['duration_sec']:>4}s "
            f"{r['view_count']:>11,} {r['like_count']:>9,} {r['like_to_view_ratio']*100:>6.2f}%  {r['title'][:52]}"
        )
    print("-" * 108)
    return payload


def main():
    ap = argparse.ArgumentParser(description="Fetch top viral 3D engineering Shorts from the last 60 days.")
    ap.add_argument("--out", default=DEFAULT_OUT, help="Output competitor_vault.json path")
    ap.add_argument("--days", type=int, default=60, help="Lookback window in days (default: 60)")
    ap.add_argument("--top-n", type=int, default=20, help="Number of viral Shorts to retain (default: 20)")
    ap.add_argument("--dry-run", action="store_true", help="Query API and print benchmarks without writing JSON")
    args = ap.parse_args()
    run_radar(out_path=args.out, days=args.days, top_n=args.top_n, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
