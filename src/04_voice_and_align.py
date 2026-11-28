"""Stage 04: EasyVoice synchronous TTS + ONNX Runtime CPU forced alignment + ASS & pack."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common import load_json, normalize_whitespace, request_with_backoff, save_json, sha256_file

EASYVOICE_SYNC_ENDPOINT = "https://easyvoice.ae/api/v1/audio/speech"
EASYVOICE_MAX_CHARS_PER_DAY = 5000

ALIGNMENT_MODEL_NAME = "WAV2VEC2_ASR_BASE_960H"
ALIGNMENT_HF_REPO = "onnx-community/wav2vec2-base-960h-ONNX"
ALIGNMENT_LICENSE = "MIT"
FORBIDDEN_NON_COMMERCIAL_MARKERS = ("mms", "cc-by-nc", "noncommercial", "non-commercial")


def assert_commercial_alignment_model(model_name: str, hf_repo: str) -> None:
    """Fail closed if a non-commercial (CC-BY-NC) alignment model is requested."""
    combined = f"{model_name} {hf_repo}".lower()
    for marker in FORBIDDEN_NON_COMMERCIAL_MARKERS:
        if marker in combined:
            raise RuntimeError(
                f"Forbidden non-commercial alignment model detected ('{marker}'): {model_name} / {hf_repo}"
            )
    if model_name != ALIGNMENT_MODEL_NAME:
        raise RuntimeError(
            f"Unsupported alignment model '{model_name}'; must explicitly use '{ALIGNMENT_MODEL_NAME}' ({ALIGNMENT_LICENSE})."
        )


def apply_pronunciation_dict(text: str, pronunciation_dict: dict[str, str]) -> str:
    """Build a TTS-only pronunciation string without mutating display caption text."""
    tts_text = text
    for term, replacement in sorted(
        pronunciation_dict.items(), key=lambda kv: len(kv[0]), reverse=True
    ):
        pattern = re.compile(rf"\b{re.escape(term)}\b")
        tts_text = pattern.sub(replacement, tts_text)
    return normalize_whitespace(tts_text)


def synthesize_voiceover_sync(
    tts_text: str,
    output_mp3: Path,
    *,
    voice: str = "af_aoede",
    api_key: str | None = None,
) -> Path:
    """Call EasyVoice synchronous Kokoro-82M TTS endpoint (free-tier compatible)."""
    if len(tts_text) > EASYVOICE_MAX_CHARS_PER_DAY:
        raise ValueError(
            f"TTS text length {len(tts_text)} exceeds EasyVoice free daily limit ({EASYVOICE_MAX_CHARS_PER_DAY})."
        )
    key = api_key or os.environ.get("EASYVOICE_API_KEY", "").strip()
    if not key:
        raise RuntimeError("EASYVOICE_API_KEY is not set.")

    payload = {
        "model": "kokoro-82m",
        "input": tts_text,
        "voice": voice,
        "response_format": "mp3",
    }
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    resp = request_with_backoff(
        "POST",
        EASYVOICE_SYNC_ENDPOINT,
        headers=headers,
        json=payload,
        timeout_sec=60,
    )
    if resp.status_code >= 400:
        raise RuntimeError(
            f"EasyVoice sync TTS failed HTTP {resp.status_code}: {resp.text[:300]}"
        )

    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    output_mp3.write_bytes(resp.content)
    if output_mp3.stat().st_size == 0:
        raise RuntimeError("EasyVoice returned empty audio payload.")
    return output_mp3


def decode_audio_to_16k_mono(audio_path: Path, wav_out: Path) -> tuple[np.ndarray, float]:
    """Decode MP3/WAV to normalized 16 kHz mono float32 waveform and return duration."""
    if audio_path.suffix.lower() != ".wav":
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(audio_path),
            "-ar",
            "16000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(wav_out),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        target_wav = wav_out
    else:
        target_wav = audio_path

    with wave.open(str(target_wav), "rb") as wf:
        sr = wf.getframerate()
        channels = wf.getnchannels()
        n_frames = wf.getnframes()
        pcm = np.frombuffer(wf.readframes(n_frames), dtype=np.int16).astype(np.float32)

    if channels > 1:
        pcm = pcm.reshape(-1, channels).mean(axis=1)
    if sr != 16000:
        raise RuntimeError(f"Expected 16000 Hz WAV for Wav2Vec2, got {sr} Hz.")

    waveform = pcm / 32768.0
    duration_sec = len(waveform) / 16000.0
    return waveform, duration_sec


def _log_softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=-1, keepdims=True)
    return shifted - np.log(np.sum(np.exp(shifted), axis=-1, keepdims=True))


def _prepare_word_tokens(
    words: list[str], vocab: dict[str, int]
) -> tuple[list[int], list[tuple[int, int, str]]]:
    """Convert display words into CTC token IDs and record token span per word."""
    delimiter_id = vocab.get("|", 4)
    tokens: list[int] = []
    word_spans: list[tuple[int, int, str]] = []

    for w_idx, raw_word in enumerate(words):
        cleaned = re.sub(r"[^A-Z']", "", raw_word.upper())
        if not cleaned:
            cleaned = "A"
        start_tok = len(tokens)
        for ch in cleaned:
            if ch in vocab:
                tokens.append(int(vocab[ch]))
        if len(tokens) == start_tok:
            tokens.append(int(vocab.get("A", 7)))
        end_tok = len(tokens)
        word_spans.append((start_tok, end_tok, raw_word))
        if w_idx < len(words) - 1:
            tokens.append(int(delimiter_id))

    return tokens, word_spans


def ctc_viterbi_align(
    log_probs: np.ndarray,
    tokens: list[int],
    *,
    blank_id: int = 0,
) -> list[tuple[int, int, int, float]]:
    """Run CTC Viterbi forced alignment over (T, V) log-probabilities."""
    num_frames = log_probs.shape[0]
    num_tokens = len(tokens)
    if num_tokens == 0 or num_frames == 0:
        raise ValueError("Empty log_probs or target tokens for forced alignment.")

    # Pad blank-interleaved or direct CTC trellis: standard torchaudio trellis
    trellis = np.full((num_frames, num_tokens), -np.inf, dtype=np.float64)
    trellis[0, 0] = log_probs[0, tokens[0]]

    for t in range(1, num_frames):
        stay = trellis[t - 1] + log_probs[t, blank_id]
        advance = np.full(num_tokens, -np.inf, dtype=np.float64)
        advance[1:] = trellis[t - 1, :-1] + log_probs[t, np.array(tokens[1:])]
        # Allow repeating same token or staying via blank transition
        trellis[t] = np.maximum(stay, advance)

    # Backtrack from the final token at frame T-1
    t = num_frames - 1
    j = num_tokens - 1
    path: list[tuple[int, int, float]] = []
    while t >= 0:
        prob = float(np.exp(log_probs[t, tokens[j]]))
        path.append((j, t, prob))
        if j == 0:
            t -= 1
            continue
        if t == 0:
            break
        stay_score = trellis[t - 1, j] + log_probs[t, blank_id]
        adv_score = trellis[t - 1, j - 1] + log_probs[t, tokens[j]]
        if adv_score >= stay_score:
            j -= 1
        t -= 1
    path.reverse()

    # Merge contiguous frames belonging to each token index j
    token_segments: list[tuple[int, int, int, float]] = []
    cur_j, cur_start, prob_sum, count = path[0][0], path[0][1], path[0][2], 1
    for j_idx, frame_idx, p in path[1:]:
        if j_idx == cur_j:
            prob_sum += p
            count += 1
        else:
            token_segments.append((cur_j, cur_start, frame_idx, prob_sum / count))
            cur_j, cur_start, prob_sum, count = j_idx, frame_idx, p, 1
    token_segments.append((cur_j, cur_start, path[-1][1] + 1, prob_sum / count))
    return token_segments


def align_with_wav2vec2_onnx(
    waveform: np.ndarray,
    duration_sec: float,
    narration_segments: list[dict[str, Any]],
    *,
    model_name: str = ALIGNMENT_MODEL_NAME,
    hf_repo: str = ALIGNMENT_HF_REPO,
) -> dict[str, Any]:
    """Run CPU ONNX Runtime Wav2Vec2 inference and produce word & sentence alignment."""
    assert_commercial_alignment_model(model_name, hf_repo)

    model_path = hf_hub_download(repo_id=hf_repo, filename="onnx/model.onnx")
    vocab_path = hf_hub_download(repo_id=hf_repo, filename="vocab.json")
    vocab: dict[str, int] = load_json(vocab_path)
    blank_id = int(vocab.get("<pad>", 0))

    norm_wave = (waveform - np.mean(waveform)) / np.sqrt(np.var(waveform) + 1e-7)
    input_values = np.expand_dims(norm_wave, axis=0).astype(np.float32)

    session = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
    input_name = session.get_inputs()[0].name
    logits = session.run(None, {input_name: input_values})[0]  # [1, frames, vocab]
    log_probs = _log_softmax(logits[0])
    num_frames = log_probs.shape[0]
    frame_dur = duration_sec / max(num_frames, 1)

    display_words: list[str] = []
    seg_word_ranges: list[tuple[int, int, int, str]] = []
    for seg in narration_segments:
        seg_text = normalize_whitespace(seg.get("text", ""))
        seg_words = seg_text.split()
        start_w = len(display_words)
        display_words.extend(seg_words)
        end_w = len(display_words)
        seg_word_ranges.append((int(seg["segment_index"]), start_w, end_w, seg_text))

    tokens, word_spans = _prepare_word_tokens(display_words, vocab)
    token_segments = ctc_viterbi_align(log_probs, tokens, blank_id=blank_id)
    seg_by_tok_idx = {tok_idx: (f0, f1, sc) for tok_idx, f0, f1, sc in token_segments}

    word_alignments: list[dict[str, Any]] = []
    for tok_start, tok_end, word_str in word_spans:
        f_starts = [seg_by_tok_idx[k][0] for k in range(tok_start, tok_end) if k in seg_by_tok_idx]
        f_ends = [seg_by_tok_idx[k][1] for k in range(tok_start, tok_end) if k in seg_by_tok_idx]
        scores = [seg_by_tok_idx[k][2] for k in range(tok_start, tok_end) if k in seg_by_tok_idx]
        s_sec = round((min(f_starts) if f_starts else 0) * frame_dur, 3)
        e_sec = round((max(f_ends) if f_ends else 1) * frame_dur, 3)
        if e_sec <= s_sec:
            e_sec = round(s_sec + 0.08, 3)
        word_alignments.append(
            {
                "word": word_str,
                "start": s_sec,
                "end": min(round(duration_sec, 3), e_sec),
                "score": round(float(np.mean(scores)) if scores else 0.0, 4),
            }
        )

    sentence_alignments: list[dict[str, Any]] = []
    for seg_idx, w0, w1, seg_text in seg_word_ranges:
        slice_words = word_alignments[w0:w1]
        s_sec = slice_words[0]["start"] if slice_words else 0.0
        e_sec = slice_words[-1]["end"] if slice_words else 0.0
        sentence_alignments.append(
            {
                "segment_index": seg_idx,
                "text": seg_text,
                "start": s_sec,
                "end": e_sec,
            }
        )

    return {
        "alignment_model": model_name,
        "hf_repo": hf_repo,
        "license": ALIGNMENT_LICENSE,
        "audio_duration_sec": round(duration_sec, 3),
        "words": word_alignments,
        "sentences": sentence_alignments,
    }


def _ass_timestamp(sec: float) -> str:
    total_cs = max(0, int(round(sec * 100)))
    cs = total_cs % 100
    total_s = total_cs // 100
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_ass_subtitles(
    word_alignments: list[dict[str, Any]], style_guide: dict[str, Any]
) -> str:
    """Generate 3-4 word bold centered ASS captions in the YouTube Shorts safe zone."""
    cap = style_guide["captions_ass"]
    vid = style_guide["video"]
    chunk_size = max(3, min(4, int(cap.get("words_per_chunk", 3))))

    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {vid['width']}\n"
        f"PlayResY: {vid['height']}\n"
        "WrapStyle: 2\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: ShortsMain,{cap['font_name']},{cap['font_size']},{cap['primary_colour']},"
        f"{cap['secondary_colour']},{cap['outline_colour']},{cap['back_colour']},"
        f"{cap['bold']},0,0,0,100,100,0,0,1,{cap['outline']},{cap['shadow']},"
        f"{cap['alignment']},{cap['margin_l']},{cap['margin_r']},{cap['margin_v']},1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )

    lines: list[str] = [header]
    for i in range(0, len(word_alignments), chunk_size):
        chunk = word_alignments[i : i + chunk_size]
        if not chunk:
            continue
        start_str = _ass_timestamp(chunk[0]["start"])
        end_str = _ass_timestamp(max(chunk[-1]["end"], chunk[0]["start"] + 0.12))
        text_line = " ".join(w["word"] for w in chunk).replace("\n", " ")
        lines.append(f"Dialogue: 0,{start_str},{end_str},ShortsMain,,0,0,0,,{text_line}\n")
    return "".join(lines)


def build_prompts_markdown(storyboard: dict[str, Any], alignment: dict[str, Any]) -> str:
    """Create copy-pasteable Google Flow Veo 3.1 Lite 4-clip prompt sheet + QC checklist."""
    total_veo = sum(int(c["duration_sec"]) for c in storyboard["veo_clips"])
    credits_used = len(storyboard["veo_clips"]) * 10
    lines = [
        f"# Google Flow Veo 3.1 Lite Prompt Sheet — `{storyboard['project_id']}`\n",
        f"**Topic:** {storyboard['topic_title']}  ",
        f"**Voiceover Runtime:** {alignment['audio_duration_sec']:.2f}s | "
        f"**Primary Veo Budget:** {len(storyboard['veo_clips'])} clips / {total_veo}s total "
        f"({credits_used}/50 daily free credits used; **10 credits reserved for 1 retry**).\n",
        "> **Peak-Hour Note:** Avoid running Google Flow between **14:00–17:00 UTC (7:30 PM–10:30 PM IST)** to prevent free-tier peak lockouts.\n",
        "## Global Generation Settings\n",
        "- Model: **Veo 3.1 Lite (720p)**\n",
        "- Aspect Ratio: **9:16 Portrait**\n",
        "- Audio Rule: **3D Sound Effects / Ambience ONLY — ZERO spoken dialogue, ZERO narration**\n",
        "- Text Rule: **NO on-screen text, labels, or subtitles inside generated video**\n",
        "- Save outputs to Google Drive folder: `/Shorts/" + storyboard["project_id"] + "/clips/` as `clip_01.mp4` .. `clip_04.mp4`\n",
        "\n## Prompts\n",
    ]
    for clip in storyboard["veo_clips"]:
        cid = clip["clip_id"]
        lines.extend(
            [
                f"### `{cid}.mp4` — Target Duration: **{clip['duration_sec']}s** (`9:16` Portrait)\n",
                "```text\n",
                f"{clip['prompt'].strip()} | 9:16 vertical 3D educational animation, clean cinematic lighting, NO text or watermarks, realistic 3D sound effects and ambient foley ONLY, zero spoken words.\n",
                "```\n",
            ]
        )
    lines.extend(
        [
            "\n## Human QC Checklist Before Running Workflow 02\n",
            "- [ ] All 4 files named exactly `clip_01.mp4`, `clip_02.mp4`, `clip_03.mp4`, `clip_04.mp4`\n",
            "- [ ] All 4 clips are vertical portrait (`height > width`)\n",
            "- [ ] Zero AI-generated speech or gibberish vocals in any clip\n",
            "- [ ] Zero garbled AI text overlays inside the video frames\n",
            "- [ ] Uploaded to Google Drive `/Shorts/" + storyboard["project_id"] + "/clips/`\n",
        ]
    )
    return "".join(lines)


def run_voice_and_alignment(config_dir: Path, work_dir: Path) -> dict[str, Any]:
    """Synthesize Kokoro voiceover, run ONNX alignment, and assemble production pack."""
    script_draft = load_json(work_dir / "script_draft.json")
    storyboard = load_json(work_dir / "storyboard.json")
    pron_dict = load_json(config_dir / "pronunciation_dict.json")
    style_guide = load_json(config_dir / "style_guide.json")

    clean_script = script_draft["script_text"]
    tts_text = apply_pronunciation_dict(clean_script, pron_dict)

    mp3_path = work_dir / "voiceover.mp3"
    wav_tmp = work_dir / "_voiceover_16k.wav"
    synthesize_voiceover_sync(tts_text, mp3_path)
    waveform, duration_sec = decode_audio_to_16k_mono(mp3_path, wav_tmp)
    if wav_tmp.exists():
        wav_tmp.unlink()

    alignment = align_with_wav2vec2_onnx(
        waveform,
        duration_sec,
        script_draft["narration_segments"],
        model_name=ALIGNMENT_MODEL_NAME,
        hf_repo=ALIGNMENT_HF_REPO,
    )
    save_json(work_dir / "alignment.json", alignment)

    # Bind exact aligned timestamps onto storyboard visual_timeline entries.
    sent_by_idx = {s["segment_index"]: s for s in alignment["sentences"]}
    for item in storyboard.get("visual_timeline", []):
        seg_info = sent_by_idx.get(item.get("segment_index"))
        if seg_info:
            item["start_sec"] = seg_info["start"]
            item["end_sec"] = seg_info["end"]
    save_json(work_dir / "storyboard.json", storyboard)

    ass_content = build_ass_subtitles(alignment["words"], style_guide)
    (work_dir / "captions.ass").write_text(ass_content, encoding="utf-8")

    prompts_md = build_prompts_markdown(storyboard, alignment)
    (work_dir / "prompts_for_flow.md").write_text(prompts_md, encoding="utf-8")

    pack_files = [
        "fact_check.json",
        "script_draft.json",
        "storyboard.json",
        "voiceover.mp3",
        "alignment.json",
        "captions.ass",
        "prompts_for_flow.md",
    ]
    checksums = {
        fname: sha256_file(work_dir / fname)
        for fname in pack_files
        if (work_dir / fname).exists()
    }
    manifest = {
        "project_id": script_draft["project_id"],
        "topic_title": script_draft["topic_title"],
        "workflow_run_id": os.environ.get("GITHUB_RUN_ID", "local-dry-run"),
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "audio_duration_sec": alignment["audio_duration_sec"],
        "tts_provider": "easyvoice-sync-kokoro-82m",
        "alignment_model": ALIGNMENT_MODEL_NAME,
        "alignment_license": ALIGNMENT_LICENSE,
        "checksums": checksums,
    }
    save_json(work_dir / "manifest.json", manifest)
    print(f"[INFO] Voiceover ({duration_sec:.2f}s), alignment, captions.ass, and manifest.json ready.")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 04: Sync TTS + ONNX Alignment")
    parser.add_argument("--config-dir", type=Path, default=Path("config"))
    parser.add_argument("--work-dir", type=Path, default=Path("work"))
    args = parser.parse_args()
    run_voice_and_alignment(args.config_dir, args.work_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
