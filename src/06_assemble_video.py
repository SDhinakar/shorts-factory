"""Stage 06: FFmpeg full visual_timeline assembly, sidechain audio ducking, and ASS burn-in."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common import load_json, normalize_whitespace


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> list[str]:
    words = normalize_whitespace(text).split()
    lines: list[str] = []
    cur: list[str] = []
    for w in words:
        trial = " ".join([*cur, w])
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_w or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def render_diagram_card(spec: dict[str, Any], style_guide: dict[str, Any], out_png: Path) -> Path:
    """Render an animated_diagram cutaway/metric card within the Shorts safe zone."""
    vid = style_guide["video"]
    pal = style_guide["palette"]
    safe = style_guide["safe_zone"]
    w, h = int(vid["width"]), int(vid["height"])

    img = Image.new("RGB", (w, h), pal["background"])
    draw = ImageDraw.Draw(img)

    # Subtle schematic grid
    for gx in range(0, w, 90):
        draw.line([(gx, 0), (gx, h)], fill=pal["grid_line"], width=1)
    for gy in range(0, h, 90):
        draw.line([(0, gy), (w, gy)], fill=pal["grid_line"], width=1)

    card_left = safe["left_px"]
    card_right = w - safe["right_px"]
    card_top = safe["top_px"] + 80
    card_bottom = h - safe["bottom_px"] - 140
    draw.rounded_rectangle(
        [(card_left, card_top), (card_right, card_bottom)],
        radius=36,
        fill=pal["surface"],
        outline=pal["primary_accent"],
        width=4,
    )

    title_font = _load_font(54)
    body_font = _load_font(38)
    title = spec.get("title", "Physical Mechanism")
    y_cursor = card_top + 60
    for line in _wrap_text(draw, title, title_font, card_right - card_left - 90):
        draw.text((card_left + 45, y_cursor), line, fill=pal["primary_accent"], font=title_font)
        y_cursor += 68

    y_cursor += 25
    draw.line([(card_left + 45, y_cursor), (card_right - 45, y_cursor)], fill=pal["secondary_accent"], width=3)
    y_cursor += 45

    bullets = spec.get("elements") or spec.get("bullets") or spec.get("labels") or []
    if isinstance(bullets, str):
        bullets = [bullets]
    for bullet in bullets[:5]:
        for idx, line in enumerate(_wrap_text(draw, str(bullet), body_font, card_right - card_left - 120)):
            prefix = "• " if idx == 0 else "  "
            draw.text((card_left + 50, y_cursor), f"{prefix}{line}", fill=pal["text_primary"], font=body_font)
            y_cursor += 52
        y_cursor += 20

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png)
    return out_png


def render_kinetic_card(callout_text: str, style_guide: dict[str, Any], out_png: Path) -> Path:
    """Render a bold typographic kinetic_text callout frame."""
    vid = style_guide["video"]
    pal = style_guide["palette"]
    safe = style_guide["safe_zone"]
    w, h = int(vid["width"]), int(vid["height"])

    img = Image.new("RGB", (w, h), pal["background"])
    draw = ImageDraw.Draw(img)
    big_font = _load_font(78)

    max_w = w - safe["left_px"] - safe["right_px"] - 60
    lines = _wrap_text(draw, callout_text, big_font, max_w)
    total_h = len(lines) * 96
    y_cursor = (h - safe["bottom_px"] + safe["top_px"] - total_h) // 2

    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=big_font)
        text_w = bbox[2] - bbox[0]
        x_pos = safe["left_px"] + max(0, (max_w - text_w) // 2)
        draw.text((x_pos, y_cursor), line, fill=pal["secondary_accent"], font=big_font)
        y_cursor += 96

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png)
    return out_png


def _has_audio_stream(media_path: Path) -> bool:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "a",
        "-show_entries",
        "stream=index",
        "-of",
        "json",
        str(media_path),
    ]
    proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
    return len(json.loads(proc.stdout).get("streams", [])) > 0


def normalize_clip(clip_in: Path, clip_out: Path, style_guide: dict[str, Any]) -> Path:
    """Normalize a Veo portrait clip to 1080x1920, 30 FPS, yuv420p, preserving SFX audio."""
    vid = style_guide["video"]
    w, h, fps = vid["width"], vid["height"], vid["fps"]
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps},format=yuv420p"

    if _has_audio_stream(clip_in):
        cmd = [
            "ffmpeg", "-y", "-i", str(clip_in),
            "-vf", vf,
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-c:a", "aac", "-ar", "48000", "-ac", "2",
            str(clip_out),
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-i", str(clip_in),
            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-shortest",
            "-vf", vf,
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-c:a", "aac", "-ar", "48000", "-ac", "2",
            str(clip_out),
        ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return clip_out


def render_timeline_segment(
    seg: dict[str, Any],
    *,
    duration_sec: float,
    norm_clips: dict[str, Path],
    style_guide: dict[str, Any],
    seg_dir: Path,
    idx: int,
) -> Path:
    """Render one exact visual_timeline segment (veo_clip, closeup_crop, diagram, kinetic_text)."""
    vid = style_guide["video"]
    w, h, fps = vid["width"], vid["height"], vid["fps"]
    out_seg = seg_dir / f"seg_{idx:03d}.mp4"
    vtype = seg["visual_type"]
    dur = max(0.25, float(duration_sec))

    if vtype == "veo_clip":
        src = norm_clips[seg["source_clip_id"]]
        cmd = [
            "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(src),
            "-t", f"{dur:.3f}",
            "-vf", f"fps={fps},format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-c:a", "aac", "-ar", "48000", "-ac", "2",
            str(out_seg),
        ]
    elif vtype == "closeup_crop":
        src = norm_clips[seg["source_clip_id"]]
        cx, cy, cw, ch = seg["crop_box"]
        vf = (
            f"crop=iw*{cw:.4f}:ih*{ch:.4f}:iw*{cx:.4f}:ih*{cy:.4f},"
            f"scale={w}:{h}:flags=lanczos,fps={fps},format=yuv420p"
        )
        cmd = [
            "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(src),
            "-t", f"{dur:.3f}",
            "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-c:a", "aac", "-ar", "48000", "-ac", "2",
            str(out_seg),
        ]
    else:
        png_path = seg_dir / f"card_{idx:03d}.png"
        if vtype == "animated_diagram":
            render_diagram_card(seg.get("diagram_spec") or {}, style_guide, png_path)
        else:
            render_kinetic_card(seg.get("callout_text", ""), style_guide, png_path)

        total_frames = max(1, int(round(dur * fps)))
        vf = (
            f"zoompan=z='min(zoom+0.0008,1.08)':d={total_frames}:"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps},format=yuv420p"
        )
        cmd = [
            "ffmpeg", "-y", "-loop", "1", "-i", str(png_path),
            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-t", f"{dur:.3f}",
            "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-c:a", "aac", "-ar", "48000", "-ac", "2",
            "-shortest",
            str(out_seg),
        ]

    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return out_seg


def assemble_final_short(
    config_dir: Path, pack_dir: Path, clips_dir: Path, output_mp4: Path
) -> Path:
    """Assemble full timeline, duck Veo SFX under voiceover, burn ASS captions, export MP4."""
    style_guide = load_json(config_dir / "style_guide.json")
    storyboard = load_json(pack_dir / "storyboard.json")
    alignment = load_json(pack_dir / "alignment.json")

    voiceover = pack_dir / "voiceover.mp3"
    captions = pack_dir / "captions.ass"
    work_tmp = output_mp4.parent / "_assembly_tmp"
    work_tmp.mkdir(parents=True, exist_ok=True)

    norm_clips: dict[str, Path] = {}
    for clip in storyboard["veo_clips"]:
        cid = clip["clip_id"]
        norm_clips[cid] = normalize_clip(
            clips_dir / f"{cid}.mp4", work_tmp / f"norm_{cid}.mp4", style_guide
        )

    timeline = storyboard["visual_timeline"]
    sent_map = {s["segment_index"]: s for s in alignment["sentences"]}
    total_dur = float(alignment["audio_duration_sec"])

    seg_files: list[Path] = []
    for idx, item in enumerate(timeline):
        s_sec = item.get("start_sec")
        e_sec = item.get("end_sec")
        if s_sec is None or e_sec is None:
            seg_info = sent_map.get(item.get("segment_index"), {})
            s_sec = float(seg_info.get("start", 0.0))
            e_sec = float(seg_info.get("end", max(1.0, total_dur / len(timeline))))
        seg_dur = max(0.25, float(e_sec) - float(s_sec))
        seg_files.append(
            render_timeline_segment(
                item,
                duration_sec=seg_dur,
                norm_clips=norm_clips,
                style_guide=style_guide,
                seg_dir=work_tmp,
                idx=idx,
            )
        )

    concat_list = work_tmp / "concat_list.txt"
    concat_list.write_text(
        "".join(f"file '{p.resolve().as_posix()}'\n" for p in seg_files),
        encoding="utf-8",
    )
    stitched = work_tmp / "stitched_visuals.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-c:a", "aac", "-ar", "48000", "-ac", "2",
            str(stitched),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )

    # Escape path for FFmpeg ass filter
    ass_escaped = captions.resolve().as_posix().replace(":", r"\:")
    filter_complex = (
        "[0:a]volume=0.85[sfx];"
        "[1:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[vo_sc][vo_mix];"
        "[sfx][vo_sc]sidechaincompress=threshold=0.015:ratio=6:attack=20:release=250:makeup=1[ducked_sfx];"
        "[ducked_sfx][vo_mix]amix=inputs=2:duration=shortest:normalize=0[aout];"
        f"[0:v]ass='{ass_escaped}'[vout]"
    )

    vid = style_guide["video"]
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(stitched),
            "-i", str(voiceover),
            "-filter_complex", filter_complex,
            "-map", "[vout]",
            "-map", "[aout]",
            "-c:v", vid["video_codec"],
            "-pix_fmt", vid["pixel_format"],
            "-r", str(vid["fps"]),
            "-c:a", vid["audio_codec"],
            "-b:a", vid["audio_bitrate"],
            "-movflags", "+faststart",
            "-shortest",
            str(output_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    print(f"[INFO] Assembled final Short: {output_mp4}")
    return output_mp4


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 06: Assemble Final Short")
    parser.add_argument("--config-dir", type=Path, default=Path("config"))
    parser.add_argument("--pack-dir", type=Path, required=True)
    parser.add_argument("--clips-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("work/final_short.mp4"))
    args = parser.parse_args()
    assemble_final_short(args.config_dir, args.pack_dir, args.clips_dir, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
