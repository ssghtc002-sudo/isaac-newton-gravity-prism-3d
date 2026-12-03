"""
gen_bgm.py — 3-Act Dynamic Medical/Sci-Tech Electronic Score for `tattoo-macrophage-war`
(30.0 s @ 60 fps = 1800 frames, 48 kHz 16-bit stereo `audio/output/bgm_stem.wav`).
D Minor (D-F-A-Bb-C) at 122 BPM: marimba-pluck pulse -> cellular synth arp ->
exact 400 ms digital climax mute (f=1326..1350) -> huge impact drop & harmonic swell.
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

import tmw_contract as C  # noqa: E402
from studio_audio_dsp import mix_into_buffer, safe_pow  # noqa: E402

SR, CHANNELS, BPM = 48000, 2, 122.0
DURATION_S: float = float(C.DURATION_S)
TOTAL_SAMPLES: int = int(round(DURATION_S * SR))
BGM_STEM_PATH: Path = AUDIO_DIR / "output" / "bgm_stem.wav"
SIXTEENTH_S: float = (60.0 / BPM) * 0.25

SILENCE_START_S: float = float(C.EV["bgm_silence_start"]) / float(C.FPS)  # 22.100s (f=1326)
SILENCE_END_S: float = float(C.EV["bgm_resume"]) / float(C.FPS)           # 22.500s (f=1350)
MUTE_FADE_OUT_S, MUTE_FADE_IN_S, _RNG_SEED = 0.012, 0.008, 122030

# MIDI notes — pure D Minor (D-E-F-G-A-Bb-C, zero Phrygian Eb)
D1, BB1, C2, D2, F2, G2, A2 = 26, 34, 36, 38, 41, 43, 45
D3, F3, G3, A3, BB3, C4 = 50, 53, 55, 57, 58, 60
D4, E4, F4, G4, A4, BB4, C5 = 62, 64, 65, 67, 69, 70, 72
D5, E5, F5, G5, A5 = 74, 76, 77, 79, 81


def _hz(m: int) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def _filt(x: np.ndarray, btype: str, cut: float | tuple[float, float], order: int = 2) -> np.ndarray:
    nyq = 0.49 * SR
    if isinstance(cut, tuple):
        wn: float | list[float] = [max(18.0, min(cut[0], nyq - 100.0)), max(40.0, min(cut[1], nyq))]
    else:
        wn = max(18.0, min(float(cut), nyq))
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
        wf.setparams((CHANNELS, 2, sr, len(pcm), "NONE", "not compressed"))
        wf.writeframes(pcm.tobytes())


def synth_marimba_pluck(midi: int, dur_s: float, bright: float = 0.55, pan: float = 0.0) -> np.ndarray:
    """Crisp clinical marimba-pluck: warm fundamental + short woody 4x bar overtone."""
    n = max(64, int(round(dur_s * SR)))
    t, f = np.arange(n, dtype=np.float32) / SR, _hz(midi)
    body = np.sin(2.0 * math.pi * f * t) * np.exp(-t * 7.8)
    wood = 0.34 * bright * np.sin(2.0 * math.pi * 3.98 * f * t) * np.exp(-t * 48.0)
    harm = 0.14 * bright * np.sin(2.0 * math.pi * 2.0 * f * t) * np.exp(-t * 15.0)
    env = np.minimum(1.0, t / 0.003) * safe_pow(1.0 - np.linspace(0.0, 1.0, n, dtype=np.float32), 0.35)
    return _pan(((body + wood + harm) * env).astype(np.float32), pan)


def synth_sub_bass(midi: int, dur_s: float, drive: float = 0.50) -> np.ndarray:
    """Warm rounded medical-electronic sub bass with gentle low-end bloom."""
    n = max(64, int(round(dur_s * SR)))
    t, f = np.arange(n, dtype=np.float32) / SR, _hz(midi)
    env = np.minimum(1.0, t / 0.008) * np.exp(-t * (3.2 - 1.2 * (1.0 - drive)))
    raw = np.sin(2.0 * math.pi * f * t) + 0.22 * drive * np.sin(2.0 * math.pi * 2.0 * f * t)
    sig = _filt(np.tanh(raw * (1.0 + 0.45 * drive)).astype(np.float32) * env, "low", 190.0)
    return np.stack([sig, sig], axis=1).astype(np.float32)


def synth_cellular_arp(midi: int, dur_s: float, cutoff: float, pan: float) -> np.ndarray:
    """Band-filtered cellular synth pluck with built-in stereo ping-pong echo."""
    n = max(64, int(round((dur_s + 0.14) * SR)))
    t, f = np.arange(n, dtype=np.float32) / SR, _hz(midi)
    saw = np.sin(2.0 * math.pi * f * t) + 0.45 * np.sin(4.0 * math.pi * f * t) + 0.26 * np.sin(6.0 * math.pi * f * t)
    dry = _filt((saw * np.minimum(1.0, t / 0.004) * np.exp(-t * 11.5)).astype(np.float32), "low", cutoff)
    out = _pan(dry, pan)
    dly = int(round(SIXTEENTH_S * SR))
    if dly < n:
        echo = np.zeros(n, dtype=np.float32)
        echo[dly:] = 0.32 * dry[:-dly]
        out += _pan(echo, -pan * 0.85)
    return out


def synth_muted_perc(rng: np.random.Generator, kind: str, pan: float = 0.0) -> np.ndarray:
    """Driving muted tech percussion: damped kick, clinical rim-tap, or brushed pulse hat."""
    if kind == "kick":
        n = int(round(0.11 * SR))
        t = np.arange(n, dtype=np.float32) / SR
        freq = 46.0 + 54.0 * np.exp(-t * 42.0)
        sig = np.sin(2.0 * math.pi * np.cumsum(freq) / SR) * np.exp(-t * 22.0)
        return np.stack([sig, sig], axis=1).astype(np.float32)
    if kind == "rim":
        n = int(round(0.036 * SR))
        t = np.arange(n, dtype=np.float32) / SR
        sig = (0.65 * np.sin(2.0 * math.pi * 740.0 * t) + 0.35 * np.sin(2.0 * math.pi * 1580.0 * t)) * np.exp(-t * 130.0)
        return _pan(sig.astype(np.float32), pan)
    n = int(round(0.026 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    hat = _filt(rng.standard_normal(n).astype(np.float32), "band", (5600.0, 10600.0)) * np.exp(-t * 165.0)
    return _pan(hat, pan)


def synth_harmonic_pad(notes: tuple[int, ...], dur_s: float, c_lo: float, c_hi: float, att_s: float, rel_s: float) -> np.ndarray:
    """Wide detuned cinematic harmonic pad swelling smoothly across acts."""
    n = max(128, int(round(dur_s * SR)))
    t, u = np.arange(n, dtype=np.float32) / SR, np.linspace(0.0, 1.0, n, dtype=np.float32)
    l_ch, r_ch = np.zeros(n, dtype=np.float32), np.zeros(n, dtype=np.float32)
    for idx, m in enumerate(notes):
        f, det = _hz(m), 1.0 + 0.0026 * ((idx % 2) * 2 - 1)
        l_ch += np.sin(2.0 * math.pi * f * t) + 0.22 * np.sin(4.0 * math.pi * f * t) + 0.08 * np.sin(6.0 * math.pi * f * t)
        r_ch += np.sin(2.0 * math.pi * f * det * t + 0.35) + 0.22 * np.sin(4.0 * math.pi * f * det * t)
    raw = np.stack([l_ch, r_ch], axis=1) / max(1.0, float(len(notes)))
    sw = safe_pow(u, 1.35)[:, None]
    pad = _filt(raw, "low", c_lo) * (1.0 - sw) + _filt(raw, "low", c_hi) * sw
    env = np.ones(n, dtype=np.float32)
    na, nr = max(1, min(n // 2, int(att_s * SR))), max(1, min(n // 2, int(rel_s * SR)))
    env[:na] = np.linspace(0.0, 1.0, na, dtype=np.float32)
    env[-nr:] = np.linspace(1.0, 0.0, nr, dtype=np.float32)
    return (pad * env[:, None]).astype(np.float32)


def synth_pulse_riser(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Escalating pre-laser synth tension swell peaking at bgm_silence_start."""
    n = max(128, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float64)
    ph = 2.0 * math.pi * np.cumsum(146.83 + 293.66 * safe_pow(u, 2.0)) / SR
    tone = (0.48 * np.sin(ph) + 0.24 * np.sin(2.0 * ph)).astype(np.float32)
    air = 0.44 * _filt(rng.standard_normal(n).astype(np.float32), "band", (1800.0, 7600.0))
    uf = u.astype(np.float32)
    env = safe_pow(uf, 1.65) * np.minimum(1.0, (1.0 - uf) / 0.025)
    return np.stack([(tone + air) * env, (0.94 * tone + np.roll(air, 42)) * env], axis=1).astype(np.float32)


def _carve_climax_mute(bus: np.ndarray, t0: float, t1: float) -> None:
    """Clean 12 ms fade-out at t0 to EXACT digital zero (0.0) through t1 (400 ms)."""
    s0, s1 = int(round(t0 * SR)), int(round(t1 * SR))
    n_out, n_in = int(round(MUTE_FADE_OUT_S * SR)), int(round(MUTE_FADE_IN_S * SR))
    if 0 < s0 < s1 < len(bus):
        bus[s0:s1] = 0.0
        if s0 >= n_out:
            bus[s0 - n_out : s0] *= (0.5 + 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, n_out))).astype(np.float32)[:, None]
        if s1 + n_in <= len(bus):
            bus[s1 : s1 + n_in] *= (0.5 - 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, n_in))).astype(np.float32)[:, None]


def generate_bgm_stem(out_path: Path | None = None) -> Path:
    target = Path(out_path) if out_path is not None else BGM_STEM_PATH
    rng = np.random.default_rng(_RNG_SEED)
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    sections = [
        (0.0, 5.0, D2, (D3, A3, C4, F4), (D4, F4, A4, C5, A4, F4, D5, A4), "act1"),
        (5.0, 10.0, BB1, (BB3, D4, F4, A4), (BB4, A4, F4, D4, C5, A4, F4, A4), "act1"),
        (10.0, 15.0, G2, (G3, BB3, D4, F4), (G4, BB4, D5, F5, D5, BB4, A4, D5), "act2"),
        (15.0, 18.5, C2, (C4, E4, G4, BB4), (C5, G4, BB4, D5, C5, A4, G4, F4), "act2"),
        (18.5, SILENCE_START_S, A2, (A3, D4, F4, A4, C5), (A4, C5, D5, F5, A5, F5, D5, C5), "act2_peak"),
        (SILENCE_END_S, 26.4, D2, (D3, A3, D4, F4, A4, C5), (D5, A4, F4, C5, D5, F5, A4, D5), "act3"),
        (26.4, 29.85, D2, (D3, A3, D4, F4, A4), (D5, C5, A4, F4, A4, F4, D4, A4), "act3_fade"),
    ]
    pad_cfg = {
        "act1": (0.20, 380.0, 620.0, 0.35, 0.45, 0.16),
        "act2": (0.20, 560.0, 1420.0, 0.28, 0.32, 0.25),
        "act2_peak": (0.0, 820.0, 2300.0, 0.20, 0.06, 0.34),
        "act3": (0.35, 980.0, 1780.0, 0.04, 0.55, 0.38),
        "act3_fade": (0.0, 1280.0, 440.0, 0.25, 1.25, 0.28),
    }
    for s0, s1, _b, pad, _arp, mode in sections:
        tail, clo, chi, att, rel, g = pad_cfg[mode]
        _add(bus, synth_harmonic_pad(pad, max(0.4, s1 - s0) + tail, clo, chi, att, rel), s0, g)
        if mode == "act3":
            _add(bus, synth_sub_bass(D1, 2.8, 0.72), s0, 0.68)
            _add(bus, synth_muted_perc(rng, "kick"), s0, 0.55)
            for idx, m in enumerate((D4, F4, A4, D5, F5)):
                _add(bus, synth_marimba_pluck(m, 0.85, 0.78, -0.45 + 0.22 * idx), s0 + 0.04 + idx * 0.09, 0.22)

    bass_pat = {"act1": (0, 6, 10), "act2": (0, 4, 8, 12, 14), "act2_peak": tuple(range(0, 16, 2)), "act3": (0, 6, 8), "act3_fade": (0, 8)}
    mar_pat = {"act1": (0, 3, 6, 10, 12), "act2": (0, 3, 6, 8, 11, 14), "act2_peak": tuple(range(0, 16, 2)), "act3": (0, 3, 6, 10, 12), "act3_fade": (0, 6, 12)}

    for step in range(int(math.ceil(29.3 / SIXTEENTH_S))):
        t = step * SIXTEENTH_S
        if SILENCE_START_S - 0.025 <= t < SILENCE_END_S:
            continue
        _s0, _s1, bass, _pad, arp, mode = next((s for s in sections if s[0] <= t < s[1]), sections[-1])
        sb = step % 16
        fade = max(0.0, min(1.0, (29.2 - t) / 2.2)) if t > 27.0 else 1.0
        if fade <= 0.02:
            continue
        if sb in bass_pat[mode]:
            _add(bus, synth_sub_bass(bass, 0.20 if mode == "act2_peak" else 0.36, 0.62 if mode != "act1" else 0.48), t, (0.44 if sb == 0 else 0.30) * fade)
        if sb in mar_pat[mode]:
            note = arp[(step // 2) % len(arp)]
            pan = -0.36 if (step % 4 == 0) else (0.36 if (step % 4 == 2) else 0.0)
            _add(bus, synth_marimba_pluck(note, 0.42, 0.62 if mode != "act1" else 0.52, pan), t, (0.28 if sb % 4 == 0 else 0.20) * fade)
        if mode in ("act2", "act2_peak") and (mode == "act2_peak" or sb % 2 == 0):
            note = arp[step % len(arp)]
            cut = 2400.0 if mode == "act2_peak" else 1550.0
            _add(bus, synth_cellular_arp(note, 0.20, cut, -0.42 if step % 2 == 0 else 0.42), t, (0.22 if mode == "act2_peak" else 0.16) * fade)
        if mode in ("act2", "act2_peak"):
            if sb in (0, 8) or (mode == "act2_peak" and sb in (4, 12)):
                _add(bus, synth_muted_perc(rng, "kick"), t, (0.34 if mode == "act2_peak" else 0.24) * fade)
            if sb in (4, 12):
                _add(bus, synth_muted_perc(rng, "rim", -0.22 if sb == 4 else 0.22), t, 0.22 * fade)
            if sb % 2 == 1 or mode == "act2_peak":
                _add(bus, synth_muted_perc(rng, "hat", 0.28 if step % 2 == 0 else -0.28), t, 0.14 * fade)
        elif mode == "act1" and t >= 5.0 and sb in (4, 12):
            _add(bus, synth_muted_perc(rng, "rim", 0.20), t, 0.14 * fade)

    _add(bus, synth_pulse_riser(rng, 1.85), max(0.0, SILENCE_START_S - 1.85), 0.40)

    # Vocal-pocket carve + warm glue BEFORE exact digital climax mute (zero filter bleed into 1326..1350!)
    bus = (bus - 0.26 * _filt(bus, "band", (300.0, 3200.0))).astype(np.float32)
    bus = (np.tanh(_filt(bus, "high", 26.0) * 1.10) / math.tanh(1.10)).astype(np.float32)
    _carve_climax_mute(bus, SILENCE_START_S, SILENCE_END_S)

    peak = float(np.max(np.abs(bus)))
    if peak > 1e-6:
        bus *= 0.78 / peak
    ni, no = int(round(0.015 * SR)), int(round(0.95 * SR))
    bus[:ni] *= np.linspace(0.0, 1.0, ni, dtype=np.float32)[:, None]
    bus[-no:] *= (0.5 + 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, no))).astype(np.float32)[:, None]
    bus[-1] = 0.0
    _write_wav_pcm16(target, bus, SR)
    print(f"[BGM] Wrote {target} ({TOTAL_SAMPLES} samples, {DURATION_S:.3f}s @ {SR}Hz, mute={SILENCE_START_S:.3f}..{SILENCE_END_S:.3f}s, peak={float(np.max(np.abs(bus))):.3f})")
    return target


build_bgm_stem = build_bgm = generate_bgm = generate_bgm_stem


def main() -> int:
    generate_bgm_stem()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
