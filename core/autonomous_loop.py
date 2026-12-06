"""Unified Autonomous Engine supporting daily optimization/sync and weekly competitor-driven batch production."""
import argparse
import json
import os
import subprocess
import sys

CORE_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(CORE_DIR)
LIB = os.environ.get("LIB", r"C:\Users\dhina\lemo-opuscar")
VENV_PY = os.path.join(LIB, ".venv", "Scripts", "python.exe")

sys.path.insert(0, WORKSPACE)
sys.path.insert(0, CORE_DIR)

from competitor_radar import run_radar  # noqa: E402
from daily_analyst import run_analyst  # noqa: E402
from schedule_existing import DEFAULT_HISTORY, DEFAULT_VAULT, generate_ist_slots, load_json, run_scheduler  # noqa: E402
from studio import approve_upload, discover_batch_candidates, prune_uploaded, stage_project  # noqa: E402
from vault import score_topic_demand  # noqa: E402
from youtube_uploader import load_metadata  # noqa: E402


def _git_run(args):
    return subprocess.run(["git", *args], cwd=WORKSPACE, capture_output=True, text=True, encoding="utf-8", errors="replace")


def sync_git(commit_message="chore: auto-sync daily stats", dry_run=False):
    """Stage code & metadata vaults, commit changes if any, and push to origin when configured."""
    if not os.path.exists(os.path.join(WORKSPACE, ".git")):
        print("[GIT] No .git repository found; skipping git sync.")
        return {"committed": False, "pushed": False, "reason": "not a git repository"}

    if dry_run:
        st = _git_run(["status", "--short"]).stdout.strip()
        print("[GIT DRY-RUN] Working tree changes:\n" + (st or "  (clean)"))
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
        print(f"[GIT] Committed {commit_sha}: {commit_message}")
    else:
        commit_sha = _git_run(["rev-parse", "--short", "HEAD"]).stdout.strip()
        print(f"[GIT] Working tree clean at {commit_sha}; nothing new to commit.")

    rem = _git_run(["remote"]).stdout.splitlines()
    pushed = False
    if "origin" in rem:
        p_res = _git_run(["push"])
        if p_res.returncode != 0:
            print(f"[GIT WARN] git push failed cleanly: {(p_res.stderr or p_res.stdout).strip()}", file=sys.stderr)
        else:
            pushed = True
            print("[GIT] Pushed to origin cleanly.")
    else:
        print("[GIT] No remote 'origin' configured yet; local commit preserved (skipped git push).")

    return {"committed": committed, "pushed": pushed, "commit_sha": commit_sha}


def run_daily_mode(dry_run=False):
    print("=== AUTONOMOUS LOOP: DAILY MODE ===")
    analyst_res = run_analyst(dry_run=dry_run)
    prune_res = prune_uploaded(dry_run=dry_run)
    git_res = sync_git(commit_message="chore: auto-sync daily stats", dry_run=dry_run)
    return {"analyst": analyst_res, "prune": prune_res, "git": git_res}


def run_weekly_batch_mode(count=21, per_day=3, privacy="unlisted", dry_run=False):
    print(f"=== AUTONOMOUS LOOP: WEEKLY BATCH MODE (count={count}, per_day={per_day}) ===")
    radar_res = run_radar(dry_run=dry_run)

    hist = load_json(DEFAULT_HISTORY, {"completed_topics": []})
    entries = hist.get("completed_topics", [])
    occupied = {e["scheduled_utc"] for e in entries if e.get("scheduled_utc")}
    open_slots = generate_ist_slots(count, per_day=per_day, occupied_utc=occupied)

    # Filter open slots falling inside the next 7 days
    limit_cutoff = open_slots[0].replace(hour=23, minute=59) if open_slots else None
    if limit_cutoff is not None:
        from datetime import timedelta
        horizon = open_slots[0] + timedelta(days=7)
        open_slots = [s for s in open_slots if s <= horizon]

    needed = len(open_slots)
    print(f"Open IST slots in next 7 days: {needed} (requested cap: {count})")

    raw_candidates = discover_batch_candidates(needed or count)
    scored = []
    for pdir in raw_candidates:
        try:
            _, meta = load_metadata(pdir)
            ds = score_topic_demand(
                meta.get("title", "") + " " + meta.get("hook_angle", ""),
                tags=meta.get("tags", []),
                domain=meta.get("domain", ""),
            )
        except Exception:
            ds = {"demand_score": 0.0}
        scored.append((ds["demand_score"], pdir))

    scored.sort(key=lambda x: x[0], reverse=True)
    queued_dirs = [p for _, p in scored[:needed]] if needed else []
    print(f"Queued un-uploaded candidate folders matching open slots: {len(queued_dirs)}")

    if dry_run:
        for score_val, pdir in scored:
            print(f"  [DRY-RUN CANDIDATE] demand_score={score_val:.4f} | {pdir}")
        return {"radar": bool(radar_res), "open_slots": needed, "queued": len(queued_dirs), "dry_run": True}

    staged = []
    for pdir in queued_dirs:
        print(f"\n>>> Producing queued Short: {pdir}")
        staged.append(stage_project(pdir))

    vault_topics = load_json(DEFAULT_VAULT, {"topics": []}).get("topics", [])
    awaiting = [t for t in vault_topics if t.get("upload_status") == "awaiting_approval"]
    if awaiting:
        approve_upload(privacy=privacy)

    schedule_plan = run_scheduler(per_day=per_day, dry_run=False)
    prune_res = prune_uploaded(dry_run=False)
    git_res = sync_git(commit_message="chore: auto-sync weekly batch", dry_run=False)
    return {
        "radar": bool(radar_res),
        "open_slots": needed,
        "staged": len(staged),
        "scheduled": len(schedule_plan or []),
        "prune": prune_res,
        "git": git_res,
    }


def main():
    ap = argparse.ArgumentParser(description="Dinomations Unified Autonomous Engine (daily & weekly-batch modes).")
    ap.add_argument("--mode", choices=["daily", "weekly-batch"], required=True, help="Autonomous execution mode")
    ap.add_argument("--count", type=int, default=21, help="Target 7-day slot capacity for weekly-batch (default: 21)")
    ap.add_argument("--per-day", type=int, default=3, help="Daily release slots at 09:00, 13:30, 19:00 IST (default: 3)")
    ap.add_argument("--privacy", choices=["public", "unlisted", "private"], default="unlisted")
    ap.add_argument("--dry-run", action="store_true", help="Preview actions cleanly without mutating files, uploading, or committing")
    args = ap.parse_args()

    if args.mode == "daily":
        run_daily_mode(dry_run=args.dry_run)
    else:
        run_weekly_batch_mode(count=args.count, per_day=args.per_day, privacy=args.privacy, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
