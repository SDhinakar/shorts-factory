"""Offline lightweight int8 Kokoro ONNX voice synthesis -> voices/<id>.wav + voices/dur.json."""
import json
import os
import shutil
import sys
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get("LIB", r"C:\Users\dhina\lemo-opuscar")
MODEL = os.path.join(LIB, "models", "kokoro", "kokoro-v1.0.int8.onnx")
VOICES = os.path.join(LIB, "models", "kokoro", "voices-v1.0.bin")

if not (os.path.exists(MODEL) and os.path.exists(VOICES)):
    sys.exit(f"Missing Kokoro int8 model files in {os.path.dirname(MODEL)}")

# Guard espeak-ng path length <= 159 UTF-8 bytes
try:
    import espeakng_loader
    espeak_dir = os.path.realpath(espeakng_loader.get_data_path())
    if len(espeak_dir.encode("utf-8")) >= 160:
        short = os.path.realpath(os.path.join(os.path.expanduser("~"), ".cache", "lemo-opuscar", "espeak-ng-data"))
        stamp = os.path.join(short, ".source")
        if not (os.path.isdir(short) and os.path.exists(stamp) and open(stamp).read() == espeak_dir):
            shutil.rmtree(short, ignore_errors=True)
            shutil.copytree(espeak_dir, short)
            open(stamp, "w").write(espeak_dir)
        espeakng_loader.get_data_path = lambda: short
except Exception:
    pass

from kokoro_onnx import Kokoro  # noqa: E402

lines_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "lines.json")
out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "voices")

lines = json.load(open(lines_path, encoding="utf-8"))
kokoro = Kokoro(MODEL, VOICES)
avail = kokoro.get_voices()

for ln in lines:
    v = ln.get("voice", "am_michael")
    if v not in avail:
        sys.exit(f"Unknown voice '{v}'; available: {', '.join(avail)}")

os.makedirs(out_dir, exist_ok=True)
dur = {}
for ln in lines:
    audio, sr = kokoro.create(
        ln["text"],
        voice=ln.get("voice", "am_michael"),
        speed=float(ln.get("speed", 1.07)),
        lang=ln.get("lang", "en-us"),
    )
    peak = float(np.abs(audio).max()) if len(audio) else 0.0
    nz = np.where(np.abs(audio) > peak * 0.02)[0]
    if len(nz):
        audio = audio[max(0, int(nz[0]) - int(0.03 * sr)) : min(len(audio), int(nz[-1]) + int(0.08 * sr))]
    sf.write(os.path.join(out_dir, f"{ln['id']}.wav"), audio, sr)
    dur[ln["id"]] = round(len(audio) / sr, 3)
    print(f"{ln['id']} {dur[ln['id']]}s | {ln['text']}")

with open(os.path.join(out_dir, "dur.json"), "w", encoding="utf-8") as f:
    json.dump(dur, f, indent=2)
print("wrote", os.path.join(out_dir, "dur.json"))
