"""Daily YouTube Data API v3 analyst: fetch metrics, score engagement, update vault weights & tighten gates if needed."""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone

CORE_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_ROOT = os.path.dirname(CORE_DIR)
DEFAULT_HISTORY = os.path.join(WORKSPACE_ROOT, "projects", "history.json")
DEFAULT_VAULT = os.path.join(WORKSPACE_ROOT, "projects", "topics_vault.json")
DEFAULT_QUALITY_GATE = os.path.join(CORE_DIR, "quality_gate.py")
DEFAULT_TOKEN = os.path.join(WORKSPACE_ROOT, "client_secrets", "token.json")

sys.path.insert(0, CORE_DIR)
from vault import atomic_write_json, atomic_write_text  # noqa: E402
from youtube_uploader import HeadlessAuthError, get_credentials  # noqa: E402

# Hard analyst safety floors & bi-directional ceilings
SAFETY_MIN_TOTAL_WORDS = 46
SAFETY_MIN_HOOK_WORDS = 4
SAFETY_MIN_HOOK_SEC = 1.40

CEIL_MAX_TOTAL_WORDS = 58
CEIL_TARGET_MAX_WORDS = 56
CEIL_MAX_HOOK_WORDS = 6
CEIL_MAX_HOOK_SEC = 1.85
ROLLING_WINDOW_SIZE = 5


def fetch_channel_and_videos(video_ids, token_path=DEFAULT_TOKEN, client_secret=None):
    """Fetch channel summary and per-video stats for all video_ids via YouTube Data API v3."""
    from googleapiclient.discovery import build

    creds = get_credentials(token_path, client_secret, headless=True)
    youtube = build("youtube", "v3", credentials=creds)

    ch_resp = youtube.channels().list(part="snippet,statistics", mine=True).execute()
    items = ch_resp.get("items", [])
    channel_info = items[0] if items else {}

    video_map = {}
    unique_ids = [vid for vid in dict.fromkeys(video_ids) if vid]
    for i in range(0, len(unique_ids), 50):
        batch = unique_ids[i : i + 50]
        v_resp = youtube.videos().list(
            part="snippet,status,statistics,contentDetails",
            id=",".join(batch),
        ).execute()
        for item in v_resp.get("items", []):
            video_map[item["id"]] = item

    return channel_info, video_map


def compute_domain_weights(topics, video_metrics_by_slug):
    """Compute normalized engagement weights per domain cleanly from view & like/view performance."""
    buckets = {}
    for topic in topics:
        slug = topic.get("slug", "")
        domain = topic.get("domain", "general")
        b = buckets.setdefault(domain, {"views": 0, "likes": 0, "comments": 0, "public_count": 0, "total_count": 0})
        b["total_count"] += 1
        m = video_metrics_by_slug.get(slug)
        if m and m.get("privacy_status") == "public":
            b["public_count"] += 1
            b["views"] += m["views"]
            b["likes"] += m["likes"]
            b["comments"] += m["comments"]

    weights = {}
    for domain, b in sorted(buckets.items()):
        if b["public_count"] == 0 or b["views"] == 0:
            # Neutral weight until public audience signal arrives
            weight = 1.0
            like_ratio = None
        else:
            like_ratio = b["likes"] / b["views"]
            avg_views = b["views"] / b["public_count"]
            # Boost domains combining healthy like-to-view engagement & views; penalize very low ratios
            ratio_score = min(1.6, max(0.6, 0.7 + like_ratio * 18.0))
            volume_boost = 1.15 if avg_views >= 25 else 1.0
            weight = round(min(2.0, max(0.5, ratio_score * volume_boost)), 3)

        weights[domain] = {
            "weight": weight,
            "public_videos": b["public_count"],
            "total_videos": b["total_count"],
            "views": b["views"],
            "likes": b["likes"],
            "like_to_view_ratio": round(like_ratio, 4) if like_ratio is not None else None,
        }
    return weights


def tune_quality_gate(
    quality_gate_path,
    rolling_like_ratio,
    rolling_public_views,
    target_like_ratio=0.025,
    prev_rolling_ratio=None,
    dry_run=False,
):
    """Bi-directionally tune hook & word gates using rolling 5-upload performance while respecting safety floors & ceilings."""
    if rolling_public_views < 20:
        return {
            "tightened": False,
            "loosened": False,
            "direction": "unchanged",
            "reason": f"insufficient rolling public view sample ({rolling_public_views} < 20)",
            "changes": [],
        }

    with open(quality_gate_path, encoding="utf-8") as f:
        src = f.read()

    updated = src
    changes = []

    def _get_int(name, default):
        m = re.search(rf"^{name}\s*=\s*(\d+)", updated, flags=re.M)
        return int(m.group(1)) if m else default

    def _get_float(name, default):
        m = re.search(rf"^{name}\s*=\s*([0-9.]+)", updated, flags=re.M)
        return float(m.group(1)) if m else default

    def _set_int(name, nxt, cur):
        nonlocal updated
        if nxt != cur:
            updated = re.sub(rf"^({name}\s*=\s*)\d+", rf"\g<1>{nxt}", updated, count=1, flags=re.M)
            changes.append(f"{name}: {cur} -> {nxt}")

    def _set_float(name, nxt, cur):
        nonlocal updated
        if round(nxt, 2) != round(cur, 2):
            updated = re.sub(rf"^({name}\s*=\s*)[0-9.]+", rf"\g<1>{nxt:.2f}", updated, count=1, flags=re.M)
            changes.append(f"{name}: {cur:.2f} -> {nxt:.2f}")

    # Enforce hard safety floors first in case thresholds were ever pushed below minimums
    _set_int("MIN_TOTAL_WORDS", max(SAFETY_MIN_TOTAL_WORDS, _get_int("MIN_TOTAL_WORDS", SAFETY_MIN_TOTAL_WORDS)), _get_int("MIN_TOTAL_WORDS", SAFETY_MIN_TOTAL_WORDS))
    _set_int("MIN_HOOK_WORDS", max(SAFETY_MIN_HOOK_WORDS, _get_int("MIN_HOOK_WORDS", SAFETY_MIN_HOOK_WORDS)), _get_int("MIN_HOOK_WORDS", SAFETY_MIN_HOOK_WORDS))
    _set_float("MIN_HOOK_SEC", max(SAFETY_MIN_HOOK_SEC, _get_float("MIN_HOOK_SEC", SAFETY_MIN_HOOK_SEC)), _get_float("MIN_HOOK_SEC", SAFETY_MIN_HOOK_SEC))

    meets_target = rolling_like_ratio >= target_like_ratio
    stabilized = (
        prev_rolling_ratio is not None
        and rolling_like_ratio >= prev_rolling_ratio
        and abs(rolling_like_ratio - prev_rolling_ratio) <= 0.002
    )

    direction = "unchanged"
    if meets_target or stabilized:
        # Loosen gently (+1 word / +0.05s) up to ceilings
        cur_tw = _get_int("TARGET_MAX_WORDS", 52)
        cur_mw = _get_int("MAX_TOTAL_WORDS", 56)
        cur_hw = _get_int("MAX_HOOK_WORDS", 6)
        cur_hs = _get_float("MAX_HOOK_SEC", 1.80)

        nxt_tw = min(CEIL_TARGET_MAX_WORDS, cur_tw + 1)
        nxt_mw = min(CEIL_MAX_TOTAL_WORDS, max(nxt_tw + 2, cur_mw + 1))
        nxt_hw = min(CEIL_MAX_HOOK_WORDS, cur_hw + 1)
        nxt_hs = round(min(CEIL_MAX_HOOK_SEC, cur_hs + 0.05), 2)

        _set_int("TARGET_MAX_WORDS", nxt_tw, cur_tw)
        _set_int("MAX_TOTAL_WORDS", nxt_mw, cur_mw)
        _set_int("MAX_HOOK_WORDS", nxt_hw, cur_hw)
        _set_float("MAX_HOOK_SEC", nxt_hs, cur_hs)
        direction = "loosened" if changes else "unchanged"
        why = (
            f"rolling 5-upload like/view {rolling_like_ratio:.2%} >= target {target_like_ratio:.2%}"
            if meets_target
            else f"rolling 5-upload like/view stabilized ({rolling_like_ratio:.2%} vs prior {prev_rolling_ratio:.2%})"
        )
        if not changes:
            why += " (thresholds already at ceilings)"
    else:
        # Tighten gently (-1 word / -0.05s) down to hard safety floors
        cur_hw = _get_int("MAX_HOOK_WORDS", 6)
        cur_hs = _get_float("MAX_HOOK_SEC", 1.80)
        cur_tw = _get_int("TARGET_MAX_WORDS", 52)
        cur_mw = _get_int("MAX_TOTAL_WORDS", 56)

        nxt_hw = max(SAFETY_MIN_HOOK_WORDS, cur_hw - 1)
        nxt_hs = round(max(SAFETY_MIN_HOOK_SEC, cur_hs - 0.05), 2)
        nxt_tw = max(SAFETY_MIN_TOTAL_WORDS, cur_tw - 1)
        nxt_mw = max(SAFETY_MIN_TOTAL_WORDS, max(nxt_tw, cur_mw - 1))

        _set_int("MAX_HOOK_WORDS", nxt_hw, cur_hw)
        _set_float("MAX_HOOK_SEC", nxt_hs, cur_hs)
        _set_int("TARGET_MAX_WORDS", nxt_tw, cur_tw)
        _set_int("MAX_TOTAL_WORDS", nxt_mw, cur_mw)
        direction = "tightened" if changes else "unchanged"
        why = f"rolling 5-upload like/view {rolling_like_ratio:.2%} < target {target_like_ratio:.2%}"
        if not changes:
            why += " (thresholds already at safety floors)"

    if changes and not dry_run:
        atomic_write_text(quality_gate_path, updated)

    return {
        "tightened": direction == "tightened",
        "loosened": direction == "loosened",
        "direction": direction,
        "reason": why,
        "changes": changes,
    }


def tighten_quality_gate_if_needed(quality_gate_path, weighted_like_ratio, total_public_views, target_like_ratio=0.025, dry_run=False):
    """Backward-compatible wrapper delegating to bi-directional tune_quality_gate."""
    return tune_quality_gate(
        quality_gate_path,
        weighted_like_ratio,
        total_public_views,
        target_like_ratio=target_like_ratio,
        prev_rolling_ratio=None,
        dry_run=dry_run,
    )


def run_analyst(history_path=DEFAULT_HISTORY, vault_path=DEFAULT_VAULT, quality_gate_path=DEFAULT_QUALITY_GATE, token_path=DEFAULT_TOKEN, target_like_ratio=0.025, dry_run=False):
    if not os.path.exists(history_path):
        raise FileNotFoundError(f"Missing history file: {history_path}")
    if not os.path.exists(vault_path):
        raise FileNotFoundError(f"Missing vault file: {vault_path}")

    hist = json.load(open(history_path, encoding="utf-8"))
    vault = json.load(open(vault_path, encoding="utf-8"))
    entries = hist.get("completed_topics", [])
    video_ids = [e.get("youtube_id") for e in entries if e.get("youtube_id")]

    try:
        ch_info, video_map = fetch_channel_and_videos(video_ids, token_path=token_path)
    except HeadlessAuthError as exc:
        print(f"OAuth re-auth required for YouTube Data API v3: {exc}", file=sys.stderr)
        return None

    ch_stats = ch_info.get("statistics", {})
    ch_title = ch_info.get("snippet", {}).get("title", "Unknown Channel")
    print(f"Channel: {ch_title} | Subscribers: {ch_stats.get('subscriberCount', '?')} | Total Views: {ch_stats.get('viewCount', '?')} | Videos: {ch_stats.get('videoCount', '?')}")

    slug_metrics = {}
    total_public_views = 0
    total_public_likes = 0
    total_public_comments = 0
    public_videos = 0
    scheduled_videos = 0

    print("\nRecent Video Metrics:")
    print("-" * 102)
    print(f"{'Slug':<34} {'ID':<13} {'Privacy':<10} {'Views':>7} {'Likes':>6} {'Like/View':>10}")
    print("-" * 102)

    seen_ids = set()
    ordered_public = []
    for e in entries:
        slug = e.get("slug", "")
        vid = e.get("youtube_id")
        if not vid or vid in seen_ids:
            continue
        seen_ids.add(vid)
        vdata = video_map.get(vid, {})
        st = vdata.get("statistics", {})
        status_obj = vdata.get("status", {})
        privacy = status_obj.get("privacyStatus", e.get("privacy_status", "unknown"))
        views = int(st.get("viewCount", 0))
        likes = int(st.get("likeCount", 0))
        comments = int(st.get("commentCount", 0))
        ratio = (likes / views) if views > 0 else 0.0

        rec = {
            "youtube_id": vid,
            "privacy_status": privacy,
            "views": views,
            "likes": likes,
            "comments": comments,
            "like_to_view_ratio": round(ratio, 4),
        }
        if privacy == "public":
            public_videos += 1
            total_public_views += views
            total_public_likes += likes
            total_public_comments += comments
            ordered_public.append(rec)
        else:
            scheduled_videos += 1

        slug_metrics[slug] = rec
        ratio_str = f"{ratio * 100:.2f}%" if views > 0 else "—"
        print(f"{slug:<34} {vid:<13} {privacy:<10} {views:>7} {likes:>6} {ratio_str:>10}")

    print("-" * 102)
    weighted_ratio = (total_public_likes / total_public_views) if total_public_views > 0 else 0.0
    rolling_sample = ordered_public[-ROLLING_WINDOW_SIZE:]
    rolling_views = sum(r["views"] for r in rolling_sample)
    rolling_likes = sum(r["likes"] for r in rolling_sample)
    rolling_ratio = (rolling_likes / rolling_views) if rolling_views > 0 else weighted_ratio
    prev_rolling_ratio = vault.get("analyst_summary", {}).get("rolling_like_to_view_ratio")

    print(
        f"Public videos: {public_videos} | Scheduled/private: {scheduled_videos} | Public views: {total_public_views} | Public likes: {total_public_likes} | Weighted like/view: {weighted_ratio:.2%}"
    )
    print(
        f"Rolling last {len(rolling_sample)} public upload(s): views={rolling_views} | likes={rolling_likes} | Rolling like/view: {rolling_ratio:.2%}"
    )

    domain_weights = compute_domain_weights(vault.get("topics", []), slug_metrics)
    for topic in vault.get("topics", []):
        m = slug_metrics.get(topic.get("slug"))
        if m:
            topic["engagement_stats"] = m

    vault["domain_weights"] = domain_weights
    vault["analyst_summary"] = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "public_videos": public_videos,
        "scheduled_videos": scheduled_videos,
        "total_public_views": total_public_views,
        "total_public_likes": total_public_likes,
        "total_public_comments": total_public_comments,
        "weighted_like_to_view_ratio": round(weighted_ratio, 4),
        "rolling_window_count": len(rolling_sample),
        "rolling_public_views": rolling_views,
        "rolling_public_likes": rolling_likes,
        "rolling_like_to_view_ratio": round(rolling_ratio, 4),
        "target_like_to_view_ratio": target_like_ratio,
    }

    if not dry_run:
        atomic_write_json(vault_path, vault)
        print(f"Updated domain_weights and per-topic engagement_stats in {vault_path}")
    else:
        print(f"[DRY-RUN] Would update domain_weights in {vault_path}")

    gate_res = tune_quality_gate(
        quality_gate_path,
        rolling_ratio,
        rolling_views,
        target_like_ratio=target_like_ratio,
        prev_rolling_ratio=prev_rolling_ratio,
        dry_run=dry_run,
    )
    print(f"Quality gate check: direction={gate_res['direction']} ({gate_res['reason']})")
    if gate_res["changes"]:
        print("  Changes:", ", ".join(gate_res["changes"]))

    print("\nDomain Weights Summary:")
    for dom, info in sorted(domain_weights.items(), key=lambda kv: kv[1]["weight"], reverse=True):
        r_disp = f"{info['like_to_view_ratio'] * 100:.2f}%" if info["like_to_view_ratio"] is not None else "n/a"
        print(f"  {dom:<32} weight={info['weight']:.3f} | pub={info['public_videos']}/{info['total_videos']} | views={info['views']} | like/view={r_disp}")

    return {"vault_summary": vault["analyst_summary"], "domain_weights": domain_weights, "gate_check": gate_res}


def main():
    ap = argparse.ArgumentParser(description="Analyze YouTube channel/video stats and update vault topic weights & quality gates.")
    ap.add_argument("--dry-run", action="store_true", help="Fetch live stats and preview weight/threshold updates without writing files")
    ap.add_argument("--target-like-ratio", type=float, default=0.025, help="Minimum weighted like/view ratio target before tightening quality_gate.py (default: 0.025)")
    args = ap.parse_args()
    run_analyst(target_like_ratio=args.target_like_ratio, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
