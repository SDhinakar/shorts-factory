"""Stage 03: Stateless Gemini Auditor (Call #2) + Deterministic Python Validator."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common import (
    call_gemini_json,
    count_words,
    load_json,
    normalize_whitespace,
    save_json,
    unwrap_gemini_dict,
)


def run_stateless_auditor(
    fact_check: dict[str, Any], script_draft: dict[str, Any]
) -> dict[str, Any]:
    """Gemini Call #2: Stateless audit receiving ONLY fact_check.json and draft script."""
    system_instruction = (
        "You are an independent, stateless factual auditor. You have NO access to writer notes. "
        "Verify that every factual claim in the draft script is directly backed by a VERIFIED entry "
        "in fact_check.json, that hypotheses are not stated as proven facts, and that there is no "
        "exaggeration or clickbait distortion. Return strict JSON."
    )
    prompt = (
        f"FACT CHECK LEDGER:\n{json.dumps(fact_check['claims'], indent=2)}\n\n"
        f"DRAFT SCRIPT:\n{script_draft['script_text']}\n\n"
        f"SEGMENT CLAIM MAPPINGS:\n{json.dumps(script_draft.get('narration_segments', []), indent=2)}\n\n"
        "Return JSON with fields:\n"
        "- approved (boolean)\n"
        "- issues (array of strings; empty if approved)\n"
        "- unsupported_segments (array of integer segment_index values)\n"
    )
    raw_audit = call_gemini_json(
        prompt,
        system_instruction=system_instruction,
        default_model="gemini-3.5-flash-lite",
        default_fallbacks=["gemini-3.8-flash", "gemini-3.6-flash"],
        thinking_level="LOW",
    )
    return unwrap_gemini_dict(raw_audit, context="Stage 03 stateless auditor")


def revise_flagged_segments(
    fact_check: dict[str, Any],
    script_draft: dict[str, Any],
    audit: dict[str, Any],
    playbook: dict[str, Any],
) -> dict[str, Any]:
    """Perform a 1-shot targeted rewrite of Auditor-flagged segments strictly within fact_check.json."""
    system_instruction = (
        "You are a precision science script editor. Rewrite ONLY the flagged narration segment(s) "
        "so every statement is strictly and conservatively supported by VERIFIED entries (or explicitly "
        "framed as a hypothesis if citing a HYPOTHESIS entry) in fact_check.json. "
        "Keep unflagged segments unchanged and preserve segment_index values. Return strict JSON."
    )
    prompt = (
        f"FACT CHECK LEDGER:\n{json.dumps(fact_check['claims'], indent=2)}\n\n"
        f"AUDITOR ISSUES:\n{json.dumps(audit.get('issues', []), indent=2)}\n\n"
        f"UNSUPPORTED SEGMENTS:\n{json.dumps(audit.get('unsupported_segments', []), indent=2)}\n\n"
        f"CURRENT NARRATION SEGMENTS:\n{json.dumps(script_draft.get('narration_segments', []), indent=2)}\n\n"
        f"CONSTRAINTS:\n"
        f"- Total script word count must remain within [{playbook.get('word_count_min', 75)}, {playbook.get('word_count_max', 120)}].\n"
        f"- Segment 0 (Sentence 1) must remain <= {playbook.get('pacing_rules', {}).get('hook_max_words', 14)} words.\n"
        f"- Keep the exact same number of segments and segment_index values.\n\n"
        "Return JSON with key 'narration_segments': array of {segment_index, text, claim_ids, contains_hypothesis}."
    )
    revised_raw = call_gemini_json(
        prompt,
        system_instruction=system_instruction,
        default_model="gemini-3.5-flash-lite",
        default_fallbacks=["gemini-3.8-flash", "gemini-3.6-flash"],
        thinking_level="LOW",
    )
    if isinstance(revised_raw, list) and not (
        len(revised_raw) == 1 and isinstance(revised_raw[0], dict) and "narration_segments" in revised_raw[0]
    ):
        new_segments = revised_raw
    else:
        revised_dict = unwrap_gemini_dict(revised_raw, context="Stage 03 segment revision")
        new_segments = revised_dict.get("narration_segments") or script_draft.get(
            "narration_segments", []
        )
    rebuilt_text = normalize_whitespace(" ".join(seg.get("text", "") for seg in new_segments))
    return {
        **script_draft,
        "script_text": rebuilt_text,
        "word_count": count_words(rebuilt_text),
        "narration_segments": new_segments,
    }


def validate_production_bundle(
    fact_check: dict[str, Any],
    script_draft: dict[str, Any],
    storyboard: dict[str, Any],
    playbook: dict[str, Any],
) -> list[str]:
    """Deterministic Python validator enforcing word count, Veo rules, timeline, and claims."""
    errors: list[str] = []

    script_text = normalize_whitespace(script_draft.get("script_text", ""))
    wc = count_words(script_text)
    wc_min = int(playbook.get("word_count_min", 85))
    wc_max = int(playbook.get("word_count_max", 115))
    if not (wc_min <= wc <= wc_max):
        errors.append(f"Word count {wc} outside required range [{wc_min}, {wc_max}].")

    lowered = script_text.lower()
    for banned in playbook.get("banned_openers", []):
        if lowered.startswith(banned.lower()):
            errors.append(f"Script starts with banned cliché opener: '{banned}'.")

    hook_max_words = int(playbook.get("pacing_rules", {}).get("hook_max_words", 14))
    first_sentence = re.split(r"(?<=[.!?])\s+", script_text, maxsplit=1)[0] if script_text else ""
    hook_wc = count_words(first_sentence)
    if hook_wc > hook_max_words:
        errors.append(
            f"Opening hook (Sentence 1) has {hook_wc} words, exceeding hook_max_words={hook_max_words}."
        )

    # Validate Veo clips: exactly 4 clips, 9:16 portrait, SFX-only / no speech, <= 32s total.
    veo_clips = storyboard.get("veo_clips", [])
    expected_clip_count = int(playbook.get("veo_clip_count", 4))
    if len(veo_clips) != expected_clip_count:
        errors.append(f"Expected exactly {expected_clip_count} veo_clips, got {len(veo_clips)}.")

    allowed_durations = set(playbook.get("allowed_veo_durations_sec", [4, 6, 8]))
    max_total_sec = int(playbook.get("max_total_veo_footage_sec", 32))
    clip_ids: set[str] = set()
    total_veo_sec = 0

    for idx, clip in enumerate(veo_clips):
        cid = clip.get("clip_id", f"<missing-{idx}>")
        clip_ids.add(cid)
        if clip.get("aspect_ratio") != "9:16":
            errors.append(f"Clip {cid} must specify aspect_ratio '9:16'.")
        dur = clip.get("duration_sec")
        if dur not in allowed_durations:
            errors.append(f"Clip {cid} duration_sec={dur} not in {sorted(allowed_durations)}.")
        else:
            total_veo_sec += int(dur)
        audio_rule = str(clip.get("audio_rule", "")).lower()
        if not clip.get("no_speech", False) or ("sfx" not in audio_rule and "sound effect" not in audio_rule):
            errors.append(f"Clip {cid} must enforce no_speech=true and SFX-only audio_rule.")
        if not clip.get("no_text_in_video", False):
            errors.append(f"Clip {cid} must enforce no_text_in_video=true.")

    if total_veo_sec > max_total_sec:
        errors.append(f"Total Veo footage {total_veo_sec}s exceeds {max_total_sec}s budget.")

    # Validate claims mapping against fact_check.json.
    claims_by_id = {c["claim_id"]: c for c in fact_check.get("claims", [])}
    verified_ids = {cid for cid, c in claims_by_id.items() if c.get("status") == "VERIFIED"}
    rejected_ids = {cid for cid, c in claims_by_id.items() if c.get("status") == "REJECTED"}

    segments = script_draft.get("narration_segments", [])
    if not segments:
        errors.append("narration_segments cannot be empty.")

    expected_seg_indices: set[int] = set()
    for idx, seg in enumerate(segments):
        seg_idx = seg.get("segment_index")
        if seg_idx != idx:
            errors.append(f"narration_segments must be sequentially indexed (got {seg_idx} at {idx}).")
        expected_seg_indices.add(idx)

        cids = seg.get("claim_ids", [])
        is_hyp = bool(seg.get("contains_hypothesis", False))
        if not cids and not is_hyp:
            errors.append(f"Segment {seg_idx} has no claim_ids and is not marked contains_hypothesis.")
        for cid in cids:
            if cid in rejected_ids:
                errors.append(f"Segment {seg_idx} cites REJECTED claim '{cid}'.")
            elif cid not in claims_by_id:
                errors.append(f"Segment {seg_idx} cites unknown claim '{cid}'.")
            elif not is_hyp and cid not in verified_ids:
                errors.append(
                    f"Segment {seg_idx} cites non-VERIFIED claim '{cid}' without contains_hypothesis=true."
                )

    # Validate full visual_timeline coverage & no consecutive unchanged clips.
    timeline = storyboard.get("visual_timeline", [])
    allowed_types = set(
        playbook.get("visual_qc_rules", {}).get(
            "allowed_timeline_types",
            ["veo_clip", "closeup_crop", "animated_diagram", "kinetic_text"],
        )
    )
    covered_segments: set[int] = set()
    prev_signature: tuple[Any, ...] | None = None

    for item in timeline:
        vtype = item.get("visual_type")
        seg_idx = item.get("segment_index")
        if seg_idx is not None:
            covered_segments.add(seg_idx)

        if vtype not in allowed_types:
            errors.append(f"Invalid visual_type '{vtype}' in visual_timeline.")
            continue

        sig: tuple[Any, ...]
        if vtype == "veo_clip":
            src = item.get("source_clip_id")
            if src not in clip_ids:
                errors.append(f"Timeline veo_clip references unknown clip '{src}'.")
            sig = ("veo_clip", src)
        elif vtype == "closeup_crop":
            src = item.get("source_clip_id")
            crop_box = item.get("crop_box")
            if src not in clip_ids:
                errors.append(f"Timeline closeup_crop references unknown clip '{src}'.")
            if not (isinstance(crop_box, list) and len(crop_box) == 4):
                errors.append(f"Timeline closeup_crop on segment {seg_idx} requires crop_box [x,y,w,h].")
                sig = ("closeup_crop", src, None)
            else:
                _, _, cw, ch = crop_box
                if cw >= 0.95 and ch >= 0.95:
                    errors.append(f"Timeline closeup_crop on segment {seg_idx} is full-frame, not cropped.")
                sig = ("closeup_crop", src, tuple(crop_box))
        elif vtype == "animated_diagram":
            spec = item.get("diagram_spec") or {}
            if not spec.get("title"):
                errors.append(f"Timeline animated_diagram on segment {seg_idx} requires diagram_spec.title.")
            sig = ("animated_diagram", spec.get("title"))
        else:  # kinetic_text
            callout = normalize_whitespace(item.get("callout_text", ""))
            if not callout:
                errors.append(f"Timeline kinetic_text on segment {seg_idx} requires callout_text.")
            sig = ("kinetic_text", callout)

        if prev_signature is not None and sig == prev_signature:
            errors.append(
                f"Consecutive identical unchanged visual entry detected at segment {seg_idx}: {sig}."
            )
        prev_signature = sig

    missing_coverage = sorted(expected_seg_indices - covered_segments)
    if missing_coverage:
        errors.append(f"visual_timeline leaves narration segments unmapped: {missing_coverage}.")

    return errors


def verify_script_bundle(config_dir: Path, work_dir: Path) -> dict[str, Any]:
    """Run stateless Gemini audit (with 1-shot targeted revision) and deterministic validator."""
    fact_check = load_json(work_dir / "fact_check.json")
    script_draft = load_json(work_dir / "script_draft.json")
    storyboard = load_json(work_dir / "storyboard.json")
    playbook = load_json(config_dir / "playbook.json")

    audit = run_stateless_auditor(fact_check, script_draft)
    revision_attempted = False

    if not audit.get("approved", False):
        print(
            f"[WARN] Stateless Auditor flagged {len(audit.get('issues', []))} issue(s); "
            "running 1-shot targeted segment revision...",
            flush=True,
        )
        revision_attempted = True
        script_draft = revise_flagged_segments(fact_check, script_draft, audit, playbook)
        save_json(work_dir / "script_draft.json", script_draft)
        audit = run_stateless_auditor(fact_check, script_draft)

    errors = validate_production_bundle(fact_check, script_draft, storyboard, playbook)
    if not audit.get("approved", False):
        for issue in audit.get("issues", ["Stateless Gemini auditor rejected the script."]):
            errors.append(f"Auditor: {issue}")

    report = {
        "audit": audit,
        "revision_attempted": revision_attempted,
        "deterministic_errors": errors,
        "passed": len(errors) == 0,
    }
    save_json(work_dir / "verification_report.json", report)

    if errors:
        for err in errors:
            print(f"[ERROR] {err}")
        raise SystemExit(1)

    print("[INFO] Script and storyboard passed both stateless Gemini audit and deterministic checks.")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 03: Verify Script & Storyboard")
    parser.add_argument("--config-dir", type=Path, default=Path("config"))
    parser.add_argument("--work-dir", type=Path, default=Path("work"))
    args = parser.parse_args()
    verify_script_bundle(args.config_dir, args.work_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
