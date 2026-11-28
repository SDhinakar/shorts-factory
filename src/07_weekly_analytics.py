"""Stage 07: Read-only YouTube Analytics -> Weekly Markdown Report + PR Playbook Diff."""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import os
import sys
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common import load_json, save_json

YOUTUBE_READONLY_SCOPES = [
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def build_youtube_clients():
    """Authenticate read-only OAuth credentials for YouTube Data and Analytics APIs."""
    client_id = os.environ.get("YOUTUBE_OAUTH_CLIENT_ID", "").strip()
    client_secret = os.environ.get("YOUTUBE_OAUTH_CLIENT_SECRET", "").strip()
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
    if not (client_id and client_secret and refresh_token):
        raise RuntimeError(
            "YOUTUBE_OAUTH_CLIENT_ID, YOUTUBE_OAUTH_CLIENT_SECRET, and YOUTUBE_REFRESH_TOKEN must be set."
        )

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=YOUTUBE_READONLY_SCOPES,
    )
    creds.refresh(Request())
    yt_data = build("youtube", "v3", credentials=creds, cache_discovery=False)
    yt_analytics = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)
    return yt_data, yt_analytics


def fetch_recent_shorts_metrics(
    yt_data: Any, yt_analytics: Any, *, days: int = 7, max_videos: int = 10
) -> list[dict[str, Any]]:
    """Query engagedViews, averageViewDuration, averageViewPercentage, and per-video retention."""
    end_date = dt.datetime.now(dt.timezone.utc).date()
    start_date = end_date - dt.timedelta(days=days)

    search_resp = (
        yt_data.search()
        .list(part="id,snippet", forMine=True, type="video", order="date", maxResults=max_videos)
        .execute()
    )
    videos = [
        {
            "video_id": item["id"]["videoId"],
            "title": item["snippet"].get("title", "Untitled"),
            "published_at": item["snippet"].get("publishedAt", ""),
        }
        for item in search_resp.get("items", [])
        if item.get("id", {}).get("videoId")
    ]

    results: list[dict[str, Any]] = []
    for vid in videos:
        vid_id = vid["video_id"]
        summary_resp = (
            yt_analytics.reports()
            .query(
                ids="channel==MINE",
                startDate=start_date.isoformat(),
                endDate=end_date.isoformat(),
                metrics="engagedViews,averageViewDuration,averageViewPercentage",
                filters=f"video=={vid_id}",
            )
            .execute()
        )
        rows = summary_resp.get("rows") or []
        if rows:
            engaged_views, avg_dur, avg_pct = rows[0]
        else:
            engaged_views, avg_dur, avg_pct = "UNAVAILABLE", "UNAVAILABLE", "UNAVAILABLE"

        # Query retention strictly ONE video at a time per API constraint.
        retention_resp = (
            yt_analytics.reports()
            .query(
                ids="channel==MINE",
                startDate=start_date.isoformat(),
                endDate=end_date.isoformat(),
                dimensions="elapsedVideoTimeRatio",
                metrics="audienceWatchRatio,relativeRetentionPerformance",
                filters=f"video=={vid_id}",
            )
            .execute()
        )
        ret_rows = retention_resp.get("rows") or []
        hook_3s_ratio: Any = "UNAVAILABLE"
        dropoff_ratio: Any = "UNAVAILABLE"
        if ret_rows:
            # First ~10% of video approximates early hook hold
            early_pts = [r[1] for r in ret_rows if float(r[0]) <= 0.10]
            if early_pts:
                hook_3s_ratio = round(float(early_pts[-1]), 4)
            # Find steepest interval drop
            max_drop = 0.0
            max_drop_at = None
            for prev_r, cur_r in zip(ret_rows, ret_rows[1:]):
                drop = float(prev_r[1]) - float(cur_r[1])
                if drop > max_drop:
                    max_drop = drop
                    max_drop_at = float(cur_r[0])
            if max_drop_at is not None:
                dropoff_ratio = f"{round(max_drop_at * 100, 1)}% (-{round(max_drop * 100, 1)}pp)"

        results.append(
            {
                **vid,
                "engagedViews": engaged_views,
                "averageViewDuration": avg_dur,
                "averageViewPercentage": avg_pct,
                "early_hook_watch_ratio": hook_3s_ratio,
                "steepest_dropoff": dropoff_ratio,
            }
        )
    return results


def propose_playbook_updates(
    metrics: list[dict[str, Any]], playbook: dict[str, Any]
) -> tuple[dict[str, Any], list[str]]:
    """Propose conservative playbook.json edits for PR review without fabricating missing data."""
    updated = copy.deepcopy(playbook)
    notes: list[str] = []

    valid_hooks = [
        float(m["early_hook_watch_ratio"])
        for m in metrics
        if m["early_hook_watch_ratio"] != "UNAVAILABLE"
    ]
    valid_pcts = [
        float(m["averageViewPercentage"])
        for m in metrics
        if m["averageViewPercentage"] != "UNAVAILABLE"
    ]

    if valid_hooks:
        avg_hook = sum(valid_hooks) / len(valid_hooks)
        target_hook = float(playbook.get("analytics_tuning", {}).get("target_hook_retention_at_3s", 0.72))
        if avg_hook < target_hook:
            cur_hold = float(updated["pacing_rules"].get("max_single_visual_hold_sec", 5.5))
            new_hold = round(max(3.5, cur_hold - 0.5), 2)
            updated["pacing_rules"]["max_single_visual_hold_sec"] = new_hold
            notes.append(
                f"Early hook retention averaged {avg_hook:.2f} (< {target_hook:.2f}); "
                f"proposing max_single_visual_hold_sec: {cur_hold} -> {new_hold}."
            )
    else:
        notes.append("Early hook retention UNAVAILABLE across sample; no hook pacing edit proposed.")

    if valid_pcts:
        avg_pct = sum(valid_pcts) / len(valid_pcts)
        target_pct = float(playbook.get("analytics_tuning", {}).get("target_average_view_percentage", 85.0))
        if avg_pct < target_pct:
            cur_max = int(updated.get("word_count_max", 115))
            new_max = max(95, cur_max - 5)
            updated["word_count_max"] = new_max
            notes.append(
                f"averageViewPercentage averaged {avg_pct:.1f}% (< {target_pct:.1f}%); "
                f"proposing tighter word_count_max: {cur_max} -> {new_max}."
            )
    else:
        notes.append("averageViewPercentage UNAVAILABLE across sample; no word count edit proposed.")

    return updated, notes


def generate_weekly_report(
    config_dir: Path, reports_dir: Path, *, yt_data: Any = None, yt_analytics: Any = None
) -> Path:
    """Create weekly_YYYY-WW.md and propose config/playbook.json diff for human PR approval."""
    now = dt.datetime.now(dt.timezone.utc)
    iso_year, iso_week, _ = now.isocalendar()
    report_path = reports_dir / f"weekly_{iso_year}-{iso_week:02d}.md"

    playbook_path = config_dir / "playbook.json"
    playbook = load_json(playbook_path)

    if yt_data is None or yt_analytics is None:
        yt_data, yt_analytics = build_youtube_clients()

    metrics = fetch_recent_shorts_metrics(yt_data, yt_analytics)
    proposed_playbook, notes = propose_playbook_updates(metrics, playbook)
    if proposed_playbook != playbook:
        save_json(playbook_path, proposed_playbook)

    lines = [
        f"# Weekly YouTube Shorts Analytics Report ({iso_year}-W{iso_week:02d})\n\n",
        f"Generated: `{now.isoformat()}`\n\n",
        "## Video Performance & Single-Video Retention\n\n",
        "| Video ID | Title | Engaged Views | Avg Dur (s) | Avg % | Early Hook Ratio | Steepest Drop-Off |\n",
        "| --- | --- | --- | --- | --- | --- | --- |\n",
    ]
    if not metrics:
        lines.append("| UNAVAILABLE | No recent Shorts returned | UNAVAILABLE | UNAVAILABLE | UNAVAILABLE | UNAVAILABLE | UNAVAILABLE |\n")
    else:
        for m in metrics:
            lines.append(
                f"| `{m['video_id']}` | {m['title']} | {m['engagedViews']} | "
                f"{m['averageViewDuration']} | {m['averageViewPercentage']} | "
                f"{m['early_hook_watch_ratio']} | {m['steepest_dropoff']} |\n"
            )

    lines.append("\n## Proposed `config/playbook.json` Recommendations (Requires PR Approval)\n\n")
    for note in notes:
        lines.append(f"- {note}\n")

    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path.write_text("".join(lines), encoding="utf-8")
    print(f"[INFO] Wrote weekly analytics report: {report_path}")
    return report_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 07: Weekly Analytics Report")
    parser.add_argument("--config-dir", type=Path, default=Path("config"))
    parser.add_argument("--reports-dir", type=Path, default=Path("reports"))
    args = parser.parse_args()
    generate_weekly_report(args.config_dir, args.reports_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
