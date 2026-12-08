"""Automated Long-Form Compilation Generator (for 4,000 watch hours monetization)."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import textwrap
from datetime import datetime, timezone

from PIL import Image, ImageDraw, ImageFont

CORE_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_ROOT = os.path.dirname(CORE_DIR)
PROJECTS_DIR = os.path.join(WORKSPACE_ROOT, "projects")
DEFAULT_OUT_DIR = os.path.join(WORKSPACE_ROOT, "out")

sys.path.insert(0, WORKSPACE_ROOT)
sys.path.insert(0, CORE_DIR)

from auto_produce import find_ffmpeg_dir, run_pipeline  # noqa: E402
from schedule_existing import DEFAULT_HISTORY, DEFAULT_VAULT, load_json  # noqa: E402
from vault import atomic_write_json, atomic_write_text  # noqa: E402


def _ffmpeg_env():
    env = os.environ.copy()
    ff_dir = find_ffmpeg_dir()
    if ff_dir:
        env["PATH"] = ff_dir + os.pathsep + env.get("PATH", "")
    return env


def _probe_duration(video_path, env):
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path,
    ]
    res = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {video_path}: {res.stderr.strip()}")
    return float(res.stdout.strip())


def _format_ts(sec):
    total = max(0, int(round(sec)))
    mins, rem = divmod(total, 60)
    hrs, mins = divmod(mins, 60)
    return f"{hrs}:{mins:02d}:{rem:02d}" if hrs else f"{mins:02d}:{rem:02d}"


def _load_font(size, bold=False):
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\calibrib.ttf"]
        if bold
        else [r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def discover_compilation_candidates(count=8, render_missing=False, slugs=None):
    """Select the last `count` (8-10) scheduled/completed mechanisms from history.json & projects/."""
    hist = load_json(DEFAULT_HISTORY, {"completed_topics": []})
    vault = load_json(DEFAULT_VAULT, {"topics": []})
    vault_by_slug = {t.get("slug"): t for t in vault.get("topics", []) if t.get("slug")}

    entries = []
    seen = set()
    if slugs:
        by_slug = {e.get("slug"): e for e in hist.get("completed_topics", []) if e.get("slug")}
        for s in slugs:
            e = by_slug.get(s) or {"slug": s, "path": f"projects/{s}"}
            entries.append(e)
            seen.add(s)
    else:
        for e in reversed(hist.get("completed_topics", [])):
            slug = e.get("slug")
            if not slug or slug in seen:
                continue
            status = (e.get("status") or "").lower()
            if status in ("uploaded", "awaiting_approval", "ready_for_upload") or e.get("youtube_id"):
                proj_dir = os.path.join(PROJECTS_DIR, slug)
                if os.path.isdir(proj_dir):
                    seen.add(slug)
                    entries.append(e)
        entries.reverse()
        # Also include any rendered standalone project directories not yet in history
        for d in sorted(os.listdir(PROJECTS_DIR)):
            if d in seen:
                continue
            p = os.path.join(PROJECTS_DIR, d)
            if os.path.isdir(p) and os.path.exists(os.path.join(p, f"{d}.mp4")):
                seen.add(d)
                entries.append({"slug": d, "path": f"projects/{d}"})

        if len(entries) > count:
            # Prefer already-rendered MP4s first when render_missing is False, keeping chronological tail
            rendered = [e for e in entries if os.path.exists(os.path.join(PROJECTS_DIR, e["slug"], f"{e['slug']}.mp4"))]
            if not render_missing and len(rendered) >= min(count, 2):
                entries = rendered[-count:]
            else:
                entries = entries[-count:]

    selected = []
    for e in entries:
        slug = e["slug"]
        proj_dir = os.path.join(PROJECTS_DIR, slug)
        mp4_path = os.path.join(proj_dir, f"{slug}.mp4")
        meta_path = os.path.join(proj_dir, "METADATA.json")
        meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
        vinfo = vault_by_slug.get(slug, {})

        if not os.path.exists(mp4_path) and render_missing and os.path.exists(os.path.join(proj_dir, "index.html")):
            print(f"[COMPILE] Rendering missing MP4 for {slug}...")
            run_pipeline(proj_dir, skip_render=False, upload=False, strict_clean=False, status_label=e.get("status", "uploaded"), render_sheet=False)

        if os.path.exists(mp4_path):
            selected.append({
                "slug": slug,
                "proj_dir": proj_dir,
                "mp4_path": mp4_path,
                "title": meta.get("title") or e.get("title") or vinfo.get("title") or slug,
                "core_principle": meta.get("core_principle") or vinfo.get("core_principle") or "mechanical_teardown",
                "domain": meta.get("domain") or vinfo.get("domain") or "mechanical_engineering",
                "hook_angle": meta.get("hook_angle") or vinfo.get("hook_angle") or "",
                "tags": meta.get("tags") or [],
            })
        else:
            print(f"[COMPILE WARN] Skipping {slug} (no local {slug}.mp4; pass --render-missing to rebuild)")

    return selected


def render_schematic_title_card(png_path, chapter_num, total_chapters, item, width=1920, height=1080):
    """Draw a high-contrast technical schematic chapter title card PNG."""
    img = Image.new("RGB", (width, height), (9, 17, 30))
    draw = ImageDraw.Draw(img)

    # Blueprint grid & schematic crosshairs
    grid_col = (20, 44, 72)
    for x in range(0, width, 60):
        draw.line([(x, 0), (x, height)], fill=grid_col, width=1)
    for y in range(0, height, 60):
        draw.line([(0, y), (width, y)], fill=grid_col, width=1)
    draw.rectangle([(48, 48), (width - 48, height - 48)], outline=(56, 189, 248), width=3)
    draw.rectangle([(62, 62), (width - 62, height - 62)], outline=(30, 64, 96), width=1)

    font_mono_sm = _load_font(26, bold=False)
    font_mono_md = _load_font(34, bold=True)
    font_title = _load_font(68, bold=True)
    font_body = _load_font(32, bold=False)

    # Chapter header badge
    badge_txt = f"CHAPTER {chapter_num:02d} / {total_chapters:02d}  ·  TECHNICAL SCHEMATIC"
    draw.rectangle([(108, 130), (880, 198)], fill=(14, 38, 64), outline=(56, 189, 248), width=2)
    draw.text((132, 146), badge_txt, fill=(56, 189, 248), font=font_mono_md)

    # Clean title (strip trailing emojis if font lacks glyph coverage)
    raw_title = item["title"]
    clean_title = "".join(ch for ch in raw_title if ord(ch) < 0x2600).strip() or item["slug"]
    y_cur = 280
    for line in textwrap.wrap(clean_title, width=36)[:3]:
        draw.text((108, y_cur), line, fill=(241, 239, 233), font=font_title)
        y_cur += 88

    # Core principle & engineering summary
    draw.line([(108, y_cur + 24), (width - 108, y_cur + 24)], fill=(255, 107, 61), width=3)
    principle_str = f"PRINCIPLE: {item['core_principle'].upper()}   |   DOMAIN: {item['domain'].upper()}"
    draw.text((108, y_cur + 52), principle_str[:92], fill=(246, 190, 69), font=font_mono_sm)

    if item.get("hook_angle"):
        y_body = y_cur + 116
        for bline in textwrap.wrap(item["hook_angle"], width=74)[:3]:
            draw.text((108, y_body), bline, fill=(195, 212, 232), font=font_body)
            y_body += 46

    draw.text((108, height - 120), "DINOMATIONS · EXPLODED 3D ENGINEERING ARCHIVE", fill=(125, 211, 252), font=font_mono_sm)
    img.save(png_path, "PNG")
    return png_path


def _build_side_backdrop(png_path, item, width=1920, height=1080):
    """Render clean 16:9 dark schematic frame for centered 9:16 mechanism playback."""
    img = Image.new("RGB", (width, height), (8, 12, 20))
    draw = ImageDraw.Draw(img)
    for x in range(0, width, 60):
        draw.line([(x, 0), (x, height)], fill=(15, 28, 46), width=1)
    for y in range(0, height, 60):
        draw.line([(0, y), (width, y)], fill=(15, 28, 46), width=1)
    draw.rectangle([(40, 40), (width - 40, height - 40)], outline=(30, 58, 95), width=2)
    font_sm = _load_font(22, bold=False)
    draw.text((64, 72), "MECHANISM MODULE", fill=(56, 189, 248), font=font_sm)
    draw.text((64, 108), item["slug"].upper()[:28], fill=(241, 239, 233), font=font_sm)
    draw.text((64, height - 108), item["core_principle"].upper()[:34], fill=(246, 190, 69), font=font_sm)
    img.save(png_path, "PNG")
    return png_path


def compile_longform(count=8, render_missing=False, slugs=None, orientation="landscape", out_path=None, card_sec=2.5):
    """Compile recent Shorts with 2.5s schematic title cards and generate chaptered YouTube metadata."""
    env = _ffmpeg_env()
    items = discover_compilation_candidates(count=count, render_missing=render_missing, slugs=slugs)
    if not items:
        raise RuntimeError("No rendered .mp4 chapters found in projects/. Pass --render-missing or render mechanisms first.")

    os.makedirs(DEFAULT_OUT_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    final_mp4 = os.path.abspath(out_path or os.path.join(DEFAULT_OUT_DIR, f"compilation_{stamp}.mp4"))
    base_no_ext = os.path.splitext(final_mp4)[0]

    width, height = (1920, 1080) if orientation == "landscape" else (1080, 1920)
    concat_entries = []
    chapters = []
    t_cursor = 0.0
    all_tags = []
    seen_tags = set()

    with tempfile.TemporaryDirectory(prefix="compile_longform_") as tmp:
        for idx, item in enumerate(items, start=1):
            card_png = os.path.join(tmp, f"card_{idx:02d}.png")
            card_mp4 = os.path.join(tmp, f"seg_{idx:02d}_card.mp4")
            chap_mp4 = os.path.join(tmp, f"seg_{idx:02d}_body.mp4")

            render_schematic_title_card(card_png, idx, len(items), item, width=width, height=height)
            subprocess.run([
                "ffmpeg", "-y", "-v", "error",
                "-loop", "1", "-t", f"{card_sec:.2f}", "-i", card_png,
                "-f", "lavfi", "-t", f"{card_sec:.2f}", "-i", "anullsrc=r=48000:cl=stereo",
                "-r", "24", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-shortest", card_mp4,
            ], env=env, check=True)

            if orientation == "landscape":
                bg_png = os.path.join(tmp, f"bg_{idx:02d}.png")
                _build_side_backdrop(bg_png, item, width=width, height=height)
                vf = "[1:v]scale=-2:1080:flags=lanczos[fg];[0:v][fg]overlay=(W-w)/2:0,fps=24,format=yuv420p"
                subprocess.run([
                    "ffmpeg", "-y", "-v", "error",
                    "-loop", "1", "-i", bg_png,
                    "-i", item["mp4_path"],
                    "-filter_complex", vf,
                    "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    "-shortest", chap_mp4,
                ], env=env, check=True)
            else:
                subprocess.run([
                    "ffmpeg", "-y", "-v", "error",
                    "-i", item["mp4_path"],
                    "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,fps=24,format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    chap_mp4,
                ], env=env, check=True)

            card_dur = _probe_duration(card_mp4, env)
            body_dur = _probe_duration(chap_mp4, env)
            clean_title = "".join(ch for ch in item["title"] if ord(ch) < 0x2600).strip() or item["slug"]
            chapters.append({
                "chapter": idx,
                "slug": item["slug"],
                "title": clean_title,
                "core_principle": item["core_principle"],
                "start_sec": round(t_cursor, 2),
                "timestamp": _format_ts(t_cursor),
                "duration_sec": round(card_dur + body_dur, 2),
            })
            t_cursor += card_dur + body_dur
            concat_entries.extend([card_mp4, chap_mp4])

            for tag in item.get("tags", []):
                norm = tag.strip().lstrip("#")
                if norm and norm.lower() not in seen_tags and norm.lower() != "shorts":
                    seen_tags.add(norm.lower())
                    all_tags.append(norm)

        list_path = os.path.join(tmp, "concat.txt")
        with open(list_path, "w", encoding="utf-8") as cf:
            for seg_path in concat_entries:
                escaped = seg_path.replace("\\", "/").replace("'", "'\\''")
                cf.write(f"file '{escaped}'\n")

        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", list_path,
            "-c", "copy", "-movflags", "+faststart", final_mp4,
        ], env=env, check=True)

    total_dur = _probe_duration(final_mp4, env)
    for base_tag in ["engineering compilation", "how things work 3d", "mechanical engineering", "exploded teardown", "physics mechanisms"]:
        if base_tag not in seen_tags:
            seen_tags.add(base_tag)
            all_tags.append(base_tag)

    desc_lines = [
        f"Inside {len(chapters)} Genius Everyday Mechanisms (3D Cutaway Engineering Compilation)",
        "",
        "Full exploded 3D engineering breakdowns showing how hidden pins, screws, springs, and fluid bellows work beneath everyday objects.",
        "",
        "CHAPTERS:",
    ]
    for ch in chapters:
        desc_lines.append(f"{ch['timestamp']} {ch['title']} ({ch['core_principle']})")
    desc_lines.extend(["", "TAGS:", ", ".join(all_tags[:30]), ""])

    desc_path = f"{base_no_ext}_description.txt"
    meta_path = f"{base_no_ext}_metadata.json"
    atomic_write_text(desc_path, "\n".join(desc_lines))
    manifest = {
        "video_path": final_mp4,
        "description_path": desc_path,
        "orientation": orientation,
        "chapter_card_sec": card_sec,
        "total_duration_sec": round(total_dur, 2),
        "chapters": chapters,
        "tags": all_tags[:30],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    atomic_write_json(meta_path, manifest)
    print(f"[COMPILE] Created {final_mp4} ({total_dur:.2f}s, {len(chapters)} chapters)")
    print(f"[COMPILE] Description & chapters: {desc_path}")
    return manifest


def main():
    ap = argparse.ArgumentParser(description="Compile 8-10 3D mechanism Shorts into a chaptered long-form video.")
    ap.add_argument("--count", type=int, default=8, help="Number of recent mechanisms to compile (default: 8)")
    ap.add_argument("--render-missing", action="store_true", help="Rebuild missing local .mp4 renders before compiling")
    ap.add_argument("--slugs", nargs="+", help="Explicit list of mechanism slugs to compile")
    ap.add_argument("--orientation", choices=["landscape", "vertical"], default="landscape")
    ap.add_argument("--card-sec", type=float, default=2.5, help="Schematic chapter card duration in seconds (default: 2.5)")
    ap.add_argument("--out", help="Output MP4 path (default: out/compilation_<timestamp>.mp4)")
    args = ap.parse_args()
    compile_longform(
        count=args.count,
        render_missing=args.render_missing,
        slugs=args.slugs,
        orientation=args.orientation,
        out_path=args.out,
        card_sec=args.card_sec,
    )


if __name__ == "__main__":
    main()
