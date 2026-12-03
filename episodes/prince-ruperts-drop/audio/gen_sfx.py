"""
gen_sfx.py — 3-Layer Cinema Foley Generator for `prince-ruperts-drop`
(30.0 s @ 60 fps = 1800 frames, 48 kHz 16-bit stereo `audio/output/sfx_stem.wav`).
Sub (40-80 Hz) + Mid (200 Hz-2 kHz) + High (4-12 kHz) synced ±1f to `prd_contract.EV`.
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

SR, CHANNELS, _RNG_SEED = 48000, 2, 166042
DURATION_S: float = float(C.DURATION_S)
TOTAL_SAMPLES: int = int(round(DURATION_S * SR))
SFX_STEM_PATH: Path = AUDIO_DIR / "output" / "sfx_stem.wav"

def frame_s(frame: float) -> float: return 0.0 if float(frame) <= 1.0 else float(frame) / float(C.FPS)
def ev_s(key: str) -> float: return frame_s(C.EV[key])
def _add(bus: np.ndarray, stereo: np.ndarray, t_s: float, gain: float = 1.0) -> None: mix_into_buffer(bus, stereo, int(round(t_s * SR)), gain=gain)


def _filt(x: np.ndarray, btype: str, cut: float | tuple[float, float], order: int = 2) -> np.ndarray:
    nyq = 0.49 * SR
    wn = [max(18.0, min(cut[0], nyq - 100.0)), max(40.0, min(cut[1], nyq))] if isinstance(cut, tuple) else max(18.0, min(float(cut), nyq))
    return sosfilt(butter(order, wn, btype=btype, fs=SR, output="sos"), x, axis=0).astype(np.float32)


def _pan(mono: np.ndarray, pan: float | np.ndarray) -> np.ndarray:
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * (0.25 * math.pi)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=1).astype(np.float32)


def _env(n: int, att_s: float, rel_pow: float = 2.0) -> np.ndarray:
    a = max(1, min(n - 1, int(round(att_s * SR))))
    e = np.empty(n, dtype=np.float32)
    e[:a], e[a:] = np.linspace(0.0, 1.0, a, dtype=np.float32), safe_pow(1.0 - np.linspace(0.0, 1.0, n - a, dtype=np.float32), rel_pow)
    return e


def _chirp(n: int, f0: float, f1: float, curve: float = 1.0) -> np.ndarray:
    freq = f0 + (f1 - f0) * safe_pow(np.linspace(0.0, 1.0, n, dtype=np.float64), curve)
    return np.sin(2.0 * math.pi * np.cumsum(freq) / SR).astype(np.float32)


def _write_wav_pcm16(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.round(np.clip(np.nan_to_num(stereo, 0.0, 0.0, 0.0), -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setparams((CHANNELS, 2, sr, len(pcm), "NONE", "not compressed"))
        wf.writeframes(pcm.tobytes())


def synth_room_tone(rng: np.random.Generator) -> np.ndarray:
    t = np.arange(TOTAL_SAMPLES, dtype=np.float32) / SR
    nl = _filt(rng.standard_normal(TOTAL_SAMPLES).astype(np.float32), "band", (38.0, 240.0))
    nr = _filt(rng.standard_normal(TOTAL_SAMPLES).astype(np.float32), "band", (38.0, 240.0))
    hum = 0.08 * np.sin(2.0 * math.pi * 58.0 * t) + 0.03 * np.sin(2.0 * math.pi * 116.0 * t)
    bed = np.stack([nl + hum, nr + 0.92 * hum], axis=1).astype(np.float32)
    return (bed * (10.0 ** (-46.0 / 20.0) / (float(np.sqrt(np.mean(bed * bed))) + 1e-9))).astype(np.float32)


def synth_bullet_zip(rng: np.random.Generator, dur_s: float, p0: float = -0.85, p1: float = 0.0) -> np.ndarray:
    n = max(128, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = safe_pow(np.sin(math.pi * u), 0.70) * (0.42 + 0.58 * safe_pow(u, 1.3))
    raw = rng.standard_normal(n).astype(np.float32)
    sub = 0.34 * _chirp(n, 72.0, 48.0, 1.2) * env
    mid = (0.34 * _chirp(n, 1650.0, 520.0, 1.8) + 0.40 * _filt(raw, "band", (500.0, 2100.0))) * env
    hi = 0.44 * _filt(raw, "band", (4200.0, 10800.0)) * safe_pow(u, 1.5) * env
    return _pan(sub + mid + hi, np.linspace(p0, p1, n, dtype=np.float32))


def synth_bullet_impact_shatter(rng: np.random.Generator, ricochet: bool = False) -> np.ndarray:
    n = int(round((1.25 if not ricochet else 1.10) * SR))
    t = np.arange(n, dtype=np.float32) / SR
    raw = rng.standard_normal(n).astype(np.float32)
    sub = 0.86 * _chirp(n, 78.0, 42.0, 0.45) * _env(n, 0.002, 5.5)
    ring = (0.40 * np.sin(2.0 * math.pi * 1240.0 * t) * np.exp(-t * 4.8)
            + 0.30 * np.sin(2.0 * math.pi * 1980.0 * t) * np.exp(-t * 6.5)
            + 0.24 * np.sin(2.0 * math.pi * 3140.0 * t) * np.exp(-t * 9.0))
    crunch = _filt(raw, "band", (320.0, 1950.0)) * _env(n, 0.001, 7.0)
    hi_b = _filt(raw, "band", (4200.0, 11800.0)) * _env(n, 0.001, 4.2)
    out = _pan(sub + 0.72 * ring + 0.65 * crunch, 0.0) + _pan(0.55 * hi_b, -0.15)
    if ricochet:
        out += _pan(0.52 * _chirp(n, 1850.0, 4900.0, 0.65) * np.exp(-t * 6.0), np.linspace(0.0, 0.82, n, dtype=np.float32))
    for _ in range(36):
        st, ln = int(rng.uniform(0.005, 0.42) * SR), int(rng.uniform(0.014, 0.062) * SR)
        tt = np.arange(ln, dtype=np.float32) / SR
        gr = np.sin(2.0 * math.pi * float(rng.uniform(4600.0, 11200.0)) * tt) * np.exp(-tt * rng.uniform(35.0, 95.0))
        mix_into_buffer(out, _pan(gr, float(rng.uniform(-0.85, 0.85))), st, gain=float(rng.uniform(0.09, 0.23)))
    return np.tanh(out * 1.15).astype(np.float32)


def synth_whoosh(rng: np.random.Generator, dur_s: float, p0: float, p1: float, deep: bool = False) -> np.ndarray:
    n = max(128, int(round(dur_s * SR)))
    env = safe_pow(np.sin(math.pi * np.linspace(0.0, 1.0, n, dtype=np.float32)), 1.35)
    raw = rng.standard_normal(n).astype(np.float32)
    sub = (0.48 if deep else 0.30) * _chirp(n, 50.0, 74.0, 0.8) * env
    mid = 0.56 * _filt(raw, "band", (260.0, 1550.0)) * env
    hi = 0.36 * _filt(raw, "band", (4000.0, 8800.0)) * safe_pow(env, 1.3)
    return _pan(sub + mid + hi, np.linspace(p0, p1, n, dtype=np.float32))


def synth_pliers_click(rng: np.random.Generator, snap: bool = False) -> np.ndarray:
    n = int(round((0.26 if snap else 0.16) * SR))
    t = np.arange(n, dtype=np.float32) / SR
    sub = (0.58 if snap else 0.32) * _chirp(n, 82.0, 44.0, 0.4) * np.exp(-t * 48.0)
    mid = (0.45 * np.sin(2.0 * math.pi * 1120.0 * t) + 0.34 * np.sin(2.0 * math.pi * 1890.0 * t)) * np.exp(-t * 62.0)
    hi_n = _filt(rng.standard_normal(n).astype(np.float32), "band", (4800.0, 11800.0)) * np.exp(-t * (85.0 if snap else 110.0))
    tick = (0.58 * np.sin(2.0 * math.pi * 7650.0 * t) + 0.42 * np.sin(2.0 * math.pi * 10200.0 * t)) * np.exp(-t * 150.0) if snap else 0.0
    return np.tanh(_pan(sub + mid + (0.78 if snap else 0.45) * hi_n + tick, 0.35)).astype(np.float32)


def synth_blowtorch(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    n = max(128, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    flicker = 0.84 + 0.10 * np.sin(2.0 * math.pi * 8.5 * t) + 0.06 * np.sin(2.0 * math.pi * 15.2 * t)
    att, rel = int(0.14 * SR), int(0.18 * SR)
    env = np.ones(n, dtype=np.float32)
    env[:att], env[-rel:] = np.linspace(0.0, 1.0, att, dtype=np.float32), np.linspace(1.0, 0.0, rel, dtype=np.float32)
    raw = rng.standard_normal(n).astype(np.float32)
    sig = 0.34 * _filt(raw, "band", (45.0, 88.0)) + 0.72 * _filt(raw, "band", (400.0, 2400.0)) + 0.28 * _filt(raw, "band", (4200.0, 8600.0))
    return _pan(sig * flicker * env, -0.18)


def synth_water_plunge(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    n = max(128, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    raw = rng.standard_normal(n).astype(np.float32)
    sub = 0.82 * _chirp(n, 74.0, 38.0, 0.5) * np.exp(-t * 4.2) + 0.28 * _filt(raw, "band", (42.0, 92.0)) * _env(n, 0.02, 1.5)
    mid = 0.38 * _filt(raw, "band", (260.0, 1300.0)) * _env(n, 0.015, 2.2)
    steam = 0.74 * _filt(raw, "band", (4200.0, 11600.0)) * _env(n, 0.008, 1.65)
    out = _pan(sub + mid, 0.0) + _pan(steam, 0.08)
    for _ in range(22):
        st, ln = int(rng.uniform(0.04, dur_s - 0.09) * SR), int(rng.uniform(0.024, 0.058) * SR)
        f0 = float(rng.uniform(260.0, 820.0))
        mix_into_buffer(out, _pan(_chirp(ln, f0, f0 * 1.75, 1.3) * _env(ln, 0.004, 2.4), float(rng.uniform(-0.55, 0.55))), st, gain=float(rng.uniform(0.14, 0.28)))
    return out


def synth_polariscope_chime(dur_s: float = 1.15) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    sub = 0.26 * np.sin(2.0 * math.pi * 65.4 * t) * _env(n, 0.06, 2.0)
    mid = (0.34 * np.sin(2.0 * math.pi * 587.33 * t) + 0.26 * np.sin(2.0 * math.pi * 880.0 * t)
           + 0.20 * np.sin(2.0 * math.pi * 1318.5 * t)) * _env(n, 0.03, 2.6)
    hi = 0.16 * np.sin(2.0 * math.pi * 5274.0 * t) * _env(n, 0.015, 4.2)
    return _pan(sub + mid + hi, np.linspace(-0.45, 0.45, n, dtype=np.float32))


def synth_crack_wave_zip(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    n = max(128, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    accel = safe_pow(u, 1.35)
    swell = (0.28 + 0.72 * accel) * np.minimum(1.0, u / 0.04)
    sig = (0.36 * _chirp(n, 46.0, 78.0, 1.35) + 0.42 * _chirp(n, 360.0, 2100.0, 1.45)
           + 0.46 * _chirp(n, 2400.0, 8200.0, 1.35) * safe_pow(u, 0.9)
           + 0.48 * _filt(rng.standard_normal(n).astype(np.float32), "band", (4200.0, 9600.0))) * swell
    out = _pan(sig, 0.82 - 1.47 * accel)
    t_cur = 0.01
    while t_cur < dur_s - 0.02:
        frac = t_cur / dur_s
        ln = int(rng.uniform(0.004, 0.013) * SR)
        tt = np.arange(ln, dtype=np.float32) / SR
        fp = 2600.0 + 5600.0 * (frac ** 1.3) + float(rng.uniform(-400.0, 600.0))
        pop = (np.sin(2.0 * math.pi * fp * tt) + 0.5 * rng.standard_normal(ln).astype(np.float32)) * np.exp(-tt * 280.0)
        mix_into_buffer(out, _pan(pop, 0.82 - 1.47 * (frac ** 1.35)), int(t_cur * SR), gain=0.14 + 0.24 * frac)
        t_cur += max(0.007, 0.058 * ((1.0 - 0.88 * frac) ** 1.4))
    return np.tanh(out * 1.15).astype(np.float32)


def synth_mach5_detonation(rng: np.random.Generator, rain_dur_s: float) -> np.ndarray:
    n = int(round(rain_dur_s * SR))
    t = np.arange(n, dtype=np.float32) / SR
    rl, rr = rng.standard_normal(n).astype(np.float32), rng.standard_normal(n).astype(np.float32)
    sub = 1.25 * _chirp(n, 68.0, 48.0, 0.22) * np.exp(-t * 1.8) + 0.62 * np.sin(2.0 * math.pi * 48.0 * t) * np.exp(-t * 1.2)
    mid = 1.05 * _filt(rl, "band", (220.0, 2000.0)) * np.exp(-t * 6.2)
    shock = 1.15 * _filt(rr, "band", (4000.0, 12000.0)) * np.exp(-t * 4.5)
    denv = np.clip((t - 0.04) / 0.16, 0.0, 1.0) * np.exp(-np.maximum(0.0, t - 0.20) * 0.42)
    dl, dr = 0.42 * _filt(rl, "band", (4500.0, 11800.0)) * denv, 0.42 * _filt(rr, "band", (4500.0, 11800.0)) * denv
    out = _pan(sub + mid, 0.0) + np.stack([shock + dl, 0.92 * shock + dr], axis=1).astype(np.float32)
    for idx in range(150):
        frac = idx / 150.0
        st, ln = int((0.05 + (rain_dur_s - 0.35) * (frac ** 1.15)) * SR), int(rng.uniform(0.012, 0.055) * SR)
        tt = np.arange(ln, dtype=np.float32) / SR
        sp = np.sin(2.0 * math.pi * float(rng.uniform(4600.0, 11400.0)) * tt) * np.exp(-tt * rng.uniform(42.0, 110.0))
        mix_into_buffer(out, _pan(sp, float(rng.uniform(-0.92, 0.92))), st, gain=max(0.05, (0.24 - 0.15 * frac) * float(rng.uniform(0.7, 1.15))))
    fade = int(0.35 * SR)
    out[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    return np.tanh(out * 1.15).astype(np.float32)


def build_sfx_stem(out_path: Path | None = None) -> Path:
    target = Path(out_path) if out_path is not None else SFX_STEM_PATH
    rng = np.random.default_rng(_RNG_SEED)
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    bus += synth_room_tone(rng)
    _add(bus, synth_bullet_zip(rng, ev_s("bullet1_impact") - ev_s("bullet1_launch") + 0.02, -0.85, 0.0), ev_s("bullet1_launch"), 0.72)
    _add(bus, synth_bullet_impact_shatter(rng, False), ev_s("bullet1_impact"), 0.92)
    _add(bus, synth_whoosh(rng, 0.30, -0.72, 0.72), frame_s(192) - 0.06, 0.60)
    _add(bus, synth_pliers_click(rng, False), ev_s("pliers_tease_in"), 0.62)
    _add(bus, synth_blowtorch(rng, frame_s(450) - frame_s(301) + 0.08), frame_s(301), 0.56)
    _add(bus, synth_water_plunge(rng, frame_s(565) - ev_s("water_plunge") + 0.25), ev_s("water_plunge"), 0.80)
    _add(bus, synth_polariscope_chime(1.15), ev_s("cutaway_open"), 0.54)
    _add(bus, synth_bullet_zip(rng, 0.75, -0.75, 0.0), ev_s("bullet2_impact") - 0.73, 0.46)
    _add(bus, synth_bullet_impact_shatter(rng, True), ev_s("bullet2_impact"), 0.84)
    _add(bus, synth_pliers_click(rng, True), ev_s("pliers_snap"), 0.82)
    _add(bus, synth_crack_wave_zip(rng, ev_s("head_explode") - ev_s("crack_wave_start")), ev_s("crack_wave_start"), 0.86)
    _add(bus, synth_mach5_detonation(rng, frame_s(1716) - ev_s("head_explode") + 0.35), ev_s("head_explode"), 1.00)
    _add(bus, synth_whoosh(rng, DURATION_S - ev_s("loop_whip_start"), 0.58, -0.85, True), ev_s("loop_whip_start"), 0.68)

    bus = _filt(bus, "high", 26.0, 2)
    peak = float(np.max(np.abs(bus)))
    if peak > 0.90:
        bus *= 0.90 / peak
    edge = int(round(0.012 * SR))
    bus[:edge] *= np.linspace(0.0, 1.0, edge, dtype=np.float32)[:, None]
    bus[-edge:] *= np.linspace(1.0, 0.0, edge, dtype=np.float32)[:, None]
    _write_wav_pcm16(target, bus, SR)
    print(f"[SFX] Wrote {target} ({TOTAL_SAMPLES} samples, {DURATION_S:.3f}s @ {SR}Hz, peak={float(np.max(np.abs(bus))):.3f})")
    return target


build_sfx = generate_sfx = build_sfx_stem


def main() -> int:
    build_sfx_stem()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
