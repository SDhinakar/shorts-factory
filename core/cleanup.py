"""Post-mux disk cleanup retaining essential deliverables while purging bulky render frames & stems."""
import argparse
import glob
import os
import shutil

ESSENTIAL_BASE = {"poster.jpg", "subtitles_en.srt", "METADATA.json", "production.json"}


def dir_bytes(path):
    if not os.path.exists(path):
        return 0
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            fp = os.path.join(root, f)
            if os.path.exists(fp):
                total += os.path.getsize(fp)
    return total


def verify_deliverables(project_dir):
    slug = os.path.basename(os.path.abspath(project_dir))
    mp4 = os.path.join(project_dir, f"{slug}.mp4")
    if not os.path.exists(mp4) or os.path.getsize(mp4) < 100_000:
        raise RuntimeError(
            f"Safety abort: valid final MP4 not found at {mp4}. Skipping cleanup so no work is lost."
        )
    missing = []
    if not os.path.exists(os.path.join(project_dir, "poster.jpg")):
        missing.append("poster.jpg")
    if not os.path.exists(os.path.join(project_dir, "subtitles_en.srt")):
        missing.append("subtitles_en.srt")
    if not any(os.path.exists(os.path.join(project_dir, m)) for m in ("METADATA.json", "production.json")):
        missing.append("METADATA.json")
    if missing:
        print(f"[WARN] Missing companion file(s) in {slug}: {', '.join(missing)}")
    return mp4


def remove_path(path, dry_run=False):
    if not os.path.exists(path):
        return 0
    sz = dir_bytes(path)
    if dry_run:
        print(f"  [DRY-RUN] would delete {path} ({sz / (1024 * 1024):.2f} MB)")
    else:
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
        else:
            os.remove(path)
    return sz


def cleanup_project(project_dir, dry_run=False, strict=False):
    project_dir = os.path.abspath(project_dir)
    verify_deliverables(project_dir)
    slug = os.path.basename(project_dir)
    reclaimed = 0

    if strict:
        # Strict mode: keep strictly final <slug>.mp4, poster.jpg, subtitles_en.srt, METADATA.json/production.json
        keep = ESSENTIAL_BASE | {f"{slug}.mp4"}
        for item in os.listdir(project_dir):
            if item in keep:
                continue
            reclaimed += remove_path(os.path.join(project_dir, item), dry_run=dry_run)
        print(f"[{slug}] strict cleanup {'would free' if dry_run else 'freed'} {reclaimed / (1024 * 1024):.2f} MB")
        return reclaimed

    # Safe post-mux cleanup: delete raw frames, intermediate video/wav stems, preview stills & caches; keep deliverables + sheet_final.jpg + voices/ + sources
    dir_targets = [
        os.path.join(project_dir, "out", "frames"),
        os.path.join(project_dir, "frames"),
        os.path.join(project_dir, ".cache"),
    ]
    dir_targets.extend(glob.glob(os.path.join(project_dir, "out", "sheet*_frames")))
    dir_targets.extend(glob.glob(os.path.join(project_dir, "chromium-*")))
    dir_targets.extend(glob.glob(os.path.join(project_dir, "Crashpad")))

    file_targets = []
    file_targets.extend(glob.glob(os.path.join(project_dir, "out", "*.png")))
    file_targets.extend(glob.glob(os.path.join(project_dir, "out", "*.wav")))
    file_targets.extend(glob.glob(os.path.join(project_dir, "out", "*.mp4")))
    file_targets.extend(glob.glob(os.path.join(project_dir, "audio", "*.mp3")))
    file_targets.extend(glob.glob(os.path.join(project_dir, "audio", "*.wav")))
    for tmp in ("temp_mux.mp4", "temp_audio.wav"):
        file_targets.append(os.path.join(project_dir, tmp))

    # Clean preview stills once sheet_final.jpg exists (keep sheet_final.jpg, purge earlier redundant sheets)
    sheet_final = os.path.join(project_dir, "out", "sheet_final.jpg")
    if os.path.exists(sheet_final):
        dir_targets.append(os.path.join(project_dir, "stills"))
        for old_sheet in ("sheet.jpg", "sheet_shorts.jpg"):
            p = os.path.join(project_dir, "out", old_sheet)
            if os.path.exists(p):
                file_targets.append(p)
    else:
        for pat in ("preview*.jpg", "p_*.jpg", "p2_*.jpg", "v*.jpg", "char_*.jpg", "styleframe_*.jpg"):
            file_targets.extend(glob.glob(os.path.join(project_dir, "stills", pat)))

    seen = set()
    for d in dir_targets:
        if d not in seen and os.path.exists(d):
            seen.add(d)
            reclaimed += remove_path(d, dry_run=dry_run)
    for f in file_targets:
        if f not in seen and os.path.exists(f):
            seen.add(f)
            reclaimed += remove_path(f, dry_run=dry_run)

    # Remove audio/ if now empty
    audio_dir = os.path.join(project_dir, "audio")
    if os.path.isdir(audio_dir) and not os.listdir(audio_dir):
        if not dry_run:
            os.rmdir(audio_dir)

    print(f"[{slug}] post-mux cleanup {'would free' if dry_run else 'freed'} {reclaimed / (1024 * 1024):.2f} MB")
    return reclaimed


def main():
    ap = argparse.ArgumentParser(description="Clean intermediate render frames, audio stems, and temp stills post-mux.")
    ap.add_argument("target", help="Project folder path (or workspace root with --all)")
    ap.add_argument("--all", action="store_true", help="Clean all finished projects under target & target/projects")
    ap.add_argument("--strict", action="store_true", help="Retain strictly <slug>.mp4, poster.jpg, subtitles_en.srt, METADATA.json")
    ap.add_argument("--dry-run", action="store_true", help="Report reclaimable sizes without deleting")
    args = ap.parse_args()

    if not args.all:
        cleanup_project(args.target, dry_run=args.dry_run, strict=args.strict)
        return

    root = os.path.abspath(args.target)
    candidates = []
    for base in (root, os.path.join(root, "projects")):
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            p = os.path.join(base, name)
            if os.path.isdir(p) and os.path.exists(os.path.join(p, f"{name}.mp4")):
                candidates.append(p)

    total = 0
    for p in candidates:
        total += cleanup_project(p, dry_run=args.dry_run, strict=args.strict)
    print(f"TOTAL {'would free' if args.dry_run else 'freed'}: {total / (1024 * 1024):.2f} MB across {len(candidates)} projects")


if __name__ == "__main__":
    main()
