"""Deduplicate, shuffle, and schedule existing & pending Shorts in IST (Asia/Kolkata) via YouTube Data API v3."""
import argparse
import json
import os
import random
import re
import sys
from datetime import datetime, time, timedelta, timezone

CORE_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_ROOT = os.path.dirname(CORE_DIR)
DEFAULT_HISTORY = os.path.join(WORKSPACE_ROOT, "projects", "history.json")
DEFAULT_VAULT = os.path.join(WORKSPACE_ROOT, "projects", "topics_vault.json")
DEFAULT_TOKEN = os.path.join(WORKSPACE_ROOT, "client_secrets", "token.json")
DEFAULT_SLOTS_IST = [(9, 0), (13, 30), (19, 0)]

sys.path.insert(0, CORE_DIR)
from youtube_uploader import (  # noqa: E402
    HeadlessAuthError,
    get_credentials,
    load_metadata,
    resolve_video_path,
)


def get_ist_tz():
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo("Asia/Kolkata")
    except Exception:
        return timezone(timedelta(hours=5, minutes=30), name="IST")


def normalize_title(title):
    cleaned = re.sub(r"#shorts\b", "", title or "", flags=re.IGNORECASE)
    return re.sub(r"[^a-z0-9]+", " ", cleaned.lower()).strip()


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def cross_check_vault(history_items, vault_items):
    hist_by_slug = {e.get("slug"): e for e in history_items if e.get("slug")}
    vault_by_slug = {t.get("slug"): t for t in vault_items if t.get("slug")}
    mismatches = []

    for slug, h in hist_by_slug.items():
        v = vault_by_slug.get(slug)
        if not v:
            mismatches.append(f"history slug '{slug}' missing from topics_vault.json")
            continue
        h_status = h.get("status") or ("uploaded" if h.get("youtube_id") else "pending")
        v_status = v.get("upload_status")
        if h_status != v_status:
            mismatches.append(f"status mismatch for '{slug}': history='{h_status}' vs vault='{v_status}'")

    for slug in vault_by_slug:
        if slug not in hist_by_slug:
            mismatches.append(f"vault slug '{slug}' missing from history.json")

    return mismatches


def deduplicate_entries(entries):
    seen_slugs = set()
    seen_titles = set()
    seen_ids = set()
    unique = []
    skipped = []

    for entry in entries:
        slug = entry.get("slug", "")
        norm_t = normalize_title(entry.get("title", ""))
        yt_id = entry.get("youtube_id")

        reason = None
        if slug and slug in seen_slugs:
            reason = f"duplicate slug '{slug}'"
        elif norm_t and norm_t in seen_titles:
            reason = f"duplicate normalized title '{norm_t}'"
        elif yt_id and yt_id in seen_ids:
            reason = f"duplicate youtube_id '{yt_id}'"

        if reason:
            skipped.append((entry, reason))
            continue

        if slug:
            seen_slugs.add(slug)
        if norm_t:
            seen_titles.add(norm_t)
        if yt_id:
            seen_ids.add(yt_id)
        unique.append(entry)

    return unique, skipped


def generate_ist_slots(count, per_day=3, start_now=None, occupied_utc=None):
    ist = get_ist_tz()
    now_ist = start_now.astimezone(ist) if start_now else datetime.now(ist)
    cutoff = now_ist + timedelta(minutes=5)
    occupied = set(occupied_utc or ())

    daily_times = DEFAULT_SLOTS_IST[:per_day]
    if per_day > len(DEFAULT_SLOTS_IST):
        extra = per_day - len(DEFAULT_SLOTS_IST)
        for idx in range(extra):
            daily_times.append((20 + idx, 30))

    slots = []
    day_offset = 0
    base_date = now_ist.date()
    while len(slots) < count:
        cur_date = base_date + timedelta(days=day_offset)
        for hh, mm in daily_times:
            dt_ist = datetime.combine(cur_date, time(hh, mm), tzinfo=ist)
            dt_utc_str = dt_ist.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if dt_ist > cutoff and dt_utc_str not in occupied:
                slots.append(dt_ist)
                occupied.add(dt_utc_str)
                if len(slots) >= count:
                    break
        day_offset += 1
    return slots


def schedule_video_live(youtube, entry, publish_at_utc, token_path=None):
    from googleapiclient.http import MediaFileUpload

    yt_id = entry.get("youtube_id")
    rel_or_abs = entry.get("path") or os.path.join("projects", entry["slug"])
    proj_dir = rel_or_abs if os.path.isabs(rel_or_abs) else os.path.join(WORKSPACE_ROOT, rel_or_abs)

    if yt_id:
        youtube.videos().update(
            part="status",
            body={
                "id": yt_id,
                "status": {
                    "privacyStatus": "private",
                    "publishAt": publish_at_utc,
                    "selfDeclaredMadeForKids": False,
                },
            },
        ).execute()
        return yt_id

    _, meta = load_metadata(proj_dir)
    video_path = resolve_video_path(proj_dir, meta)
    body = {
        "snippet": {
            "title": meta["title"],
            "description": meta.get("description", ""),
            "tags": meta.get("tags", []),
            "categoryId": str(meta.get("category_id", "28")),
        },
        "status": {
            "privacyStatus": "private",
            "publishAt": publish_at_utc,
            "selfDeclaredMadeForKids": bool(meta.get("made_for_kids", False)),
        },
    }
    media = MediaFileUpload(video_path, chunksize=8 * 1024 * 1024, resumable=True)
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        status, response = req.next_chunk()
        if status:
            print(f"  Upload progress ({entry['slug']}): {int(status.progress() * 100)}%")

    new_id = response["id"]
    entry["youtube_id"] = new_id
    entry["youtube_url"] = f"https://youtu.be/{new_id}"
    entry["uploaded_at"] = datetime.now(timezone.utc).isoformat()
    entry["status"] = "uploaded"

    poster_path = os.path.join(proj_dir, meta.get("poster_file", "poster.jpg"))
    if os.path.exists(poster_path):
        try:
            youtube.thumbnails().set(videoId=new_id, media_body=MediaFileUpload(poster_path)).execute()
            print(f"  Uploaded thumbnail: {poster_path}")
        except Exception as exc:
            print(f"  Thumbnail skipped (verification required): {exc}", file=sys.stderr)

    srt_path = os.path.join(proj_dir, meta.get("subtitles_file", "subtitles_en.srt"))
    if os.path.exists(srt_path):
        try:
            youtube.captions().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": new_id,
                        "language": "en",
                        "name": "English",
                        "isDraft": False,
                    }
                },
                media_body=MediaFileUpload(srt_path, mimetype="application/octet-stream"),
            ).execute()
            print(f"  Uploaded captions: {srt_path}")
        except Exception as exc:
            print(f"  Captions skipped: {exc}", file=sys.stderr)

    return new_id


def run_scheduler(
    history_path=DEFAULT_HISTORY,
    vault_path=DEFAULT_VAULT,
    token_path=DEFAULT_TOKEN,
    client_secret=None,
    per_day=3,
    seed=None,
    dry_run=False,
):
    hist = load_json(history_path, {"completed_topics": []})
    vault = load_json(vault_path, {"topics": []})
    entries = hist.get("completed_topics", [])
    vault_topics = vault.get("topics", [])

    mismatches = cross_check_vault(entries, vault_topics)
    print(f"Loaded {len(entries)} history entries, {len(vault_topics)} vault entries.")
    if mismatches:
        print("Cross-check notes:")
        for m in mismatches:
            print(f"  [WARN] {m}")
    else:
        print("Cross-check: history.json and topics_vault.json slugs/statuses are in sync.")

    unique_entries, skipped = deduplicate_entries(entries)
    if skipped:
        print(f"Skipped {len(skipped)} duplicate entry/entries:")
        for dup, reason in skipped:
            print(f"  [SKIP] {dup.get('slug')} ({dup.get('youtube_id', 'no-id')}): {reason}")
    else:
        print("Deduplication: 0 duplicate entries in history.json.")

    unscheduled = [e for e in unique_entries if not e.get("scheduled_at")]
    if not unscheduled:
        print("All unique entries already have scheduled_at timestamps.")
        return []

    occupied_utc = set()
    for e in unique_entries:
        if e.get("scheduled_utc"):
            occupied_utc.add(e["scheduled_utc"])
        elif e.get("scheduled_at"):
            try:
                occupied_utc.add(datetime.fromisoformat(e["scheduled_at"]).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
            except Exception:
                pass

    rng = random.Random(seed) if seed is not None else random.Random()
    queue = list(unscheduled)
    rng.shuffle(queue)

    slots_ist = generate_ist_slots(len(queue), per_day=per_day, occupied_utc=occupied_utc)
    plan = []
    for entry, dt_ist in zip(queue, slots_ist):
        dt_utc = dt_ist.astimezone(timezone.utc)
        publish_utc = dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
        plan.append({
            "entry": entry,
            "slug": entry["slug"],
            "youtube_id": entry.get("youtube_id"),
            "action": "UPDATE_SCHEDULE" if entry.get("youtube_id") else "UPLOAD_AND_SCHEDULE",
            "scheduled_ist": dt_ist.isoformat(),
            "scheduled_utc": publish_utc,
            "title": entry.get("title", ""),
        })

    print(f"\nProposed IST Schedule ({len(plan)} items, {per_day}/day @ 09:00, 13:30, 19:00 IST, seed={seed}):")
    print("-" * 108)
    print(f"{'#':<3} {'IST Slot':<26} {'UTC publishAt':<22} {'Action':<20} {'ID':<13} {'Slug'}")
    print("-" * 108)
    for idx, item in enumerate(plan, 1):
        yid = item["youtube_id"] or "(pending)"
        print(f"{idx:<3} {item['scheduled_ist']:<26} {item['scheduled_utc']:<22} {item['action']:<20} {yid:<13} {item['slug']}")
    print("-" * 108)

    if dry_run:
        print("\n[DRY-RUN] No YouTube API calls made and no files modified.")
        return plan

    from googleapiclient.discovery import build

    try:
        creds = get_credentials(token_path, client_secret, headless=True)
    except HeadlessAuthError as exc:
        print(f"OAuth re-auth required: run manual login on return ({exc})", file=sys.stderr)
        return []

    youtube = build("youtube", "v3", credentials=creds)
    vault_by_slug = {t.get("slug"): t for t in vault_topics}

    for item in plan:
        entry = item["entry"]
        print(f"Scheduling {item['slug']} -> {item['scheduled_ist']} ({item['scheduled_utc']})...")
        try:
            vid = schedule_video_live(youtube, entry, item["scheduled_utc"], token_path=token_path)
            entry.pop("last_error", None)
            entry["scheduled_at"] = item["scheduled_ist"]
            entry["scheduled_utc"] = item["scheduled_utc"]
            entry["privacy_status"] = "private"
            entry["status"] = "uploaded"
            if item["slug"] in vault_by_slug:
                vault_by_slug[item["slug"]]["upload_status"] = "uploaded"
            save_json(history_path, hist)
            save_json(vault_path, vault)
            print(f"  OK: {vid} scheduled for {item['scheduled_utc']}")
        except Exception as exc:
            err_msg = str(exc)
            entry["last_error"] = "uploadLimitExceeded" if "uploadLimitExceeded" in err_msg else err_msg[:240]
            if not entry.get("youtube_id"):
                entry["status"] = "upload_limit_exceeded" if "uploadLimitExceeded" in err_msg else "retry_needed"
            save_json(history_path, hist)
            print(f"  [ERROR] Failed to schedule {item['slug']}: {exc}", file=sys.stderr)

    return plan


def main():
    ap = argparse.ArgumentParser(description="Deduplicate, shuffle, and schedule Shorts in IST (Asia/Kolkata).")
    ap.add_argument("--dry-run", action="store_true", help="Print proposed IST schedule without calling YouTube API or saving files")
    ap.add_argument("--per-day", type=int, default=3, help="Number of Shorts per day (default: 3 at 09:00, 13:30, 19:00 IST)")
    ap.add_argument("--seed", type=int, default=None, help="Optional RNG seed for reproducible shuffling")
    ap.add_argument("--history", default=DEFAULT_HISTORY, help="Path to projects/history.json")
    ap.add_argument("--vault", default=DEFAULT_VAULT, help="Path to projects/topics_vault.json")
    ap.add_argument("--token", default=DEFAULT_TOKEN, help="Path to cached OAuth token.json")
    ap.add_argument("--client-secrets", default=None, help="Optional client_secret JSON path")
    args = ap.parse_args()

    run_scheduler(
        history_path=args.history,
        vault_path=args.vault,
        token_path=args.token,
        client_secret=args.client_secrets,
        per_day=args.per_day,
        seed=args.seed,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
