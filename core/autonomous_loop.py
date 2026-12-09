"""Unified Autonomous Engine supporting daily metrics/buffer top-up and weekly competitor-driven batch production."""
import argparse
import importlib
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CORE_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(CORE_DIR)
LIB = os.environ.get("LIB", r"C:\Users\dhina\lemo-opuscar")
DEFAULT_TOKEN = os.path.join(WORKSPACE, "client_secrets", "token.json")
LOGS_DIR = os.path.join(WORKSPACE, "logs")
LIVE_LOG_PATH = os.path.join(LOGS_DIR, "live_loop.log")


def live_log(msg="", file=None):
    """Print status message with flush=True and mirror immediately to logs/live_loop.log."""
    target = file if file is not None else sys.stdout
    print(msg, file=target, flush=True)
    try:
        os.makedirs(LOGS_DIR, exist_ok=True)
        ts = datetime.now(get_ist_tz()).strftime("%Y-%m-%d %H:%M:%S IST")
        lines = str(msg).splitlines() or [""]
        with open(LIVE_LOG_PATH, "a", encoding="utf-8") as lf:
            for ln in lines:
                lf.write(f"[{ts}] {ln}\n")
            lf.flush()
    except Exception:
        pass

sys.path.insert(0, WORKSPACE)
sys.path.insert(0, CORE_DIR)

from competitor_radar import run_radar  # noqa: E402
from daily_analyst import run_analyst  # noqa: E402
from schedule_existing import (  # noqa: E402
    DEFAULT_HISTORY,
    DEFAULT_VAULT,
    generate_ist_slots,
    get_ist_tz,
    load_json,
    save_json,
    schedule_video_live,
)
from studio import discover_batch_candidates, prune_uploaded, stage_project  # noqa: E402
from topic_factory import _pick_next_topics, generate_and_stage_topic  # noqa: E402
from vault import score_topic_demand  # noqa: E402
from youtube_uploader import HeadlessAuthError, get_credentials, load_metadata, upload_project  # noqa: E402


def _git_run(args):
    env = os.environ.copy()
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    return subprocess.run(["git", *args], cwd=WORKSPACE, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")


def sync_git(commit_message="chore: auto-sync daily stats", dry_run=False):
    """Stage code & metadata vaults, commit changes if any, and push to origin when configured."""
    if not os.path.exists(os.path.join(WORKSPACE, ".git")):
        live_log("[GIT] No .git repository found; skipping git sync.")
        return {"committed": False, "pushed": False, "reason": "not a git repository"}

    if dry_run:
        st = _git_run(["status", "--short"]).stdout.strip()
        live_log("[GIT DRY-RUN] Working tree changes:\n" + (st or "  (clean)"))
        return {"committed": False, "pushed": False, "reason": "dry-run"}

    add_res = _git_run(["add", "."])
    if add_res.returncode != 0:
        raise RuntimeError(f"git add failed: {add_res.stderr}")

    diff_chk = _git_run(["diff", "--cached", "--quiet"])
    committed = False
    commit_sha = None
    if diff_chk.returncode != 0:
        c_res = _git_run(["commit", "-m", commit_message])
        if c_res.returncode != 0:
            raise RuntimeError(f"git commit failed: {c_res.stderr or c_res.stdout}")
        committed = True
        commit_sha = _git_run(["rev-parse", "--short", "HEAD"]).stdout.strip()
        live_log(f"[GIT] Committed {commit_sha}: {commit_message}")
    else:
        commit_sha = _git_run(["rev-parse", "--short", "HEAD"]).stdout.strip()
        live_log(f"[GIT] Working tree clean at {commit_sha}; nothing new to commit.")

    rem = _git_run(["remote"]).stdout.splitlines()
    pushed = False
    if "origin" in rem:
        p_res = _git_run(["push"])
        if p_res.returncode != 0:
            live_log(f"[GIT WARN] git push failed cleanly: {(p_res.stderr or p_res.stdout).strip()}", file=sys.stderr)
        else:
            pushed = True
            live_log(f"[GIT] Pushed {commit_sha} to origin/main cleanly.")
    else:
        live_log("[GIT] No remote 'origin' configured yet; local commit preserved (skipped git push).")

    return {"committed": committed, "pushed": pushed, "commit_sha": commit_sha}


def get_live_future_queue(history_path=DEFAULT_HISTORY, token_path=DEFAULT_TOKEN):
    """Verify via YouTube Data API v3 how many scheduled private Shorts are queued in future IST slots."""
    from googleapiclient.discovery import build

    ist = get_ist_tz()
    now_ist = datetime.now(ist)
    hist = load_json(history_path, {"completed_topics": []})
    entries = hist.get("completed_topics", [])
    ids = list(dict.fromkeys(e["youtube_id"] for e in entries if e.get("youtube_id")))

    future_items = []
    occupied_utc = set()

    if ids:
        creds = get_credentials(token_path, None, headless=True)
        youtube = build("youtube", "v3", credentials=creds)
        for i in range(0, len(ids), 50):
            resp = youtube.videos().list(part="status,snippet", id=",".join(ids[i : i + 50])).execute()
            for item in resp.get("items", []):
                vid = item["id"]
                st = item.get("status", {})
                priv = st.get("privacyStatus")
                pub_at = st.get("publishAt")
                if priv == "private" and pub_at:
                    dt_utc = datetime.fromisoformat(pub_at.replace("Z", "+00:00"))
                    dt_ist = dt_utc.astimezone(ist)
                    if dt_ist > now_ist:
                        future_items.append({
                            "youtube_id": vid,
                            "title": item.get("snippet", {}).get("title", ""),
                            "scheduled_ist": dt_ist.isoformat(),
                            "scheduled_utc": dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        })
                        occupied_utc.add(dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ"))

    future_items.sort(key=lambda x: x["scheduled_utc"])
    return now_ist, future_items, occupied_utc


def check_and_replenish_buffer(min_days_ahead=3, per_day=3, privacy="unlisted", dry_run=False):
    """Check upcoming scheduled YouTube queue vs target buffer and autonomously refill any deficit."""
    target_buffer = min_days_ahead * per_day
    try:
        now_ist, future_items, occupied_utc = get_live_future_queue()
    except HeadlessAuthError as exc:
        live_log(f"[BUFFER ERROR] OAuth re-auth required for buffer check: {exc}", file=sys.stderr)
        return {"previous_count": 0, "target_buffer": target_buffer, "deficit": 0, "created": [], "error": str(exc)}

    prev_count = len(future_items)
    deficit = max(0, target_buffer - prev_count)
    live_log(f"[BUFFER CHECK] Future scheduled Shorts: {prev_count} | Target ({min_days_ahead}d * {per_day}/d): {target_buffer} | Deficit: {deficit}")

    if deficit == 0:
        last_slot = future_items[-1]["scheduled_ist"] if future_items else "n/a"
        live_log(f"[BUFFER CHECK] Healthy queue ({prev_count}/{target_buffer}, covered through {last_slot}). No refill needed.")
        return {
            "previous_count": prev_count,
            "target_buffer": target_buffer,
            "deficit": 0,
            "created": [],
            "final_count": prev_count,
            "covered_through": last_slot,
        }

    open_slots = generate_ist_slots(deficit, per_day=per_day, start_now=now_ist, occupied_utc=occupied_utc)
    candidate_specs = _pick_next_topics(max(deficit + 4, deficit))
    picked_specs = candidate_specs[:deficit]
    if len(picked_specs) < deficit:
        live_log(f"[BUFFER WARN] Only {len(picked_specs)} unique topic blueprints available for deficit={deficit}.", file=sys.stderr)

    live_log("Planned refill slots:")
    for spec, dt_ist in zip(picked_specs, open_slots):
        live_log(f"  {dt_ist.isoformat()} <- {spec['slug']} ({spec['core_principle']})")

    if dry_run:
        return {
            "previous_count": prev_count,
            "target_buffer": target_buffer,
            "deficit": deficit,
            "created": [{"slug": s["slug"], "scheduled_ist": dt.isoformat(), "status": "dry_run"} for s, dt in zip(picked_specs, open_slots)],
            "dry_run": True,
        }

    from googleapiclient.discovery import build
    creds = get_credentials(DEFAULT_TOKEN, None, headless=True)
    youtube = build("youtube", "v3", credentials=creds)

    created_results = []
    hist_path = DEFAULT_HISTORY
    vault_path = DEFAULT_VAULT
    total_slots = len(open_slots)
    slot_idx = 0

    for cand_idx, spec in enumerate(candidate_specs, start=1):
        if slot_idx >= total_slots:
            break
        dt_ist = open_slots[slot_idx]
        slug = spec["slug"]
        dt_utc_str = dt_ist.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ist_str = dt_ist.isoformat()
        live_log(f"\n>>> [{slot_idx + 1}/{total_slots}] Start [{slug}] (cand {cand_idx}) -> target IST slot {ist_str}")

        rec = {
            "slug": slug,
            "title": spec["title"],
            "duration_sec": None,
            "scheduled_ist": ist_str,
            "scheduled_utc": dt_utc_str,
            "youtube_id": None,
            "youtube_url": None,
            "status": "staged_only",
            "error": None,
        }
        try:
            proj_dir = generate_and_stage_topic(spec, dry_run=False)
            stage_info = stage_project(proj_dir)
            rec["title"] = stage_info["title"]
            rec["duration_sec"] = stage_info["duration_sec"]
            live_log(f"[{slug}] Render complete ({stage_info['duration_sec']}s, {stage_info['mp4_mb']} MB), audio mixed (-14 LUFS target) & SRT staged.")
        except Exception as exc:
            rec["status"] = "staging_failed"
            rec["error"] = str(exc)[:220]
            live_log(f"[BUFFER WARN] Staging failed for {slug}: {rec['error']}", file=sys.stderr)
            created_results.append(rec)
            continue

        try:
            vid = upload_project(proj_dir, privacy=privacy, history_path=hist_path, headless=True)
            if vid:
                live_log(f"[{slug}] Uploaded unlisted youtube_id={vid} (https://youtu.be/{vid}); setting IST schedule {ist_str}...")
                schedule_video_live(youtube, {"slug": slug, "youtube_id": vid, "path": f"projects/{slug}"}, dt_utc_str)
                hist = load_json(hist_path, {"completed_topics": []})
                for entry in hist.get("completed_topics", []):
                    if entry.get("slug") == slug:
                        entry.pop("last_error", None)
                        entry["scheduled_at"] = ist_str
                        entry["scheduled_utc"] = dt_utc_str
                        entry["privacy_status"] = "private"
                        entry["status"] = "uploaded"
                save_json(hist_path, hist)

                vault = load_json(vault_path, {"topics": []})
                for t in vault.get("topics", []):
                    if t.get("slug") == slug:
                        t["upload_status"] = "uploaded"
                save_json(vault_path, vault)

                rec["youtube_id"] = vid
                rec["youtube_url"] = f"https://youtu.be/{vid}"
                rec["status"] = "scheduled"
                slot_idx += 1
                live_log(f"[{slug}] Scheduled cleanly: id={vid} -> {ist_str}")
        except Exception as exc:
            err_msg = str(exc)
            is_limit = "uploadLimitExceeded" in err_msg
            rec["status"] = "upload_limit_exceeded" if is_limit else "upload_failed"
            rec["error"] = "uploadLimitExceeded" if is_limit else err_msg[:220]
            hist = load_json(hist_path, {"completed_topics": []})
            for entry in hist.get("completed_topics", []):
                if entry.get("slug") == slug:
                    entry["last_error"] = rec["error"]
                    if not entry.get("youtube_id"):
                        entry["status"] = rec["status"]
            save_json(hist_path, hist)
            live_log(f"[BUFFER WARN] Could not upload/schedule {slug}: {rec['error']}", file=sys.stderr)
            if is_limit:
                created_results.append(rec)
                break

        created_results.append(rec)

    prune_res = prune_uploaded(dry_run=False)
    freed_mb = prune_res.get("bytes_freed", 0) / (1024 * 1024)
    live_log(f"[PRUNE] Freed {freed_mb:.2f} MB across {prune_res.get('pruned_projects', 0)} uploaded project(s) ({prune_res.get('files_removed', 0)} .mp4/.wav files removed).")
    _, final_future, _ = get_live_future_queue()
    final_count = len(final_future)
    days_buffered = round(final_count / float(per_day), 2)
    covered_through = final_future[-1]["scheduled_ist"] if final_future else "n/a"

    live_log("\n" + "=" * 78)
    live_log(f"BUFFER SUMMARY: prev={prev_count} | target={target_buffer} | now={final_count} ({days_buffered} days ahead through {covered_through})")
    live_log("=" * 78)
    return {
        "previous_count": prev_count,
        "target_buffer": target_buffer,
        "deficit": deficit,
        "created": created_results,
        "final_count": final_count,
        "days_buffered": days_buffered,
        "covered_through": covered_through,
        "prune": prune_res,
    }


def run_daily_mode(min_days_ahead=3, per_day=3, dry_run=False):
    live_log("=== AUTONOMOUS LOOP: DAILY MODE START ===")
    analyst_res = run_analyst(dry_run=dry_run)
    if not dry_run and analyst_res and analyst_res.get("gate_check", {}).get("changes"):
        import quality_gate as _qg
        import auto_produce as _ap
        import studio as _st
        importlib.reload(_qg)
        importlib.reload(_ap)
        importlib.reload(_st)
        global stage_project, prune_uploaded
        stage_project = _st.stage_project
        prune_uploaded = _st.prune_uploaded
    live_log("[ANALYST] Metrics & quality thresholds refreshed.")
    buffer_res = check_and_replenish_buffer(min_days_ahead=min_days_ahead, per_day=per_day, dry_run=dry_run)
    prune_res = prune_uploaded(dry_run=dry_run)
    freed_mb = prune_res.get("bytes_freed", 0) / (1024 * 1024)
    live_log(f"[PRUNE FINAL] Freed {freed_mb:.2f} MB ({prune_res.get('files_removed', 0)} file(s)).")
    git_res = sync_git(commit_message="chore: auto-sync daily stats", dry_run=dry_run)
    live_log("=== AUTONOMOUS LOOP: DAILY MODE COMPLETE ===")
    return {"analyst": analyst_res, "buffer": buffer_res, "prune": prune_res, "git": git_res}


def run_weekly_batch_mode(count=21, per_day=3, privacy="unlisted", dry_run=False):
    live_log(f"=== AUTONOMOUS LOOP: WEEKLY BATCH MODE START (count={count}, per_day={per_day}) ===")
    radar_res = run_radar(dry_run=dry_run)
    live_log("[RADAR] Competitor trend radar updated.")
    days_ahead = max(1, (count + per_day - 1) // per_day)
    buffer_res = check_and_replenish_buffer(min_days_ahead=days_ahead, per_day=per_day, privacy=privacy, dry_run=dry_run)
    git_res = sync_git(commit_message="chore: auto-sync weekly batch", dry_run=dry_run)
    live_log("=== AUTONOMOUS LOOP: WEEKLY BATCH MODE COMPLETE ===")
    return {"radar": bool(radar_res), "buffer": buffer_res, "git": git_res}


def main():
    ap = argparse.ArgumentParser(description="Dinomations Unified Autonomous Engine (daily & weekly-batch modes).")
    ap.add_argument("--mode", choices=["daily", "weekly-batch"], required=True, help="Autonomous execution mode")
    ap.add_argument("--count", type=int, default=21, help="Target 7-day slot capacity for weekly-batch (default: 21)")
    ap.add_argument("--min-days", type=int, default=3, help="Minimum future days buffer maintained by daily mode (default: 3)")
    ap.add_argument("--per-day", type=int, default=3, help="Daily release slots at 09:00, 13:30, 19:00 IST (default: 3)")
    ap.add_argument("--privacy", choices=["public", "unlisted", "private"], default="unlisted")
    ap.add_argument("--dry-run", action="store_true", help="Preview actions cleanly without mutating files, uploading, or committing")
    args = ap.parse_args()

    if args.mode == "daily":
        run_daily_mode(min_days_ahead=args.min_days, per_day=args.per_day, dry_run=args.dry_run)
    else:
        run_weekly_batch_mode(count=args.count, per_day=args.per_day, privacy=args.privacy, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
