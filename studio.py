"""Batch Shorts Studio orchestrator with never-repeat topic vault and hard pre-upload approval gate."""
import argparse
import json
import os
import sys

WORKSPACE = os.path.dirname(os.path.abspath(__file__))
CORE_DIR = os.path.join(WORKSPACE, "core")
PROJECTS_DIR = os.path.join(WORKSPACE, "projects")
sys.path.insert(0, WORKSPACE)
sys.path.insert(0, CORE_DIR)

from auto_produce import run_pipeline, validate_metadata  # noqa: E402
from cleanup import cleanup_project  # noqa: E402
from quality_gate import audit_script_and_scene, enforce_quality  # noqa: E402
from vault import atomic_write_json, check_unique_topic, load_vault, upsert_topic  # noqa: E402
from youtube_uploader import load_metadata, upload_project  # noqa: E402


def discover_batch_candidates(limit, explicit_projects=None, include_staged=False):
    vault_data = load_vault()
    vault_by_slug = {t["slug"]: t for t in vault_data.get("topics", [])}

    if explicit_projects:
        dirs = [os.path.abspath(p) for p in explicit_projects]
        return dirs[:limit] if limit else dirs

    candidates = []
    for name in sorted(os.listdir(PROJECTS_DIR)):
        p = os.path.join(PROJECTS_DIR, name)
        if not os.path.isdir(p):
            continue
        if not (
            os.path.exists(os.path.join(p, "lines.json"))
            and os.path.exists(os.path.join(p, "METADATA.json"))
            and os.path.exists(os.path.join(p, "src", "main.js"))
        ):
            continue

        v = vault_by_slug.get(name)
        if v and v.get("upload_status") == "uploaded":
            continue
        if v and v.get("upload_status") == "awaiting_approval" and not include_staged:
            continue
        mp4_exists = os.path.exists(os.path.join(p, f"{name}.mp4"))
        if mp4_exists and v and not include_staged:
            continue
        candidates.append(p)

    return candidates[:limit]


def stage_project(proj_dir):
    proj_dir = os.path.abspath(proj_dir)
    _, meta = load_metadata(proj_dir)
    slug = meta.get("slug") or os.path.basename(proj_dir)
    core_principle = meta.get("core_principle", "")
    domain = meta.get("domain", "mechanical_engineering")
    hook_angle = meta.get("hook_angle") or meta.get("description", "")

    if not core_principle:
        raise ValueError(f"{slug}: METADATA.json missing 'core_principle' required by topic vault")

    validate_metadata(meta)
    enforce_quality(audit_script_and_scene(proj_dir), "pre-render")

    vault_data = load_vault()
    known_slugs = {t["slug"] for t in vault_data.get("topics", [])}
    check_unique_topic(slug, core_principle, allow_existing_slug=(slug in known_slugs))

    run_pipeline(
        proj_dir,
        skip_render=False,
        upload=False,
        strict_clean=False,
        status_label="awaiting_approval",
        render_sheet=True,
    )

    upsert_topic(
        {
            "slug": slug,
            "title": meta["title"],
            "core_principle": core_principle,
            "domain": domain,
            "hook_angle": hook_angle,
            "tts_voice": meta.get("tts_voice"),
            "visual_aesthetic": meta.get("visual_aesthetic"),
            "narrative_archetype": meta.get("narrative_archetype"),
            "upload_status": "awaiting_approval",
        }
    )

    tl_path = os.path.join(proj_dir, "timeline.json")
    dur = None
    if os.path.exists(tl_path):
        with open(tl_path, encoding="utf-8") as f:
            dur = json.load(f).get("dur")

    mp4_path = os.path.join(proj_dir, f"{slug}.mp4")
    return {
        "slug": slug,
        "duration_sec": dur,
        "title": meta["title"],
        "tags": meta["tags"],
        "core_principle": core_principle,
        "domain": domain,
        "mp4_path": mp4_path,
        "mp4_mb": round(os.path.getsize(mp4_path) / (1024 * 1024), 2),
        "poster_path": os.path.join(proj_dir, "poster.jpg"),
        "srt_path": os.path.join(proj_dir, "subtitles_en.srt"),
        "sheet_path": os.path.join(proj_dir, "out", "sheet_final.jpg"),
        "vault_status": "awaiting_approval",
    }


def print_staged_report(staged):
    print("\n" + "=" * 72)
    print(f"STAGED FOR APPROVAL ({len(staged)} VIDEO(S)) — NO UPLOAD EXECUTED")
    print("=" * 72)
    for item in staged:
        print(f"\n• Slug:           {item['slug']}")
        print(f"  Duration:       {item['duration_sec']}s")
        print(f"  Title ({len(item['title'])} ch): {item['title']}")
        print(f"  Tags ({len(item['tags'])}):      {', '.join(item['tags'])}")
        print(f"  Principle:      {item['core_principle']} ({item['domain']})")
        print(f"  MP4:            {item['mp4_path']} ({item['mp4_mb']} MB)")
        print(f"  Poster / SRT:   {item['poster_path']} | {item['srt_path']}")
        print(f"  Vault Status:   {item['vault_status']}")
    print("\nApproval gate active: awaiting explicit user approval before upload.")


def approve_upload(privacy="unlisted"):
    vault_data = load_vault()
    staged = [t for t in vault_data.get("topics", []) if t.get("upload_status") == "awaiting_approval"]
    if not staged:
        print("No topics currently marked 'awaiting_approval' in projects/topics_vault.json.")
        return

    hist_path = os.path.join(PROJECTS_DIR, "history.json")
    for t in staged:
        slug = t["slug"]
        proj_dir = os.path.join(PROJECTS_DIR, slug)
        print(f"=== Uploading approved Short: {slug} ===")
        try:
            vid = upload_project(proj_dir, privacy=privacy, history_path=hist_path, headless=True)
            if not vid:
                print(f"[WARN] Upload did not return a video ID for {slug}.", file=sys.stderr)
        except Exception as exc:
            err_msg = str(exc)
            is_limit = "uploadLimitExceeded" in err_msg
            print(f"[ERROR] Upload failed for {slug}: {err_msg}", file=sys.stderr)
            try:
                hist = {"completed_topics": []}
                if os.path.exists(hist_path):
                    with open(hist_path, encoding="utf-8") as f:
                        hist = json.load(f)
                topics = hist.setdefault("completed_topics", [])
                entry = next((e for e in topics if e.get("slug") == slug), None)
                if entry is None:
                    entry = {"slug": slug, "path": f"projects/{slug}", "title": t.get("title", slug)}
                    topics.append(entry)
                if not entry.get("youtube_id"):
                    entry["status"] = "upload_limit_exceeded" if is_limit else "retry_needed"
                entry["last_error"] = "uploadLimitExceeded" if is_limit else err_msg[:240]
                atomic_write_json(hist_path, hist)
            except Exception as hist_exc:
                print(f"[WARN] Could not record error to history.json: {hist_exc}", file=sys.stderr)


def prune_uploaded(history_path=None, dry_run=False):
    """Remove bulky .mp4 and .wav files for scheduled/published uploads while retaining sources and posters."""
    hist_path = history_path or os.path.join(PROJECTS_DIR, "history.json")
    if not os.path.exists(hist_path):
        print(f"History file not found: {hist_path}")
        return {"pruned_projects": 0, "files_removed": 0, "bytes_freed": 0}

    with open(hist_path, encoding="utf-8") as f:
        hist = json.load(f)

    seen_dirs = set()
    pruned_projects = 0
    files_removed = 0
    bytes_freed = 0

    for entry in hist.get("completed_topics", []):
        slug = entry.get("slug") or ""
        yt_id = (entry.get("youtube_id") or "").strip()
        privacy = (entry.get("privacy_status") or "").strip().lower()
        status = (entry.get("status") or "").strip().lower()
        if not yt_id or privacy not in ("private", "public") or status != "uploaded":
            continue

        rel_or_abs = entry.get("path") or os.path.join("projects", slug)
        proj_dir = os.path.abspath(rel_or_abs if os.path.isabs(rel_or_abs) else os.path.join(WORKSPACE, rel_or_abs))
        if not os.path.isdir(proj_dir) or proj_dir in seen_dirs:
            continue
        seen_dirs.add(proj_dir)

        proj_bytes = 0
        proj_files = 0
        for root, _, files in os.walk(proj_dir):
            for fname in sorted(files):
                if fname.lower().endswith((".mp4", ".wav")):
                    fp = os.path.join(root, fname)
                    sz = os.path.getsize(fp) if os.path.exists(fp) else 0
                    if dry_run:
                        print(f"  [DRY-RUN] would delete {fp} ({sz / (1024 * 1024):.2f} MB)")
                    else:
                        os.remove(fp)
                    proj_bytes += sz
                    proj_files += 1

        if proj_files:
            pruned_projects += 1
            files_removed += proj_files
            bytes_freed += proj_bytes
            verb = "would free" if dry_run else "freed"
            print(f"[{slug}] pruned {proj_files} .mp4/.wav file(s), {verb} {proj_bytes / (1024 * 1024):.2f} MB (youtube_id={yt_id}, privacy={privacy})")

    verb = "Would free" if dry_run else "Freed"
    print(f"Prune summary: {verb} {bytes_freed / (1024 * 1024):.2f} MB across {pruned_projects} uploaded project(s) ({files_removed} files).")
    return {"pruned_projects": pruned_projects, "files_removed": files_removed, "bytes_freed": bytes_freed}


def main():
    ap = argparse.ArgumentParser(description="Produce a batch of unique 3D Shorts and stop at pre-upload approval gate.")
    ap.add_argument("--batch", type=int, default=3, help="Number of unique unrendered Shorts to produce")
    ap.add_argument("--projects", nargs="+", help="Explicit project directories to stage")
    ap.add_argument("--include-staged", action="store_true", help="Allow re-running projects already marked awaiting_approval")
    ap.add_argument("--approve-upload", action="store_true", help="Upload awaiting_approval Shorts (ONLY run after explicit human approval)")
    ap.add_argument("--prune-uploaded", action="store_true", help="Delete .mp4 and .wav files for scheduled/published uploads cleanly")
    ap.add_argument("--dry-run", action="store_true", help="Preview deletions without removing files when used with --prune-uploaded")
    ap.add_argument("--privacy", choices=["public", "unlisted", "private"], default="unlisted")
    args = ap.parse_args()

    if args.prune_uploaded:
        prune_uploaded(dry_run=args.dry_run)
        return

    if args.approve_upload:
        approve_upload(privacy=args.privacy)
        return

    targets = discover_batch_candidates(args.batch, explicit_projects=args.projects, include_staged=args.include_staged)
    if not targets:
        print("No queued un-uploaded projects found to produce.")
        return

    staged = []
    for proj_dir in targets:
        print(f"\n>>> Staging batch Short: {proj_dir}")
        staged.append(stage_project(proj_dir))

    leftover = 0
    for proj_dir in targets:
        leftover += cleanup_project(proj_dir)
    print(f"\nBatch cleanup check freed {leftover / (1024 * 1024):.2f} MB additional bytes.")
    print_staged_report(staged)


if __name__ == "__main__":
    main()
