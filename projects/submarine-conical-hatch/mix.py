"""Audio mix for submarine-conical-hatch: offline Kokoro am_michael voice + hydro-seal foley + 124 BPM score."""
import json
import os
import sys

import numpy as np
import soundfile as sf
import soxr
from scipy.ndimage import uniform_filter1d

LIB = os.environ.get("LIB", r"C:\Users\dhina\lemo-opuscar")
sys.path.insert(0, LIB)
from core.audio import sfx  # noqa: E402

SR = sfx.SR  # 48000 Hz
HERE = os.path.dirname(os.path.abspath(__file__))

tl = json.load(open(os.path.join(HERE, "timeline.json"), encoding="utf-8"))
events_data = json.load(open(os.path.join(HERE, "events.json"), encoding="utf-8"))
DUR = float(events_data["dur"])
EV = events_data.get("ev", [])
SECS = tl["secs"]
N = int(round(DUR * SR))


def mallet_note(freq, dur=0.34, v=0.5, bright=0.40):
    tt = sfx.t_(dur)
    env = (1.0 - np.exp(-tt / 0.005)) * np.exp(-tt / (0.12 + 0.18 * bright))
    sig = (
        np.sin(2 * np.pi * freq * tt)
        + bright * 0.30 * np.sin(2 * np.pi * freq * 2.0 * tt) * np.exp(-tt / 0.08)
        + bright * 0.12 * np.sin(2 * np.pi * freq * 3.98 * tt) * np.exp(-tt / 0.04)
    )
    return sfx.norm(sig * env) * v


def hull_seal_thud(v=0.9):
    """Deep underwater pressure seating thud + titanium ring."""
    d = 0.36
    tt = sfx.t_(d)
    low = sfx.thump(1.0, f=52)
    ping = np.sin(2 * np.pi * 620 * tt) * sfx.env_exp(d, 0.08) * 0.35
    out = np.zeros_like(tt)
    out[: min(len(out), len(low))] += low[: min(len(out), len(low))]
    out += ping
    return sfx.norm(out) * v


# 1. Voice Bus (synced to timeline.json derived from dur.json)
voice_bus = np.zeros((N, 2), dtype=np.float32)
voice_env = np.zeros(N, dtype=np.float32)
voices_dir = os.path.join(HERE, "voices")

for vl in tl["voice_lines"]:
    wav_path = os.path.join(voices_dir, f"{vl['id']}.wav")
    audio, file_sr = sf.read(wav_path, dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if file_sr != SR:
        audio = soxr.resample(audio, file_sr, SR).astype(np.float32)
    audio = sfx.hp(audio, 75)
    audio = sfx.compress(audio, thr=0.18, ratio=3.5, att=0.004, rel=0.09)
    rms = float(np.sqrt(np.mean(audio**2)) + 1e-9)
    audio = audio * (0.20 / rms)
    t0 = float(vl["t0"])
    sfx.add(voice_bus, audio, t0, gain=1.0, pan=0.0)

    s_idx = int(t0 * SR)
    e_idx = min(N, s_idx + len(audio))
    if e_idx > s_idx:
        voice_env[s_idx:e_idx] = np.maximum(voice_env[s_idx:e_idx], np.abs(audio[: e_idx - s_idx]))

duck_curve = uniform_filter1d(voice_env, size=int(0.16 * SR))
duck_gain = np.clip(1.0 - 2.6 * duck_curve, 0.28, 1.0)

# 2. Deep Sonar Sub-Bass + Pulse Score (124 BPM)
music_bus = np.zeros((N, 2), dtype=np.float32)
step_dt = 60.0 / 124.0 / 2.0
arp_freqs = [261.63, 311.13, 392.00, 466.16, 392.00, 311.13, 349.23, 293.66]
bass_roots = {0: 65.41, 4: 65.41, 8: 58.27, 12: 65.41, 16: 77.78, 20: 65.41, 24: 65.41}

cut_starts = [s["t"] for s in SECS[1:]]
for step_idx in range(int(DUR / step_dt)):
    t_step = step_idx * step_dt
    if any(abs(t_step - cs) < 0.14 for cs in cut_starts) or t_step >= DUR - 0.35:
        continue
    note_f = arp_freqs[step_idx % len(arp_freqs)]
    pan = -0.24 if step_idx % 2 == 0 else 0.24
    m = mallet_note(note_f, dur=0.28, v=0.24, bright=0.32 if t_step < 10.5 else 0.50)
    sfx.add(music_bus, m, t_step, gain=0.45, pan=pan)
    if step_idx % 4 == 0:
        b_freq = max(58.0, bass_roots.get((int(t_step) // 2) * 2, 65.41))
        b = mallet_note(b_freq, dur=0.52, v=0.38, bright=0.14)
        sfx.add(music_bus, b, t_step, gain=0.42, pan=0.0)

amb = sfx.lp(sfx.brown(DUR), 220) * 0.025
sfx.add(music_bus, amb, 0.0, gain=1.0, pan=0.0)

music_bus = sfx.hp(music_bus, 40)
music_bus[:, 0] *= duck_gain
music_bus[:, 1] *= duck_gain

# 3. Mechanical Foley & Scene-Cut Impacts
foley_bus = np.zeros((N, 2), dtype=np.float32)
for ev in EV:
    et = float(ev["t"])
    etype = ev["type"]
    pan = float(ev.get("pan", 0.0))
    gain = float(ev.get("gain", 0.75))
    if etype == "whoosh":
        snd = sfx.whoosh(0.36, 0.80)
    elif etype == "impact":
        sub = sfx.thump(0.85, f=55)
        hit = sfx.clack(0.95, 0.45)
        out = sub.copy()
        out[: min(len(out), len(hit))] += hit[: min(len(out), len(hit))] * 0.42
        snd = sfx.norm(out) * 0.88
    elif etype == "boltTick":
        snd = sfx.click(1.05, 0.80)
    elif etype == "ping":
        snd = mallet_note(1318.5, dur=0.45, v=0.70, bright=0.75)
    elif etype == "sealThud":
        snd = hull_seal_thud(0.92)
    else:
        continue
    sfx.add(foley_bus, snd, et, gain=gain * 0.44, pan=pan)

foley_bus = sfx.hp(foley_bus, 36)

mix = voice_bus * 1.0 + music_bus * 0.50 + foley_bus * 0.88
mix[:, 0] = sfx.limit(mix[:, 0], ceil=0.88)
mix[:, 1] = sfx.limit(mix[:, 1], ceil=0.88)

os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
out_wav = os.path.join(HERE, "out", "mix.wav")
sf.write(out_wav, mix, SR, subtype="PCM_24")
print(f"wrote {out_wav} ({DUR:.2f}s @ {SR} Hz)")
