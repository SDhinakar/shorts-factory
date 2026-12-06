"""Derive timeline.json, src/timeline.js, src/karaoke.js, and out/cues.json strictly from voices/dur.json."""
import difflib
import json
import os
import re
from faster_whisper import WhisperModel

HERE = os.path.dirname(os.path.abspath(__file__))
LINES_PATH = os.path.join(HERE, "lines.json")
DUR_PATH = os.path.join(HERE, "voices", "dur.json")

lines_data = json.load(open(LINES_PATH, encoding="utf-8"))
dur_map = json.load(open(DUR_PATH, encoding="utf-8"))

# Display strings preserving clean numerals matching spoken audio 1-to-1
DISPLAY_MAP = {
    "l1": "At 1,300 feet, 600 pounds per square inch crushes this hatch.",
    "l2": "You'd assume heavy bolts fight back the ocean. Under crushing depth, they carry zero load.",
    "l3": "Look inside this cutaway. The hull opening forms a beveled titanium cone, wider outside than inside.",
    "l4": "Sea pressure rams the tapered lid into its rubber seal. Deeper water builds a stronger lock.",
    "l5": "Turning crushing force into an unbreakable seal, down at 1,300 feet.",
}

LEAD_IN = 0.08
GAP = 0.14
TAIL = 0.16

beat_meta = {
    "l1": {"role": "threat", "index": "01", "metric": "600 PSI · 1,300 FT", "title": "OCEAN CRUSH LOAD", "spec": "ZERO BOLT LOAD AT DEPTH", "anchor": "hatchTop"},
    "l2": {"role": "assumption", "index": "02", "metric": "0 LBS", "title": "LOCKING BOLT TENSION", "spec": "BOLTS UNLOADED UNDER PRESSURE", "anchor": "bolts"},
    "l3": {"role": "cutaway", "index": "03", "metric": "14° BEVEL", "title": "TITANIUM CONE SEAT", "spec": "OUTER 720 MM > INNER 600 MM", "anchor": "coneSeat"},
    "l4": {"role": "vectors", "index": "04", "metric": "180,000+ LBS", "title": "HYDROSTATIC WEDGE SEAL", "spec": "O-RING COMPRESSED DEEPER", "anchor": "sealRing"},
    "l5": {"role": "loop", "index": "05", "metric": "SELF-SEALED", "title": "DEPTH-LOCKED HULL", "spec": "STRONGER EVERY FOOT DOWN", "anchor": "hatchCone"},
}

cursor = LEAD_IN
voice_lines = []
secs = []
for i, ln in enumerate(lines_data):
    lid = ln["id"]
    wdur = float(dur_map[lid])
    t0 = round(cursor, 3)
    t1 = round(cursor + wdur, 3)
    sec_start = 0.0 if i == 0 else round(cursor - GAP * 0.5, 3)
    disp = DISPLAY_MAP[lid]
    voice_lines.append({"id": lid, "t0": t0, "t1": t1, "dur": wdur, "text": disp})
    secs.append({"id": beat_meta[lid]["role"], "t": sec_start, "beat": lid})
    cursor = t1 + GAP

DUR = round(voice_lines[-1]["t1"] + TAIL, 2)
for i in range(len(secs)):
    nxt = secs[i + 1]["t"] if i + 1 < len(secs) else DUR
    secs[i]["dur"] = round(nxt - secs[i]["t"], 3)

model = WhisperModel("base.en", device="cpu", compute_type="int8")

def align_words(display_words, whisper_words):
    w_flat, w_map = [], []
    for wi, w in enumerate(whisper_words):
        toks = re.findall(r"[a-z0-9]+", w["word"].lower()) or [w["word"].lower().strip()]
        for tok in toks:
            w_flat.append(tok)
            w_map.append(wi)

    d_flat, d_map = [], []
    for idx, dw in enumerate(display_words):
        base = dw.strip(",.:;!?")
        if base == "1,300":
            sub = ["1", "300"] if "300" in w_flat else ["thirteen", "hundred"]
        elif base == "600":
            sub = ["600"] if "600" in w_flat else ["six", "hundred"]
        else:
            sub = re.findall(r"[a-z0-9]+", dw.lower().replace("'", ""))
        for s in sub:
            d_flat.append(s)
            d_map.append(idx)

    sm = difflib.SequenceMatcher(None, d_flat, w_flat, autojunk=False)
    disp_spans = [[] for _ in display_words]
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("equal", "replace"):
            cd, cw = i2 - i1, j2 - j1
            for k in range(cd):
                dk = d_map[i1 + k]
                if cw > 0:
                    ws = w_map[j1 + min(cw - 1, (k * cw) // cd)]
                    we = w_map[j1 + min(cw - 1, ((k + 1) * cw - 1) // cd)]
                    disp_spans[dk].append((whisper_words[ws]["start"], whisper_words[we]["end"]))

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
            t1 = min(total_end, t0 + 0.16)
        t0 = max(last_t, t0)
        t1 = max(t0 + 0.06, t1)
        last_t = t1
        out.append({"text": dw, "t0": round(t0, 3), "t1": round(t1, 3)})
    return out


def chunk_words(aligned):
    chunks = []
    i, n = 0, len(aligned)
    while i < n:
        rem = n - i
        if rem <= 4:
            take = rem
        elif rem == 5:
            take = 3
        else:
            take = 3
            for k in (3, 2, 4):
                if i + k <= n and re.search(r"[,.:;?!]$", aligned[i + k - 1]["text"]):
                    if n - (i + k) != 1:
                        take = k
                        break
            if n - (i + take) == 1:
                take = 2
        grp = aligned[i : i + take]
        chunks.append({"t0": grp[0]["t0"], "t1": grp[-1]["t1"], "words": grp})
        i += take
    return chunks


all_chunks, cues_out = [], []
for vl in voice_lines:
    vid, offset = vl["id"], vl["t0"]
    wav_path = os.path.join(HERE, "voices", f"{vid}.wav")
    segs, _ = model.transcribe(wav_path, language="en", word_timestamps=True, beam_size=5)
    w_words = [
        {"word": w.word.strip(), "start": float(w.start) + offset, "end": float(w.end) + offset}
        for s in segs
        for w in (s.words or [])
    ]
    aligned = align_words(vl["text"].split(), w_words)
    line_chunks = chunk_words(aligned)
    for idx, ch in enumerate(line_chunks):
        if idx + 1 < len(line_chunks):
            ch["t1"] = round(min(line_chunks[idx + 1]["t0"] - 0.01, ch["t1"] + 0.12), 3)
        else:
            ch["t1"] = round(min(vl["t1"], ch["t1"] + 0.08), 3)
        ws = ch["words"]
        for wi in range(len(ws) - 1):
            if ws[wi]["t1"] < ws[wi + 1]["t0"]:
                ws[wi]["t1"] = ws[wi + 1]["t0"]
        all_chunks.append(ch)
        cues_out.append({"t0": ch["t0"], "t1": ch["t1"], "text": " ".join(w["text"] for w in ws)})

callouts = []
for i, vl in enumerate(voice_lines):
    m = beat_meta[vl["id"]]
    t_start = secs[i]["t"] if i > 0 else 0.08
    t_end = round((secs[i + 1]["t"] - 0.05) if i + 1 < len(secs) else (DUR - 0.10), 3)
    callouts.append({
        "id": f"c{i+1}",
        "index": m["index"],
        "metric": m["metric"],
        "title": m["title"],
        "spec": m["spec"],
        "t0": round(max(0.08, t_start), 3),
        "t1": t_end,
        "anchor": m["anchor"],
        "colX": 72,
        "colY": 200,
    })

dim_cues = [
    {
        "id": "d1",
        "label": "OUTER DIAM: 720 MM · INNER: 600 MM (14° CONE)",
        "t0": round(secs[2]["t"] + 0.45, 3),
        "t1": round(secs[3]["t"] - 0.15, 3),
    },
    {
        "id": "d2",
        "label": "O-RING SQUEEZE: +35% DEPTH COMPRESSION",
        "t0": round(secs[3]["t"] + 0.35, 3),
        "t1": round(secs[4]["t"] - 0.15, 3),
    },
]

timeline_doc = {
    "dur": DUR,
    "fps": 24,
    "bpm": 124,
    "secs": secs,
    "voice_lines": voice_lines,
    "callouts": callouts,
    "dimension_cues": dim_cues,
}
with open(os.path.join(HERE, "timeline.json"), "w", encoding="utf-8") as f:
    json.dump(timeline_doc, f, indent=2)

os.makedirs(os.path.join(HERE, "src"), exist_ok=True)
with open(os.path.join(HERE, "src", "timeline.js"), "w", encoding="utf-8") as f:
    f.write(f"// Auto-generated from voices/dur.json ({DUR:.2f}s, 24 fps, 1080x1920)\n")
    f.write(f"export const DUR = {DUR};\nexport const FPS = 24;\nexport const BPM = 124;\n\n")
    f.write(f"export const SECS = {json.dumps(secs, indent=2)};\n\n")
    f.write(f"export const VOICE_LINES = {json.dumps(voice_lines, indent=2)};\n\n")
    f.write(f"export const CALLOUTS = {json.dumps(callouts, indent=2)};\n\n")
    f.write(f"export const DIMENSION_CUES = {json.dumps(dim_cues, indent=2)};\n")

with open(os.path.join(HERE, "src", "karaoke.js"), "w", encoding="utf-8") as f:
    f.write("// Auto-generated word-for-word 2-4 word Shorts karaoke chunks (faster-whisper base.en int8)\n")
    f.write(f"export const KARAOKE_CHUNKS = {json.dumps(all_chunks, indent=2)};\n")

os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
with open(os.path.join(HERE, "out", "cues.json"), "w", encoding="utf-8") as f:
    json.dump(cues_out, f, indent=2)

print(f"DUR={DUR:.2f}s | {len(all_chunks)} karaoke chunks")
for vl in voice_lines:
    print(f"  {vl['id']}: {vl['t0']:.2f}s -> {vl['t1']:.2f}s")
for c in cues_out:
    print(f"  {c['t0']:6.2f} -> {c['t1']:6.2f} | {c['text']}")
