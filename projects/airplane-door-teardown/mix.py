"""Audio mix for airplane-door-teardown: human neural voice + mechanical foley + 120 BPM mallet score."""
import json
import os
import sys

import numpy as np
import soundfile as sf
import soxr

LIB = os.environ.get("LIB", os.path.expanduser("~/lemo-opuscar"))
sys.path.insert(0, LIB)
from core.audio import sfx  # noqa: E402

SR = sfx.SR  # 48000 Hz
HERE = os.path.dirname(os.path.abspath(__file__))

events_data = json.load(open(os.path.join(HERE, "events.json"), encoding="utf-8"))
DUR = float(events_data["dur"])
EV = events_data.get("ev", [])
N = int(round(DUR * SR))

# Voice line cue windows (must match src/timeline.js & voices/dur.json)
VOICE_CUES = [
    ("l1", 0.10),
    ("l2", 6.08),
    ("l3", 11.82),
    ("l4", 18.12),
]


def mallet_note(freq, dur=0.35, v=0.5, bright=0.4):
    """Tuned marimba/vibraphone hit with warm woody fundamental and clean harmonic decay."""
    tt = sfx.t_(dur)
    env = (1.0 - np.exp(-tt / 0.004)) * np.exp(-tt / (0.12 + 0.18 * bright))
    sig = (
        np.sin(2 * np.pi * freq * tt)
        + bright * 0.35 * np.sin(2 * np.pi * freq * 2.0 * tt) * np.exp(-tt / 0.08)
        + bright * 0.12 * np.sin(2 * np.pi * freq * 3.98 * tt) * np.exp(-tt / 0.04)
    )
    return sfx.norm(sig * env) * v


def metallic_clank(pitch=1.0, v=0.8):
    """Machined latch clank: short metallic ring + low thud."""
    d = 0.20
    tt = sfx.t_(d)
    ring = sum(
        a * np.sin(2 * np.pi * f * pitch * tt) * sfx.env_exp(d, tau)
        for f, a, tau in [(680, 0.6, 0.055), (1490, 0.45, 0.035), (2750, 0.25, 0.018)]
    )
    body = sfx.thump(0.7, f=88 * pitch)[: len(tt)]
    return sfx.norm(ring + body * 0.7) * v


def latch_glide(v=0.75):
    """Smooth pneumatic seal release + clean hinge glide."""
    d = 0.85
    air = sfx.bp(sfx.noise(d), 900, 3800) * sfx.env_exp(d, 0.22) * 0.45
    click = metallic_clank(1.25, 0.7)
    out = air.copy()
    out[: len(click)] += click * 0.6
    return sfx.norm(out) * v


# 1. Build Voice Bus
voice_bus = np.zeros((N, 2), dtype=np.float32)
voice_env = np.zeros(N, dtype=np.float32)
voices_dir = os.path.join(HERE, "voices")

for vid, start_t in VOICE_CUES:
    wav_path = os.path.join(voices_dir, f"{vid}.wav")
    if not os.path.exists(wav_path):
        raise FileNotFoundError(f"Missing synthesized voice line: {wav_path}")
    audio, file_sr = sf.read(wav_path, dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if file_sr != SR:
        audio = soxr.resample(audio, file_sr, SR).astype(np.float32)
    audio = sfx.hp(audio, 75)
    audio = sfx.compress(audio, thr=0.18, ratio=3.5, att=0.004, rel=0.09)
    rms = float(np.sqrt(np.mean(audio**2)) + 1e-9)
    audio = audio * (0.20 / rms)  # target ~ -14 dBFS RMS per line
    sfx.add(voice_bus, audio, start_t, gain=1.0, pan=0.0)

    s_idx = int(start_t * SR)
    e_idx = min(N, s_idx + len(audio))
    if e_idx > s_idx:
        voice_env[s_idx:e_idx] = np.maximum(voice_env[s_idx:e_idx], np.abs(audio[: e_idx - s_idx]))

# Smooth envelope for clean music ducking (~ -10 dB when speaking)
from scipy.ndimage import uniform_filter1d  # noqa: E402

duck_curve = uniform_filter1d(voice_env, size=int(0.18 * SR))
duck_gain = np.clip(1.0 - 2.6 * duck_curve, 0.30, 1.0)

# 2. Build 120 BPM Tuned Mallet & Sub-Bass Score (with two clean near-silences)
music_bus = np.zeros((N, 2), dtype=np.float32)
beat_dur = 0.50  # 120 BPM
arp_freqs = [293.66, 349.23, 440.00, 523.25, 440.00, 349.23, 392.00, 329.63]  # Dm9 / C feel
bass_roots = {0: 73.42, 4: 73.42, 8: 65.41, 12: 69.30, 16: 73.42, 20: 87.31, 22: 73.42}

for step_idx in range(int(DUR / 0.25)):
    t_step = step_idx * 0.25
    # Two near-silence breaths before explode (5.65-6.00s) and before ground drop (17.65-18.02s) + tight loop tail
    if (5.65 <= t_step <= 6.00) or (17.65 <= t_step <= 18.02) or t_step >= 22.95:
        continue
    note_f = arp_freqs[step_idx % len(arp_freqs)]
    pan = -0.25 if step_idx % 2 == 0 else 0.25
    m = mallet_note(note_f, dur=0.28, v=0.26, bright=0.35 if t_step < 10.5 else 0.55)
    sfx.add(music_bus, m, t_step, gain=0.45, pan=pan)
    if step_idx % 4 == 0:
        b_freq = max(65.0, bass_roots.get((int(t_step) // 2) * 2, 73.42))
        b = mallet_note(b_freq, dur=0.55, v=0.38, bright=0.15)
        sfx.add(music_bus, b, t_step, gain=0.40, pan=0.0)

# Subtle ambient cabin/studio room tone across entire track
amb = sfx.lp(sfx.brown(DUR), 280) * 0.025
sfx.add(music_bus, amb, 0.0, gain=1.0, pan=0.0)

music_bus = sfx.hp(music_bus, 44)
music_bus[:, 0] *= duck_gain
music_bus[:, 1] *= duck_gain

# 3. Build Mechanical Foley Bus from window.EV
foley_bus = np.zeros((N, 2), dtype=np.float32)
for ev in EV:
    et = float(ev["t"])
    etype = ev["type"]
    pan = float(ev.get("pan", 0.0))
    gain = float(ev.get("gain", 0.7))
    if etype == "kick":
        snd = sfx.thump(0.75, f=62)
    elif etype == "impact":
        # Subtle low-mid scene-cut impact punch + crisp transient tick
        sub = sfx.thump(0.85, f=58)
        hit = sfx.clack(0.95, 0.45)
        out = sub.copy()
        out[: min(len(out), len(hit))] += hit[: min(len(out), len(hit))] * 0.45
        snd = sfx.norm(out) * 0.90
    elif etype == "clank":
        snd = metallic_clank(1.0, 0.85)
    elif etype == "whoosh":
        snd = sfx.whoosh(0.38, 0.80)
    elif etype == "tick":
        snd = sfx.click(1.15, 0.75)
    elif etype == "ping":
        snd = mallet_note(1046.5, dur=0.45, v=0.65, bright=0.7)
    elif etype == "snap":
        snd = sfx.clack(1.1, 0.8)
    elif etype == "thud":
        snd = sfx.thump(0.85, f=75)
    elif etype == "latch":
        snd = metallic_clank(1.35, 0.85)
    elif etype == "glide":
        snd = latch_glide(0.8)
    else:
        continue
    sfx.add(foley_bus, snd, et, gain=gain * 0.42, pan=pan)

foley_bus = sfx.hp(foley_bus, 36)

# 4. Sum & Peak-Limit cleanly (mux.sh handles final two-pass -14 LUFS loudnorm)
mix = voice_bus * 1.0 + music_bus * 0.52 + foley_bus * 0.85
mix[:, 0] = sfx.limit(mix[:, 0], ceil=0.88)
mix[:, 1] = sfx.limit(mix[:, 1], ceil=0.88)

os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
out_wav = os.path.join(HERE, "out", "mix.wav")
sf.write(out_wav, mix, SR, subtype="PCM_24")
print(f"wrote {out_wav} ({DUR:.2f}s @ {SR} Hz)")
