"""Autonomous Short runner: TTS -> ASR gate -> Karaoke -> Stills/Readcheck -> Render -> Mux -> Blackdetect -> Cleanup -> Optional YouTube Upload."""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

WORKSPACE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get("LIB", r"C:\Users\dhina\lemo-opuscar")
VENV_PY = os.path.join(LIB, ".venv", "Scripts", "python.exe")
CORE_DIR = os.path.join(WORKSPACE, "core")
DEFAULT_HISTORY = os.path.join(WORKSPACE, "projects", "history.json")
sys.path.insert(0, CORE_DIR)

from cleanup import cleanup_project, remove_path  # noqa: E402
from quality_gate import audit_script_and_scene, audit_timeline_pacing, check_active_motion_at_zero, enforce_quality  # noqa: E402
from youtube_uploader import load_metadata, upload_project  # noqa: E402


def find_ffmpeg_dir():
    winget = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet")
    hits = glob.glob(os.path.join(winget, "**", "ffmpeg.exe"), recursive=True)
    return os.path.dirname(hits[0]) if hits else None


def find_git_bash():
    git_exe = shutil.which("git.exe") or shutil.which("git")
    if git_exe:
        cand = os.path.join(os.path.dirname(os.path.dirname(git_exe)), "bin", "bash.exe")
        if os.path.exists(cand):
            return cand
    return r"C:\Program Files\Git\bin\bash.exe"


def run_step(cmd, cwd=LIB, env=None):
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


def get_poster_time(proj):
    try:
        _, meta = load_metadata(proj)
        if "poster_time" in meta and meta["poster_time"] is not None:
            return str(meta["poster_time"])
    except FileNotFoundError:
        pass
    return "12.0"


def cleanup_frames_fallback(proj):
    for d in (
        os.path.join(proj, "out", "frames"),
        os.path.join(proj, "frames"),
        *glob.glob(os.path.join(proj, "out", "sheet*_frames")),
        *glob.glob(os.path.join(proj, "chromium-*")),
        *glob.glob(os.path.join(proj, "Crashpad")),
    ):
        remove_path(d)
    for f in glob.glob(os.path.join(proj, "out", "*.png")):
        remove_path(f)


def validate_metadata(meta):
    title = meta.get("title", "")
    tags = meta.get("tags", [])
    desc = meta.get("description", "")
    errors = []
    if not title or len(title) >= 70:
        errors.append(f"title must be 1..69 chars (got {len(title)})")
    if not any(ord(ch) > 127 for ch in title):
        errors.append("title must include 1-2 relevant emojis")
    if not (8 <= len(tags) <= 12):
        errors.append(f"tags must have 8-12 items (got {len(tags)})")
    if "#" not in desc:
        errors.append("description must include hashtags")
    if errors:
        raise ValueError("Metadata validation failed: " + "; ".join(errors))


def record_ready_history(proj, history_path=DEFAULT_HISTORY, status_label="ready_for_upload"):
    os.makedirs(os.path.dirname(history_path), exist_ok=True)
    if os.path.exists(history_path):
        with open(history_path, encoding="utf-8") as f:
            hist = json.load(f)
    else:
        hist = {"completed_topics": []}

    slug = os.path.basename(os.path.abspath(proj))
    title = slug
    try:
        _, meta = load_metadata(proj)
        slug = meta.get("slug") or slug
        title = meta.get("title") or title
    except FileNotFoundError:
        pass

    dur_sec = None
    tl_path = os.path.join(proj, "timeline.json")
    if os.path.exists(tl_path):
        try:
            with open(tl_path, encoding="utf-8") as f:
                tl = json.load(f)
            if isinstance(tl, dict) and tl.get("duration_sec"):
                dur_sec = round(float(tl["duration_sec"]), 2)
        except Exception:
            pass
    if dur_sec is None:
        dur_path = os.path.join(proj, "voices", "dur.json")
        if os.path.exists(dur_path):
            try:
                with open(dur_path, encoding="utf-8") as f:
                    durs = json.load(f)
                if isinstance(durs, dict):
                    dur_sec = round(sum(float(v) for v in durs.values()), 2)
            except Exception:
                pass

    rel_path = os.path.relpath(os.path.abspath(proj), WORKSPACE).replace("\\", "/")
    topics = hist.setdefault("completed_topics", [])
    matched = False
    for entry in topics:
        if entry.get("slug") == slug or entry.get("path") == rel_path:
            entry["path"] = rel_path
            entry["title"] = title
            if dur_sec is not None:
                entry["duration_sec"] = dur_sec
            if not entry.get("youtube_id"):
                entry["status"] = status_label
            matched = True
            break
    if not matched:
        item = {
            "slug": slug,
            "path": rel_path,
            "title": title,
            "status": status_label,
        }
        if dur_sec is not None:
            item["duration_sec"] = dur_sec
        topics.append(item)

    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=2)
    print(f"Logged {status_label} to {history_path}")


def run_pipeline(project_dir, skip_render=False, upload=False, privacy=None, strict_clean=False, status_label="ready_for_upload", render_sheet=False):
    proj = os.path.abspath(project_dir)
    slug = os.path.basename(proj)
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    ff_dir = find_ffmpeg_dir()
    if ff_dir:
        env["PATH"] = ff_dir + os.pathsep + env.get("PATH", "")

    py = VENV_PY if os.path.exists(VENV_PY) else sys.executable
    render_ok = skip_render

    try:
        if not skip_render:
            # 0. Pre-flight Script, Camera Loop & Safe-Zone HUD Gate
            enforce_quality(audit_script_and_scene(proj), "pre-render")

            # 1. Voice + ASR Gate + Word Karaoke + Runtime/Hook Pacing Gate
            run_step([py, os.path.join(proj, "gen_voice_kokoro.py"), os.path.join(proj, "lines.json"), os.path.join(proj, "voices")], cwd=LIB, env=env)
            run_step([py, "core/tts/asr_check.py", os.path.join(proj, "lines.json"), os.path.join(proj, "voices"), "--lang", "en"], cwd=LIB, env=env)
            run_step([py, os.path.join(proj, "gen_karaoke.py")], cwd=LIB, env=env)
            enforce_quality(audit_timeline_pacing(proj), "timeline-pacing")

            # 2. HUD Legibility & Subtitles + Optional 6-still Contact Sheet
            run_step(["node", "core/render/events.mjs", proj, "--size", "1080x1920"], cwd=LIB, env=env)
            run_step(["node", "core/render/readcheck.mjs", proj, "--size", "1080x1920"], cwd=LIB, env=env)
            run_step([py, "core/render/srt.py", os.path.join(proj, "out", "cues.json"), os.path.join(proj, "subtitles_en.srt")], cwd=LIB, env=env)

            if render_sheet:
                tl_path = os.path.join(proj, "timeline.json")
                dur_total = 20.0
                if os.path.exists(tl_path):
                    with open(tl_path, encoding="utf-8") as f:
                        dur_total = float(json.load(f).get("dur", 20.0))
                pts = [0.0, 0.4, round(dur_total * 0.28, 2), round(dur_total * 0.48, 2), round(dur_total * 0.68, 2), round(dur_total * 0.88, 2)]
                stills_dir = os.path.join(proj, "stills")
                os.makedirs(stills_dir, exist_ok=True)
                run_step(["node", "core/render/still.mjs", proj, *[str(t) for t in pts], "--size", "1080x1920", "--out", stills_dir, "--prefix", "p_"], cwd=LIB, env=env)
                check_active_motion_at_zero(os.path.join(stills_dir, "p_0.0.jpg"), os.path.join(stills_dir, "p_0.4.jpg"))
                still_files = [os.path.join(stills_dir, f"p_{t}.jpg") for t in pts]
                run_step([py, "core/render/sheet.py", os.path.join(proj, "out", "sheet_final.jpg"), *still_files, "--cols", "3", "--w", "360"], cwd=LIB, env=env)

            # 3. Full Render (workers=2 safe for 16GB RAM) + Mix + Git Bash -14 LUFS Mux
            out_video = os.path.join(proj, "out", "video.mp4")
            final_mp4 = os.path.join(proj, f"{slug}.mp4")
            run_step(["node", "core/render/video.mjs", proj, "--size", "1080x1920", "--fps", "24", "--workers", "2", "--out", out_video], cwd=LIB, env=env)
            run_step([py, os.path.join(proj, "mix.py")], cwd=LIB, env=env)

            git_bash = find_git_bash()
            drive, rest = os.path.splitdrive(proj)
            proj_unix = f"/{drive[0].lower()}" + rest.replace("\\", "/")
            unix_ff = ""
            if ff_dir:
                fd, fr = os.path.splitdrive(ff_dir)
                unix_ff = f"/{fd[0].lower()}" + fr.replace("\\", "/") + ":"
            mux_cmd = f"export PATH='{unix_ff}'$PATH; cd /c/Users/dhina/lemo-opuscar; sh core/render/mux.sh '{proj_unix}/out/video.mp4' '{proj_unix}/out/mix.wav' '{proj_unix}/{slug}.mp4' 24 1"
            run_step([git_bash, "-lc", mux_cmd], cwd=LIB, env=env)

            # 4. Blackdetect & Poster extraction (read poster_time from METADATA.json, fallback 12.0)
            bd = subprocess.run(["ffmpeg", "-v", "info", "-i", final_mp4, "-vf", "blackdetect=d=0.1:pix_th=0.10", "-an", "-f", "null", "-"], capture_output=True, text=True, env=env)
            if "blackdetect" in bd.stderr:
                raise RuntimeError(f"Blank frames detected in {final_mp4}:\n{bd.stderr}")

            poster_time = get_poster_time(proj)
            run_step(["node", "core/render/still.mjs", proj, poster_time, "--size", "1080x1920", "--out", proj, "--prefix", "poster_"], cwd=LIB, env=env)
            poster_tmp = os.path.join(proj, f"poster_{poster_time}.jpg")
            if not os.path.exists(poster_tmp):
                matches = sorted(glob.glob(os.path.join(proj, "poster_*.jpg")))
                poster_tmp = matches[0] if matches else poster_tmp
            if os.path.exists(poster_tmp):
                os.replace(poster_tmp, os.path.join(proj, "poster.jpg"))

            render_ok = True
    finally:
        # 5. Automated Post-Mux Disk Cleanup on every exit (success or caught failure)
        try:
            cleanup_project(proj, strict=strict_clean)
        except Exception as exc:
            print(f"[CLEANUP FALLBACK] {exc}; purging raw frames only.", file=sys.stderr)
            cleanup_frames_fallback(proj)

    if render_ok:
        record_ready_history(proj, status_label=status_label)

    # 6. Optional Headless YouTube Upload
    if upload:
        try:
            upload_project(proj, privacy=privacy, headless=True)
        except Exception as exc:
            print(f"[WARN] Headless upload failed for {slug}: {exc}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description="End-to-end automated Short production, cleanup, and YouTube upload.")
    ap.add_argument("project_dir", help="Project directory (e.g., projects/roller-coaster-anti-rollback)")
    ap.add_argument("--skip-render", action="store_true", help="Skip render and run cleanup/upload only")
    ap.add_argument("--upload", action="store_true", help="Upload finished Short via core/youtube_uploader.py")
    ap.add_argument("--privacy", choices=["public", "unlisted", "private"], default=None, help="YouTube privacyStatus")
    ap.add_argument("--strict-clean", action="store_true", help="Keep only essential 4 deliverables after render")
    args = ap.parse_args()
    run_pipeline(args.project_dir, skip_render=args.skip_render, upload=args.upload, privacy=args.privacy, strict_clean=args.strict_clean)


if __name__ == "__main__":
    main()
