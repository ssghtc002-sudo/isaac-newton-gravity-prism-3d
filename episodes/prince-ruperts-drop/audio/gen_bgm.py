"""
gen_bgm.py — 3-Act Dynamic Optical-Physics Score for `prince-ruperts-drop`
(30.0 s @ 60 fps = 1800 frames, 48 kHz 16-bit stereo `audio/output/bgm_stem.wav`).
D minor / Phrygian glass-harp & warm sub-pulse at 120 BPM with 367 ms climax mute.
"""
from __future__ import annotations

import math
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
for _p in (EPISODE_ROOT / "src", *(p / "src" for p in EPISODE_ROOT.parents)):
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import prd_contract as C  # noqa: E402
from studio_audio_dsp import mix_into_buffer, safe_pow  # noqa: E402

SR, CHANNELS, BPM = 48000, 2, 120.0
DURATION_S: float = float(C.DURATION_S)
TOTAL_SAMPLES: int = int(round(DURATION_S * SR))
BGM_STEM_PATH: Path = AUDIO_DIR / "output" / "bgm_stem.wav"
SIXTEENTH_S: float = (60.0 / BPM) * 0.25

SILENCE_START_S: float = float(C.EV["bgm_silence_start"]) / float(C.FPS)  # 22.200s (f=1332)
SILENCE_END_S: float = float(C.EV["bgm_resume"]) / float(C.FPS)           # 22.567s (f=1354)
MUTE_RAMP_S, _RNG_SEED = 0.015, 120660

# MIDI notes — D minor / D Phrygian
D1, D2, EB2, G2, A2, BB2 = 26, 38, 39, 43, 45, 46
D3, EB3, G3, A3, BB3 = 50, 51, 55, 57, 58
D4, EB4, E4, F4, G4, A4, BB4, C5 = 62, 63, 64, 65, 67, 69, 70, 72
D5, EB5, E5, F5, A5 = 74, 75, 76, 77, 81


def _hz(m: int) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def _filt(x: np.ndarray, btype: str, cut: float | tuple[float, float], order: int = 2) -> np.ndarray:
    nyq = 0.49 * SR
    wn = [max(18.0, min(cut[0], nyq - 100.0)), max(40.0, min(cut[1], nyq))] if isinstance(cut, tuple) else max(18.0, min(float(cut), nyq))
    return sosfilt(butter(order, wn, btype=btype, fs=SR, output="sos"), x, axis=0).astype(np.float32)


def _pan(mono: np.ndarray, pan: float) -> np.ndarray:
    ang = (max(-1.0, min(1.0, pan)) + 1.0) * (0.25 * math.pi)
    return np.stack([mono * math.cos(ang), mono * math.sin(ang)], axis=1).astype(np.float32)


def _add(bus: np.ndarray, stereo: np.ndarray, t_s: float, gain: float = 1.0) -> None:
    mix_into_buffer(bus, stereo, int(round(t_s * SR)), gain=gain)


def _write_wav_pcm16(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.round(np.clip(np.nan_to_num(stereo, 0.0, 0.0, 0.0), -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def synth_glass_harp(midi: int, dur_s: float, bright: float = 0.45, pan: float = 0.0) -> np.ndarray:
    n = max(64, int(round(dur_s * SR)))
    t, f = np.arange(n, dtype=np.float32) / SR, _hz(midi)
    sig = (np.sin(2.0 * math.pi * f * t) * np.exp(-t * 3.8)
           + 0.26 * bright * np.sin(2.0 * math.pi * 2.0 * f * t) * np.exp(-t * 7.2)
           + 0.11 * bright * np.sin(2.0 * math.pi * 2.756 * f * t) * np.exp(-t * 14.0))
    env = np.minimum(1.0, t / 0.009) * safe_pow(1.0 - np.linspace(0.0, 1.0, n, dtype=np.float32), 0.35)
    return _pan((sig * env).astype(np.float32), pan)


def synth_sub_pulse(midi: int, dur_s: float, punch: float = 0.5) -> np.ndarray:
    n = max(64, int(round(dur_s * SR)))
    t, f = np.arange(n, dtype=np.float32) / SR, _hz(midi)
    env = np.minimum(1.0, t / 0.010) * np.exp(-t * (4.6 - 1.6 * (1.0 - punch)))
    sig = _filt(((np.sin(2.0 * math.pi * f * t) + 0.24 * punch * np.sin(2.0 * math.pi * 2.0 * f * t)) * env).astype(np.float32), "low", 210.0)
    return np.stack([sig, sig], axis=1).astype(np.float32)


def synth_tension_pad(notes: tuple[int, ...], dur_s: float, c_lo: float, c_hi: float, att_s: float, rel_s: float) -> np.ndarray:
    n = max(128, int(round(dur_s * SR)))
    t, u = np.arange(n, dtype=np.float32) / SR, np.linspace(0.0, 1.0, n, dtype=np.float32)
    l_ch, r_ch = np.zeros(n, dtype=np.float32), np.zeros(n, dtype=np.float32)
    for idx, m in enumerate(notes):
        f, det = _hz(m), 1.0 + 0.0022 * ((idx % 2) * 2 - 1)
        l_ch += np.sin(2.0 * math.pi * f * t) + 0.18 * np.sin(2.0 * math.pi * 2.0 * f * t)
        r_ch += np.sin(2.0 * math.pi * f * det * t + 0.4) + 0.18 * np.sin(2.0 * math.pi * 2.0 * f * det * t)
    raw = np.stack([l_ch, r_ch], axis=1) / max(1.0, float(len(notes)))
    sw = safe_pow(u, 1.4)[:, None]
    pad = _filt(raw, "low", c_lo) * (1.0 - sw) + _filt(raw, "low", c_hi) * sw
    env = np.ones(n, dtype=np.float32)
    na, nr = max(1, min(n // 2, int(att_s * SR))), max(1, min(n // 2, int(rel_s * SR)))
    env[:na], env[-nr:] = np.linspace(0.0, 1.0, na, dtype=np.float32), np.linspace(1.0, 0.0, nr, dtype=np.float32)
    return (pad * env[:, None]).astype(np.float32)


def synth_shimmer_tick(rng: np.random.Generator, accent: bool, pan: float) -> np.ndarray:
    n = int(round(0.022 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    tick = _filt(rng.standard_normal(n).astype(np.float32), "band", (6200.0, 11400.0))
    return _pan(tick * np.exp(-t * (160.0 if accent else 220.0)) * (1.0 if accent else 0.55), pan)


def synth_tension_riser(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    n = max(128, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float64)
    ph = 2.0 * math.pi * np.cumsum(146.83 + 440.5 * safe_pow(u, 2.2)) / SR
    tone = (0.45 * np.sin(ph) + 0.25 * np.sin(2.0 * ph)).astype(np.float32)
    air = 0.55 * _filt(rng.standard_normal(n).astype(np.float32), "band", (2200.0, 8800.0))
    uf = u.astype(np.float32)
    env = safe_pow(uf, 1.8) * np.minimum(1.0, (1.0 - uf) / 0.03)
    return np.stack([(tone + air) * env, (tone * 0.94 + np.roll(air, 48)) * env], axis=1).astype(np.float32)


def _carve_climax_mute(bus: np.ndarray, t0: float, t1: float, ramp_s: float = MUTE_RAMP_S) -> None:
    s0, s1, nr = int(round(t0 * SR)), int(round(t1 * SR)), int(round(ramp_s * SR))
    if 0 < s0 < s1 < len(bus):
        bus[s0:s1] = 0.0
        if s0 >= nr:
            bus[s0 - nr : s0] *= (0.5 + 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, nr))).astype(np.float32)[:, None]
        if s1 + nr <= len(bus):
            bus[s1 : s1 + nr] *= (0.5 - 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, nr))).astype(np.float32)[:, None]


def build_bgm_stem(out_path: Path | None = None) -> Path:
    target = Path(out_path) if out_path is not None else BGM_STEM_PATH
    rng = np.random.default_rng(_RNG_SEED)
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    sections = [
        (0.0, 5.0, D2, (D3, A3, D4, F4), (D4, A4, F4, A4, D5, A4, E4, F4), "act1"),
        (5.0, 10.0, BB2, (BB3, D4, F4, A4), (D4, F4, A4, D5, C5, A4, F4, A4), "act1"),
        (10.0, 14.0, G2, (G3, D4, G4, BB4), (G4, D5, BB4, D5, F5, D5, A4, D5), "act2"),
        (14.0, 18.0, EB2, (EB3, G3, BB3, D4), (EB4, BB4, G4, D5, EB5, D5, BB4, G4), "act2"),
        (18.0, SILENCE_START_S, A2, (A3, EB4, E4, A4), (A4, EB5, E5, A5, E5, EB5, A4, E5), "act2_peak"),
        (SILENCE_END_S, 26.25, D2, (D3, A3, D4, E4, F4, A4), (D5, A4, F4, E4, D5, A4, F4, D5), "act3"),
        (26.25, 29.85, D2, (D3, A3, D4, E4, A4), (D5, E5, A4, D5, A4, E4, D4, A4), "act3_fade"),
    ]
    pad_cfg = {
        "act1": (0.25, 420.0, 680.0, 0.35, 0.45, 0.20),
        "act2": (0.20, 540.0, 1380.0, 0.30, 0.35, 0.27),
        "act2_peak": (0.0, 780.0, 2250.0, 0.22, 0.08, 0.34),
        "act3": (0.35, 920.0, 1520.0, 0.08, 0.55, 0.34),
        "act3_fade": (0.0, 1180.0, 480.0, 0.30, 1.35, 0.28),
    }
    for s0, s1, _b, pad, _arp, mode in sections:
        tail, clo, chi, att, rel, g = pad_cfg[mode]
        _add(bus, synth_tension_pad(pad, max(0.4, s1 - s0) + tail, clo, chi, att, rel), s0, g)
        if mode == "act3":
            _add(bus, synth_sub_pulse(D1, 2.4, 0.45), s0, 0.56)
            for idx, m in enumerate((D4, A4, D5, E5, A5)):
                _add(bus, synth_glass_harp(m, 1.45, 0.72, -0.45 + 0.22 * idx), s0 + 0.06 + idx * 0.11, 0.20)

    b_pat = {"act1": (0, 6, 8), "act2": (0, 4, 8, 12), "act2_peak": tuple(range(0, 16, 2)), "act3": (0, 8), "act3_fade": (0, 8)}
    for step in range(int(math.ceil(29.2 / SIXTEENTH_S))):
        t = step * SIXTEENTH_S
        if SILENCE_START_S - 0.03 <= t < SILENCE_END_S:
            continue
        _s0, _s1, bass, _pad, arp, mode = next((s for s in sections if s[0] <= t < s[1]), sections[-1])
        sb, fade = step % 16, (max(0.0, min(1.0, (29.0 - t) / 2.2)) if t > 26.8 else 1.0)
        if fade <= 0.02:
            continue
        if sb in b_pat[mode]:
            _add(bus, synth_sub_pulse(bass, 0.19 if mode == "act2_peak" else 0.36, 0.58), t, (0.44 if sb == 0 else 0.30) * (1.15 if mode == "act2_peak" else 1.0) * fade)
        arp_on = (sb % 2 == 0) if mode in ("act1", "act2") else (True if mode == "act2_peak" else (sb in (0, 4, 8, 12) if mode == "act3" else sb in (0, 8)))
        if arp_on:
            note = arp[(step if mode == "act2_peak" else step // 2) % len(arp)]
            pan = -0.38 if (step % 4 == 0) else (0.38 if (step % 4 == 2) else 0.0)
            br = 0.80 if mode == "act2_peak" else (0.58 if mode == "act2" else 0.48)
            _add(bus, synth_glass_harp(note, 0.85 if mode == "act3_fade" else 0.38, br, pan), t, (0.26 if sb % 4 == 0 else 0.18) * fade)
        if mode in ("act1", "act2", "act2_peak") and (sb % 2 == 0 or mode == "act2_peak"):
            _add(bus, synth_shimmer_tick(rng, sb % 4 == 2, -0.25 if step % 2 == 0 else 0.25), t, (0.16 if mode == "act1" else 0.24) * fade)

    _add(bus, synth_tension_riser(rng, 1.70), max(0.0, SILENCE_START_S - 1.70), 0.42)
    bus = (bus - 0.28 * _filt(bus, "band", (300.0, 3000.0))).astype(np.float32)
    bus = (np.tanh(_filt(bus, "high", 26.0) * 1.12) / math.tanh(1.12)).astype(np.float32)
    _carve_climax_mute(bus, SILENCE_START_S, SILENCE_END_S, MUTE_RAMP_S)

    peak = float(np.max(np.abs(bus)))
    if peak > 1e-6:
        bus *= 0.78 / peak
    ni, no = int(round(0.015 * SR)), int(round(1.15 * SR))
    bus[:ni] *= np.linspace(0.0, 1.0, ni, dtype=np.float32)[:, None]
    bus[-no:] *= (0.5 + 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, no))).astype(np.float32)[:, None]
    bus[-1] = 0.0
    _write_wav_pcm16(target, bus, SR)
    print(f"[BGM] Wrote {target} ({TOTAL_SAMPLES} samples, {DURATION_S:.3f}s @ {SR}Hz, mute={SILENCE_START_S:.3f}..{SILENCE_END_S:.3f}s, peak={float(np.max(np.abs(bus))):.3f})")
    return target


build_bgm = generate_bgm = build_bgm_stem


def main() -> int:
    build_bgm_stem()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
