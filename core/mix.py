"""Reusable procedural mechanical foley & -14 LUFS bed builder for 3D cutaway Shorts."""
import json
import os
import sys

import numpy as np
import soundfile as sf
import soxr
from scipy.ndimage import uniform_filter1d

LIB = os.environ.get("LIB", r"C:\Users\dhina\lemo-opuscar")
if LIB not in sys.path:
    sys.path.insert(0, LIB)
from core.audio import sfx  # noqa: E402

SR = sfx.SR


def mallet_note(freq, dur=0.24, v=0.48, bright=0.45):
    tt = sfx.t_(dur)
    env = (1.0 - np.exp(-tt / 0.004)) * np.exp(-tt / (0.10 + 0.16 * bright))
    sig = (
        np.sin(2 * np.pi * freq * tt)
        + bright * 0.30 * np.sin(2 * np.pi * freq * 2.0 * tt) * np.exp(-tt / 0.07)
        + bright * 0.12 * np.sin(2 * np.pi * freq * 3.98 * tt) * np.exp(-tt / 0.04)
    )
    return sfx.norm(sig * env) * v


def mechanical_click(freq=1750, dur=0.14, v=0.90):
    """Crisp tactile detent click with tight sub transient."""
    tt = sfx.t_(dur)
    body = sfx.thump(0.55, f=78)
    ping = np.sin(2 * np.pi * freq * tt) * sfx.env_exp(dur, 0.018) * 0.65
    noise_tick = sfx.bp(sfx.noise(dur), 2200, 6200) * sfx.env_exp(dur, 0.010) * 0.45
    out = ping + noise_tick
    out[: min(len(out), len(body))] += body[: min(len(out), len(body))] * 0.45
    return sfx.norm(out) * v


def gear_snap(freq=1120, dur=0.26, v=0.96):
    """Punchy locking gear snap combining deep thump with metallic resonance."""
    tt = sfx.t_(dur)
    sub = sfx.thump(0.88, f=58)
    ring = (np.sin(2 * np.pi * freq * tt) + 0.4 * np.sin(2 * np.pi * freq * 1.52 * tt)) * sfx.env_exp(dur, 0.036) * 0.55
    out = ring.copy()
    out[: min(len(out), len(sub))] += sub[: min(len(out), len(sub))]
    return sfx.norm(out) * v


def metallic_clink(freq=2420, dur=0.22, v=0.84):
    """High-Q steel clink for cutaway transitions and mechanism hits."""
    tt = sfx.t_(dur)
    clink = (
        np.sin(2 * np.pi * freq * tt) * 0.55
        + np.sin(2 * np.pi * freq * 1.48 * tt) * 0.30
        + np.sin(2 * np.pi * freq * 2.13 * tt) * 0.15
    ) * sfx.env_exp(dur, 0.042)
    hit = sfx.clack(0.80, 0.38)
    out = clink.copy()
    out[: min(len(out), len(hit))] += hit[: min(len(out), len(hit))] * 0.35
    return sfx.norm(out) * v


def spring_release(dur=0.24, v=0.82):
    """Mechanical spring uncoil chirp and impact."""
    tt = sfx.t_(dur)
    sweep_f = 420 + 1400 * (tt / dur)
    chirp = np.sin(2 * np.pi * sweep_f * tt) * sfx.env_exp(dur, 0.065) * 0.55
    sub = sfx.thump(0.70, f=68)
    out = chirp.copy()
    out[: min(len(out), len(sub))] += sub[: min(len(out), len(sub))] * 0.50
    return sfx.norm(out) * v


def layer_beat_foley(foley_bus, secs, events=None, extra_handlers=None):
    """Layer crisp mechanical foley at beat transition timestamps plus explicit scene events."""
    extra_handlers = extra_handlers or {}
    # Procedural accent layer at every beat cut transition (Beat 2..5)
    beat_sounds = [
        lambda: mechanical_click(1800, 0.14, 0.85),
        lambda: metallic_clink(2450, 0.22, 0.82),
        lambda: gear_snap(1180, 0.26, 0.92),
        lambda: spring_release(0.24, 0.86),
    ]
    for idx, sec in enumerate(secs[1:]):
        t_cut = max(0.02, float(sec["t"]) - 0.04)
        sfx.add(foley_bus, sfx.whoosh(0.26, 0.72), t_cut, gain=0.34, pan=0.0)
        accent = beat_sounds[idx % len(beat_sounds)]()
        sfx.add(foley_bus, accent, float(sec["t"]) + 0.02, gain=0.36, pan=0.12 if idx % 2 else -0.12)

    for ev in events or []:
        et = float(ev["t"])
        etype = ev.get("type", "")
        pan = float(ev.get("pan", 0.0))
        gain = float(ev.get("gain", 0.75))
        if etype in extra_handlers:
            snd = extra_handlers[etype]()
        elif etype == "click":
            snd = mechanical_click()
        elif etype in ("snap", "lock", "deadlock", "shift"):
            snd = gear_snap()
        elif etype in ("clink", "impact"):
            snd = metallic_clink()
        elif etype in ("spring", "slide"):
            snd = spring_release()
        elif etype == "whoosh":
            snd = sfx.whoosh(0.30, 0.78)
        else:
            snd = mechanical_click(1550, 0.14, 0.78)
        sfx.add(foley_bus, snd, et, gain=gain * 0.46, pan=pan)

    return foley_bus


def build_short_mix(project_dir, bpm=128, arp_freqs=None, root_hz=65.41, extra_handlers=None):
    """Mix Kokoro voice bus + sidechain ducked pulse music + procedural mechanical beat foley to out/mix.wav."""
    here = os.path.abspath(project_dir)
    tl = json.load(open(os.path.join(here, "timeline.json"), encoding="utf-8"))
    events_data = json.load(open(os.path.join(here, "events.json"), encoding="utf-8"))
    dur = float(events_data["dur"])
    ev = events_data.get("ev", [])
    secs = tl["secs"]
    n_samples = int(round(dur * SR))

    voice_bus = np.zeros((n_samples, 2), dtype=np.float32)
    voice_env = np.zeros(n_samples, dtype=np.float32)
    voices_dir = os.path.join(here, "voices")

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
        e_idx = min(n_samples, s_idx + len(audio))
        if e_idx > s_idx:
            voice_env[s_idx:e_idx] = np.maximum(voice_env[s_idx:e_idx], np.abs(audio[: e_idx - s_idx]))

    duck_curve = uniform_filter1d(voice_env, size=int(0.16 * SR))
    duck_gain = np.clip(1.0 - 2.6 * duck_curve, 0.28, 1.0)

    music_bus = np.zeros((n_samples, 2), dtype=np.float32)
    step_dt = 60.0 / float(bpm) / 2.0
    arp = arp_freqs or [293.66, 349.23, 440.00, 523.25, 440.00, 349.23, 392.00, 329.63]
    cut_starts = [s["t"] for s in secs[1:]]

    for step_idx in range(int(dur / step_dt)):
        t_step = step_idx * step_dt
        if any(abs(t_step - cs) < 0.14 for cs in cut_starts) or t_step >= dur - 0.30:
            continue
        pan = -0.22 if step_idx % 2 == 0 else 0.22
        m = mallet_note(arp[step_idx % len(arp)], dur=0.20, v=0.24, bright=0.45 if t_step < 6.0 else 0.62)
        sfx.add(music_bus, m, t_step, gain=0.45, pan=pan)
        if step_idx % 4 == 0:
            b = mallet_note(root_hz, dur=0.42, v=0.38, bright=0.16)
            sfx.add(music_bus, b, t_step, gain=0.42, pan=0.0)

    amb = sfx.lp(sfx.brown(dur), 210) * 0.025
    sfx.add(music_bus, amb, 0.0, gain=1.0, pan=0.0)
    music_bus = sfx.hp(music_bus, 44)
    music_bus[:, 0] *= duck_gain
    music_bus[:, 1] *= duck_gain

    foley_bus = np.zeros((n_samples, 2), dtype=np.float32)
    layer_beat_foley(foley_bus, secs, events=ev, extra_handlers=extra_handlers)
    foley_bus = sfx.hp(foley_bus, 36)

    mix = voice_bus * 1.0 + music_bus * 0.50 + foley_bus * 0.88
    mix[:, 0] = sfx.limit(mix[:, 0], ceil=0.88)
    mix[:, 1] = sfx.limit(mix[:, 1], ceil=0.88)

    out_dir = os.path.join(here, "out")
    os.makedirs(out_dir, exist_ok=True)
    out_wav = os.path.join(out_dir, "mix.wav")
    sf.write(out_wav, mix, SR, subtype="PCM_24")
    print(f"wrote {out_wav} ({dur:.2f}s @ {SR} Hz)")
    return out_wav
