"""Extract word-for-word timestamps from voices/*.wav via faster-whisper -> src/karaoke.js + out/cues.json."""
import difflib
import json
import os
import re
from faster_whisper import WhisperModel

HERE = os.path.dirname(os.path.abspath(__file__))

# Canonical spoken-to-display lines matching lines.json word-for-word
# (Only number formatting 35,000 / 20,000 / 10 condensed cleanly for readability while matching every spoken word)
CUE_STARTS = {
    "l1": 0.10,
    "l2": 6.08,
    "l3": 11.82,
    "l4": 18.12,
}

DISPLAY_TEXT = {
    "l1": "What happens if you try to open an airplane door at 35,000 feet? You'd think you'd get sucked out, until you see how it's built.",
    "l2": "Here's the secret: it's a giant tapered plug, wider than its own frame, just like a cork stuffed from the inside.",
    "l3": "Up there, over 20,000 pounds of cabin air pressure slams that plug door shut. Good luck out-muscling 10 tons!",
    "l4": "Only on the ground does the pressure drop to zero, and suddenly, one gentle pull swings the door right open.",
}

# Whisper normalization map for compound/digit equivalence
EXPAND = {
    "35,000": ["35,000", "thirty", "five", "thousand", "35000"],
    "20,000": ["20,000", "twenty", "thousand", "20000"],
    "10": ["10", "ten"],
    "out-muscling": ["out", "muscling", "outmuscling"],
}


def norm_tok(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def align_words(display_words, whisper_words):
    """Map each display word to exact [t0, t1] intervals from Whisper word timestamps."""
    flat_targets = []
    target_to_disp = []
    for idx, dw in enumerate(display_words):
        base = dw.strip(",.:;!?—-")
        alts = EXPAND.get(base)
        if alts and base in ("35,000", "20,000", "out-muscling"):
            # Expand expected spoken tokens if Whisper splits them
            if base == "35,000":
                parts = ["35", "000"]
            elif base == "20,000":
                parts = ["20", "000"]
            else:
                parts = ["out", "muscling"]
            for p in parts:
                flat_targets.append(p)
                target_to_disp.append(idx)
        else:
            nt = norm_tok(dw)
            if nt:
                flat_targets.append(nt)
                target_to_disp.append(idx)

    # Check whether Whisper emitted "35,000" as one token vs multiple
    w_norms = [norm_tok(w["word"]) for w in whisper_words]
    # Rebuild flat_targets matching actual Whisper numeric token style if needed
    # Use SequenceMatcher on characters/tokens
    w_flat = []
    w_map = []
    for wi, w in enumerate(whisper_words):
        toks = re.findall(r"[a-z0-9]+", w["word"].lower())
        if not toks:
            toks = [w["word"].lower().strip()]
        for t in toks:
            w_flat.append(t)
            w_map.append(wi)

    # Re-expand display words purely to lowercase alpha/num tokens
    d_flat = []
    d_map = []
    for idx, dw in enumerate(display_words):
        sub = re.findall(r"[a-z0-9']+", dw.lower().replace("'", ""))
        if dw.strip(",.:;!?") == "10" and "ten" in w_flat:
            sub = ["ten"]
        if dw.strip(",.:;!?") == "35,000" and "thirty" in w_flat:
            sub = ["thirty", "five", "thousand"]
        if dw.strip(",.:;!?") == "20,000" and "twenty" in w_flat:
            sub = ["twenty", "thousand"]
        for s in sub:
            d_flat.append(s)
            d_map.append(idx)

    sm = difflib.SequenceMatcher(None, d_flat, w_flat, autojunk=False)
    disp_spans = [[] for _ in display_words]
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("equal", "replace"):
            count_d = i2 - i1
            count_w = j2 - j1
            for k in range(count_d):
                dk = d_map[i1 + k]
                if count_w > 0:
                    wk_start = w_map[j1 + min(count_w - 1, (k * count_w) // count_d)]
                    wk_end = w_map[j1 + min(count_w - 1, ((k + 1) * count_w - 1) // count_d)]
                    disp_spans[dk].append((whisper_words[wk_start]["start"], whisper_words[wk_end]["end"]))

    # Fill any gaps monotonically
    out = []
    last_t = whisper_words[0]["start"] if whisper_words else 0.0
    total_end = whisper_words[-1]["end"] if whisper_words else 1.0
    for idx, dw in enumerate(display_words):
        spans = disp_spans[idx]
        if spans:
            t0 = min(s[0] for s in spans)
            t1 = max(s[1] for s in spans)
        else:
            t0 = last_t
            t1 = min(total_end, t0 + 0.18)
        t0 = max(last_t, t0)
        t1 = max(t0 + 0.06, t1)
        last_t = t1
        out.append({"text": dw, "t0": round(t0, 3), "t1": round(t1, 3)})
    return out


def chunk_words(aligned):
    """Split line words cleanly into 2-4 word dynamic Shorts karaoke chunks without 1-word orphans."""
    chunks = []
    i = 0
    n = len(aligned)
    while i < n:
        rem = n - i
        if rem <= 4:
            take = rem
        elif rem == 5:
            take = 3  # 3 + 2 (never 4 + 1)
        else:
            # Prefer phrase breaks at commas/colons/question marks inside size 2..4
            take = 3
            for k in (3, 2, 4):
                if i + k <= n and re.search(r"[,:;?!—]$", aligned[i + k - 1]["text"]):
                    if n - (i + k) != 1:
                        take = k
                        break
            if n - (i + take) == 1:
                take = 2
        grp = aligned[i : i + take]
        chunks.append({
            "t0": grp[0]["t0"],
            "t1": grp[-1]["t1"],
            "words": grp,
        })
        i += take
    return chunks


model = WhisperModel("base.en", device="cpu", compute_type="int8")
all_chunks = []
cues_out = []

for vid in ("l1", "l2", "l3", "l4"):
    offset = CUE_STARTS[vid]
    wav_path = os.path.join(HERE, "voices", f"{vid}.wav")
    segs, _ = model.transcribe(wav_path, language="en", word_timestamps=True, beam_size=5)
    w_words = []
    for seg in segs:
        for w in seg.words or []:
            w_words.append({
                "word": w.word.strip(),
                "start": float(w.start) + offset,
                "end": float(w.end) + offset,
            })

    d_words = DISPLAY_TEXT[vid].split()
    aligned = align_words(d_words, w_words)
    line_chunks = chunk_words(aligned)
    # Extend each chunk's end slightly up to next chunk's start (max +0.18s) so captions don't flicker mid-sentence
    for idx, ch in enumerate(line_chunks):
        if idx + 1 < len(line_chunks):
            ch["t1"] = round(min(line_chunks[idx + 1]["t0"] - 0.01, ch["t1"] + 0.16), 3)
        else:
            ch["t1"] = round(ch["t1"] + 0.12, 3)
        # Ensure each word spans seamlessly to next word inside the chunk
        ws = ch["words"]
        for wi in range(len(ws) - 1):
            if ws[wi]["t1"] < ws[wi + 1]["t0"]:
                ws[wi]["t1"] = ws[wi + 1]["t0"]
        all_chunks.append(ch)
        cues_out.append({
            "t0": ch["t0"],
            "t1": ch["t1"],
            "text": " ".join(w["text"] for w in ws),
        })

js_path = os.path.join(HERE, "src", "karaoke.js")
with open(js_path, "w", encoding="utf-8") as f:
    f.write("// Auto-generated word-for-word 2-4 word Shorts karaoke chunks (faster-whisper word timestamps)\n")
    f.write(f"export const KARAOKE_CHUNKS = {json.dumps(all_chunks, indent=2)};\n")

cues_path = os.path.join(HERE, "out", "cues.json")
os.makedirs(os.path.dirname(cues_path), exist_ok=True)
with open(cues_path, "w", encoding="utf-8") as f:
    json.dump(cues_out, f, indent=2)

for c in cues_out:
    print(f"{c['t0']:6.2f} -> {c['t1']:6.2f} | {c['text']}")
print(f"wrote {len(all_chunks)} chunks -> {js_path} (last end: {all_chunks[-1]['t1']:.3f}s)")
