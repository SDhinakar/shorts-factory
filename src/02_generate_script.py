"""Stage 02: Gemini Writer (Call #1) - Target 90-110w script (75-120w guard) + 1-shot self-repair."""

from __future__ import annotations

import argparse
import importlib.util
import json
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


def _load_validator():
    spec = importlib.util.spec_from_file_location(
        "verify_script_mod", SRC_DIR / "03_verify_script.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.validate_production_bundle


def _build_draft_and_storyboard(
    output: dict[str, Any], fact_check: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    script_text = normalize_whitespace(output.get("script_text", ""))
    script_draft = {
        "project_id": fact_check["project_id"],
        "topic_title": fact_check["topic_title"],
        "script_text": script_text,
        "word_count": count_words(script_text),
        "narration_segments": output.get("narration_segments", []),
    }
    storyboard = {
        "project_id": fact_check["project_id"],
        "topic_title": fact_check["topic_title"],
        "aspect_ratio": "9:16",
        "veo_clips": output.get("veo_clips", []),
        "visual_timeline": output.get("visual_timeline", []),
    }
    return script_draft, storyboard


def generate_script_and_storyboard(config_dir: Path, work_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """Generate a 90-110w target explainer script (75-120w guard) with 1-shot self-repair."""
    fact_check = load_json(work_dir / "fact_check.json")
    playbook = load_json(config_dir / "playbook.json")
    style_guide = load_json(config_dir / "style_guide.json")

    verified_claims = [c for c in fact_check["claims"] if c["status"] == "VERIFIED"]
    hypotheses = [c for c in fact_check["claims"] if c["status"] == "HYPOTHESIS"]
    target_min = int(playbook.get("word_count_target_min", 90))
    target_max = int(playbook.get("word_count_target_max", 110))

    system_instruction = (
        "You are a senior 3D educational Shorts director and science scriptwriter. "
        "Never read news headlines. Explain the hidden physical, biological, or engineering mechanism "
        "and why it matters. Use ONLY the verified claims provided; label hypotheses clearly as open questions. "
        "Return strict valid JSON."
    )

    prompt = (
        f"Project ID: {fact_check['project_id']}\n"
        f"Topic: {fact_check['topic_title']}\n"
        f"Visual Style Brand: {style_guide['brand_name']}\n\n"
        f"VERIFIED CLAIMS (cite claim_id):\n{json.dumps(verified_claims, indent=2)}\n\n"
        f"HYPOTHESES (must be explicitly framed as unconfirmed/hypothetical if used):\n{json.dumps(hypotheses, indent=2)}\n\n"
        f"PLAYBOOK CONSTRAINTS:\n"
        f"- Word count target: aim for {target_min} to {target_max} words (hard allowed bounds: {playbook['word_count_min']} to {playbook['word_count_max']} words).\n"
        f"- Sentence 1 (opening hook): strictly <= {playbook['pacing_rules'].get('hook_max_words', 14)} words and MUST state the visual paradox immediately in the first 1.5 seconds (no slow documentary setup).\n"
        f"- Banned openers: {playbook['banned_openers']}.\n"
        f"- Exactly {playbook['veo_clip_count']} Veo 3.1 Lite clips (clip_01..clip_04), each 9:16 portrait, "
        f"duration in {playbook['allowed_veo_durations_sec']} seconds (total <= {playbook['max_total_veo_footage_sec']}s), "
        f"SFX/ambient audio ONLY with zero speech and zero text inside generated video.\n"
        f"- Full visual_timeline: cover 100% of narration_segments using visual_type in "
        f"{playbook['visual_qc_rules']['allowed_timeline_types']}. "
        f"Use closeup_crop (with distinct crop_box [x, y, w, h] normalized 0..1), animated_diagram "
        f"(with title & bullets/labels), and kinetic_text (short bold numeric/label callout) to bridge "
        f"beyond the 32s Veo footage cap. Never place identical unchanged clips consecutively.\n\n"
        "Return JSON with top-level keys:\n"
        f"1. 'script_text': full narration string (aim for {target_min}-{target_max} words)\n"
        "2. 'narration_segments': array of {segment_index, text, claim_ids, contains_hypothesis}\n"
        "3. 'veo_clips': array of 4 objects {clip_id, aspect_ratio: '9:16', duration_sec, no_speech: true, "
        "no_text_in_video: true, audio_rule: 'SFX and ambient sound only; zero spoken dialogue', prompt}\n"
        "4. 'visual_timeline': array covering every segment_index 0..N-1 in order, each object having "
        "{timeline_index, segment_index, visual_type, source_clip_id (for veo_clip/closeup_crop), "
        "crop_box (for closeup_crop), diagram_spec (for animated_diagram), callout_text (for kinetic_text)}\n"
    )

    raw_output = call_gemini_json(
        prompt, system_instruction=system_instruction, thinking_level="MEDIUM"
    )
    output = unwrap_gemini_dict(raw_output, context="Stage 02 scriptwriter")
    script_draft, storyboard = _build_draft_and_storyboard(output, fact_check)

    validate_bundle = _load_validator()
    errors = validate_bundle(fact_check, script_draft, storyboard, playbook)
    if errors:
        print(
            f"[WARN] Stage 02 deterministic check found {len(errors)} issue(s): {errors}. "
            "Running 1-shot self-repair...",
            flush=True,
        )
        repair_prompt = (
            "Your previous JSON draft failed these deterministic validation rules:\n"
            f"{json.dumps(errors, indent=2)}\n\n"
            "Fix ALL listed errors while keeping every claim strictly grounded in the VERIFIED CLAIMS "
            f"and aiming for {target_min}-{target_max} words (allowed range {playbook['word_count_min']}-{playbook['word_count_max']}).\n"
            f"Ensure Sentence 1 is <= {playbook['pacing_rules'].get('hook_max_words', 14)} words.\n\n"
            f"PREVIOUS DRAFT:\n{json.dumps(output, ensure_ascii=False)}\n\n"
            "Return the complete repaired JSON with the exact same 4 top-level keys."
        )
        raw_repaired = call_gemini_json(
            repair_prompt, system_instruction=system_instruction, thinking_level="MEDIUM"
        )
        repaired_output = unwrap_gemini_dict(raw_repaired, context="Stage 02 self-repair")
        script_draft, storyboard = _build_draft_and_storyboard(repaired_output, fact_check)
        remaining_errors = validate_bundle(fact_check, script_draft, storyboard, playbook)
        if remaining_errors:
            print(f"[WARN] Remaining validation issues after 1-shot repair: {remaining_errors}", flush=True)
        else:
            print("[INFO] 1-shot self-repair resolved all deterministic issues.", flush=True)

    save_json(work_dir / "script_draft.json", script_draft)
    save_json(work_dir / "storyboard.json", storyboard)
    print(f"[INFO] Generated draft script ({script_draft['word_count']} words) and storyboard.")
    return script_draft, storyboard


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 02: Generate Script & Storyboard")
    parser.add_argument("--config-dir", type=Path, default=Path("config"))
    parser.add_argument("--work-dir", type=Path, default=Path("work"))
    args = parser.parse_args()
    generate_script_and_storyboard(args.config_dir, args.work_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
