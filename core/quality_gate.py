"""Script pacing, loop continuity, camera motion, and safe-zone HUD quality gates for 3D Shorts."""
import argparse
import json
import math
import os
import re

MIN_HOOK_WORDS = 4
MAX_HOOK_WORDS = 5
MIN_HOOK_SEC = 1.40
MAX_HOOK_SEC = 1.75
MIN_TOTAL_WORDS = 46
TARGET_MAX_WORDS = 51
MAX_TOTAL_WORDS = 55
MIN_DURATION_SEC = 14.0
MAX_DURATION_SEC = 24.0

LOOP_CONNECTORS = {
    "how", "why", "so", "until", "where", "when", "that", "which",
    "because", "as", "and", "before", "while", "showing", "proving", "making",
}


def _parse_cam_keyframes(main_js_text):
    m = re.search(r"const\s+camTrack\s*=\s*track\(\[(.*?)\]\);", main_js_text, re.S)
    if not m:
        return []
    raw_rows = re.findall(r"\[\s*([^,\]]+)\s*,\s*\[([^\]]+)\]\s*\]", m.group(1))
    keyframes = []
    for t_raw, row in raw_rows:
        nums = [float(x.strip()) for x in row.split(",") if x.strip()]
        if len(nums) >= 6:
            try:
                t_val = float(t_raw.strip())
            except ValueError:
                t_val = None
            keyframes.append((t_val, nums))
    return keyframes


def audit_script_and_scene(project_dir, allow_extended=False):
    """Pre-TTS check: 5 beats, 50-60w target, <=8w punchy hook, active t=0 motion, dynamic looping camTrack, safe-zone HUD."""
    proj = os.path.abspath(project_dir)
    lines_path = os.path.join(proj, "lines.json")
    main_path = os.path.join(proj, "src", "main.js")
    overlay_path = os.path.join(proj, "src", "overlay.js")
    meta_path = os.path.join(proj, "METADATA.json")

    errors = []
    warnings = []

    meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
    has_ext_reason = bool(meta.get("extra_visual_beat_reason")) or allow_extended

    lines = json.load(open(lines_path, encoding="utf-8"))
    if len(lines) < 5:
        errors.append(f"Expected >=5 beats in lines.json (got {len(lines)})")

    total_words = sum(len(ln["text"].split()) for ln in lines)
    l1_words = len(lines[0]["text"].split()) if lines else 0
    if total_words < MIN_TOTAL_WORDS and not has_ext_reason:
        errors.append(f"Script too short ({total_words} words < safety floor {MIN_TOTAL_WORDS})")
    elif total_words > MAX_TOTAL_WORDS and not has_ext_reason:
        errors.append(f"Script too long ({total_words} words > {MAX_TOTAL_WORDS}; target {MIN_TOTAL_WORDS}-{TARGET_MAX_WORDS} words)")
    elif not (MIN_TOTAL_WORDS <= total_words <= TARGET_MAX_WORDS):
        warnings.append(f"Total word count {total_words} outside {MIN_TOTAL_WORDS}-{TARGET_MAX_WORDS} crisp target")

    if l1_words < MIN_HOOK_WORDS:
        errors.append(f"Hook line l1 too brief ({l1_words} words < safety floor {MIN_HOOK_WORDS} words)")
    elif l1_words > MAX_HOOK_WORDS:
        errors.append(f"Hook line l1 too long ({l1_words} words > strict max {MAX_HOOK_WORDS} words for <={MAX_HOOK_SEC:.2f}s hook)")

    if meta.get("circular_loop") and lines:
        l5_raw = lines[-1]["text"].strip()
        if l5_raw.endswith((".", "!", "?")):
            errors.append(f"Circular loop violation: closing line l5 ends with terminal punctuation '{l5_raw[-1]}' instead of flowing into l1")
        l5_last_word = re.findall(r"[a-z]+", l5_raw.lower())
        if not l5_last_word or l5_last_word[-1] not in LOOP_CONNECTORS:
            errors.append(f"Circular loop violation: l5 must end with a grammatical connector ({sorted(LOOP_CONNECTORS)[:6]}...) flowing into l1")

    if os.path.exists(main_path):
        main_txt = open(main_path, encoding="utf-8").read()
        kfs = _parse_cam_keyframes(main_txt)
        if len(kfs) < 5:
            errors.append(f"camTrack needs >=5 keyframes across beats (got {len(kfs)})")
        else:
            poses = [kf[1] for kf in kfs]
            unique_pos = {tuple(round(v, 3) for v in p[:6]) for p in poses}
            if len(unique_pos) < 4:
                errors.append(f"camTrack lacks beat variety ({len(unique_pos)} unique poses < 4)")
            travel = sum(
                math.dist(poses[i][:3], poses[i + 1][:3]) for i in range(len(poses) - 1)
            )
            if travel < 0.50:
                errors.append(f"camTrack total camera travel too static ({travel:.2f} < 0.50)")
            early_move = math.dist(poses[0][:3], poses[1][:3])
            if early_move < 0.08:
                errors.append(
                    f"Opening visual lacks immediate camera/part motion at t=0.0s (first keyframe move {early_move:.3f} < 0.08)"
                )
            end_diff = max(abs(a - b) for a, b in zip(poses[0], poses[-1]))
            if end_diff > 0.001:
                errors.append(
                    f"camTrack start/end loop mismatch (max delta {end_diff:.4f} > 0.001); match first & last keyframes"
                )
    else:
        errors.append("Missing src/main.js")

    if os.path.exists(overlay_path):
        ov_txt = open(overlay_path, encoding="utf-8").read()
        if "1248" not in ov_txt:
            errors.append("Safe-zone HUD missing y=1248px karaoke caption anchor")
        if "1110" not in ov_txt and "1085" not in ov_txt:
            errors.append("Safe-zone HUD missing <=1110px callout/dimension clamp")
        if "58px" not in ov_txt:
            errors.append("Safe-zone HUD missing 58px bold hero metric typography")
    else:
        errors.append("Missing src/overlay.js")

    return {"errors": errors, "warnings": warnings, "words": total_words, "l1_words": l1_words}


def audit_timeline_pacing(project_dir, allow_extended=False):
    """Post-karaoke check: flexible 14.0-24.0s runtime, 1.40-1.85s hook bounds, <=0.35s tail dead air."""
    proj = os.path.abspath(project_dir)
    tl_path = os.path.join(proj, "timeline.json")
    meta_path = os.path.join(proj, "METADATA.json")
    meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
    has_ext_reason = bool(meta.get("extra_visual_beat_reason")) or allow_extended

    errors = []
    warnings = []

    if not os.path.exists(tl_path):
        return {"errors": ["Missing timeline.json"], "warnings": []}

    tl = json.load(open(tl_path, encoding="utf-8"))
    dur = float(tl.get("dur", 0))
    vlines = tl.get("voice_lines", [])
    secs = tl.get("secs", [])

    if (dur < MIN_DURATION_SEC or dur > MAX_DURATION_SEC) and not has_ext_reason:
        errors.append(
            f"Runtime {dur:.2f}s outside {MIN_DURATION_SEC:.1f}-{MAX_DURATION_SEC:.1f}s target (set METADATA.extra_visual_beat_reason only for extra mechanism beats)"
        )

    if vlines:
        lead_in = float(vlines[0]["t0"])
        hook_dur = float(vlines[0]["dur"])
        tail_air = round(dur - float(vlines[-1]["t1"]), 3)
        if lead_in > 0.12:
            errors.append(f"Opening lead-in dead air {lead_in:.2f}s > 0.12s")
        if hook_dur < MIN_HOOK_SEC:
            errors.append(f"Opening hook l1 too rushed ({hook_dur:.2f}s < safety floor {MIN_HOOK_SEC:.2f}s)")
        elif hook_dur > MAX_HOOK_SEC:
            errors.append(f"Opening hook l1 takes {hook_dur:.2f}s (> strict max {MAX_HOOK_SEC:.2f}s); keep l1 <={MAX_HOOK_WORDS} words")
        if tail_air > 0.35:
            errors.append(f"Trailing dead air {tail_air:.2f}s > 0.35s at ending")

    for s in secs:
        bd = float(s.get("dur", 0))
        if bd > 7.2 and not has_ext_reason:
            errors.append(f"Beat '{s.get('id')}' drags for {bd:.2f}s (> 7.2s)")

    return {"errors": errors, "warnings": warnings, "dur": dur}


def check_active_motion_at_zero(img_t0_path, img_t1_path, min_mean_diff=8.0):
    """Verify rendered frame at t=0.0s differs measurably from t=0.4s (no static setup frames)."""
    import numpy as np
    from PIL import Image

    a = np.asarray(Image.open(img_t0_path).convert("RGB"), dtype=np.float32)
    b = np.asarray(Image.open(img_t1_path).convert("RGB"), dtype=np.float32)
    diff = float(np.mean(np.abs(a - b)))
    if diff < min_mean_diff:
        raise ValueError(
            f"Opening frame static check failed: mean pixel diff between t=0.0s and t=0.4s is {diff:.2f} (< {min_mean_diff})"
        )
    print(f"[MOTION CHECK] t=0.0s -> t=0.4s mean pixel diff = {diff:.2f} (OK)")
    return diff


def enforce_quality(result, stage_name):
    for w in result.get("warnings", []):
        print(f"[QUALITY WARN:{stage_name}] {w}")
    errs = result.get("errors", [])
    if errs:
        raise ValueError(f"Quality gate failed ({stage_name}): " + "; ".join(errs))


def main():
    ap = argparse.ArgumentParser(description="Audit script, pacing, camera loop, and safe-zone HUD quality.")
    ap.add_argument("project_dir", help="Project folder path (or workspace/projects with --all)")
    ap.add_argument("--all", action="store_true", help="Audit all project folders under target/projects")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero if any error is found")
    args = ap.parse_args()

    if args.all:
        base = os.path.join(os.path.abspath(args.project_dir), "projects")
        targets = [os.path.join(base, d) for d in sorted(os.listdir(base)) if os.path.isdir(os.path.join(base, d))]
    else:
        targets = [os.path.abspath(args.project_dir)]

    any_err = False
    for t in targets:
        slug = os.path.basename(t)
        r1 = audit_script_and_scene(t)
        r2 = audit_timeline_pacing(t) if os.path.exists(os.path.join(t, "timeline.json")) else {"errors": [], "warnings": ["no timeline.json (legacy)"]}
        errs = r1["errors"] + r2["errors"]
        warns = r1["warnings"] + r2["warnings"]
        if errs:
            any_err = True
        status = "FAIL" if errs else ("WARN" if warns else "PASS")
        print(f"[{status}] {slug:35s} | errors={len(errs)} warnings={len(warns)}")
        for e in errs:
            print(f"    ERR : {e}")
        for w in warns:
            print(f"    WARN: {w}")

    if args.strict and any_err:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
