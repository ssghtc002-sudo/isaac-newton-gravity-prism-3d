"""
gen_sfx.py — 3-Layer Hollywood/ASMR Tabletop Foley for `impossible-ai-chip` (V17).
48000 Hz stereo float32 -> `audio/output/sfx_stem.wav`, exact 30.0s, synced ±1f to `C.EV`.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_DIR = AUDIO_DIR.parent
SRC_DIR = EP_DIR / "src"
for _p in (str(AUDIO_DIR), str(SRC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chip_contract as C  # noqa: E402

SR = 48000
N_SAMPLES = int(round(C.DURATION_S * SR))
RNG = np.random.default_rng(17017)


def _bp(x: np.ndarray, lo: float, hi: float, order: int = 3) -> np.ndarray:
    return sosfilt(butter(order, [lo, min(hi, SR * 0.48)], btype="bandpass", fs=SR, output="sos"), x).astype(np.float32)


def _lp(x: np.ndarray, cut: float, order: int = 3) -> np.ndarray:
    return sosfilt(butter(order, min(cut, SR * 0.48), btype="low", fs=SR, output="sos"), x).astype(np.float32)


def _hp(x: np.ndarray, cut: float, order: int = 3) -> np.ndarray:
    return sosfilt(butter(order, max(cut, 20.0), btype="high", fs=SR, output="sos"), x).astype(np.float32)


def _add(buf: np.ndarray, frame: float, sig: np.ndarray, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = int(round((frame / float(C.FPS)) * SR))
    if i0 >= N_SAMPLES:
        return
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    n = min(len(sig), N_SAMPLES - i0)
    if n <= 0:
        return
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * 0.25 * np.pi
    buf[i0 : i0 + n, 0] += sig[:n] * (gain * float(np.cos(ang)))
    buf[i0 : i0 + n, 1] += sig[:n] * (gain * float(np.sin(ang)))


def _room_tone() -> np.ndarray:
    """Subtle workshop room-tone bed at -42 dBFS."""
    n = RNG.standard_normal((N_SAMPLES, 2)).astype(np.float32)
    bed = np.stack([_bp(n[:, ch], 75.0, 950.0, 2) for ch in range(2)], axis=1)
    t = np.arange(N_SAMPLES, dtype=np.float32) / SR
    hum = 0.12 * np.sin(2.0 * np.pi * 60.0 * t) + 0.06 * np.sin(2.0 * np.pi * 120.0 * t)
    bed += hum[:, None].astype(np.float32)
    rms = float(np.sqrt(np.mean(bed * bed)) + 1e-9)
    return bed * (10.0 ** (-42.0 / 20.0) / rms)


def _whirr(dur: float = 0.58) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    env = np.minimum(t / 0.03, 1.0) * np.exp(-3.2 * np.maximum(t - 0.36, 0.0))
    freq = 280.0 + 460.0 * np.minimum(t / 0.14, 1.0) - 180.0 * np.maximum(t - 0.38, 0.0)
    ph = 2.0 * np.pi * np.cumsum(freq) / SR
    motor = 0.55 * np.sin(ph) + 0.28 * np.sin(2.0 * ph) + 0.14 * np.sin(4.0 * ph)
    gear = _bp(RNG.standard_normal(len(t)).astype(np.float32), 1800.0, 6800.0) * 0.45
    return ((motor + gear) * env).astype(np.float32)


def _clink(dur: float = 0.28, freqs: tuple[float, ...] = (3250.0, 5120.0, 7890.0)) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    sig = sum(np.sin(2.0 * np.pi * f * t) * np.exp(-(14.0 + 4.0 * i) * t) for i, f in enumerate(freqs))
    tick = _hp(RNG.standard_normal(len(t)).astype(np.float32), 4500.0) * np.exp(-95.0 * t) * 0.5
    return (0.42 * sig + tick).astype(np.float32)


def _click_snap(dur: float = 0.14, base_hz: float = 1650.0, body_hz: float = 210.0) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    sub = np.sin(2.0 * np.pi * body_hz * t) * np.exp(-42.0 * t) * 0.55
    mid = _bp(RNG.standard_normal(len(t)).astype(np.float32), base_hz * 0.7, base_hz * 2.4) * np.exp(-65.0 * t)
    hi = np.sin(2.0 * np.pi * base_hz * 2.2 * t) * np.exp(-85.0 * t) * 0.35
    return (sub + 0.85 * mid + hi).astype(np.float32)


def _thud(dur: float = 0.38, f0: float = 128.0, f1: float = 44.0) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    freq = f1 + (f0 - f1) * np.exp(-26.0 * t)
    sub = np.sin(2.0 * np.pi * np.cumsum(freq) / SR) * np.exp(-10.5 * t)
    wood = _bp(RNG.standard_normal(len(t)).astype(np.float32), 180.0, 1100.0) * np.exp(-28.0 * t) * 0.55
    slap = _bp(RNG.standard_normal(len(t)).astype(np.float32), 2200.0, 6200.0) * np.exp(-90.0 * t) * 0.25
    return (0.90 * sub + wood + slap).astype(np.float32)


def _shimmer(dur: float = 1.05, freqs: tuple[float, ...] = (1320.0, 1980.0, 2640.0, 3960.0)) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * np.clip(t / dur, 0.0, 1.0))) ** 1.6
    sig = sum((0.35 / (i + 1)) * np.sin(2.0 * np.pi * f * t + 0.4 * np.sin(8.0 * t)) for i, f in enumerate(freqs))
    air = _bp(RNG.standard_normal(len(t)).astype(np.float32), 5500.0, 12500.0) * 0.14
    return ((sig + air) * env).astype(np.float32)


def _pneumatic_slide(dur: float = 0.85) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    env = np.minimum(t / 0.08, 1.0) * np.exp(-3.4 * np.maximum(t - 0.52, 0.0))
    hiss = _bp(RNG.standard_normal(len(t)).astype(np.float32), 2400.0, 9500.0) * 0.42
    rail = _bp(RNG.standard_normal(len(t)).astype(np.float32), 260.0, 1250.0) * 0.50
    hum = 0.22 * np.sin(2.0 * np.pi * (145.0 + 45.0 * t / dur) * t)
    return ((hiss + rail + hum) * env).astype(np.float32)


def _vacuum_hum(dur: float = 3.2) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    env = np.minimum(t / 0.18, 1.0) * np.minimum((dur - t) / 0.25, 1.0)
    strobe = 0.5 + 0.5 * np.sin(2.0 * np.pi * 48.0 * t)
    tone = 0.30 * np.sin(2.0 * np.pi * 8800.0 * t) * strobe + 0.25 * np.sin(2.0 * np.pi * 190.0 * t)
    whine = _bp(RNG.standard_normal(len(t)).astype(np.float32), 6200.0, 11500.0) * 0.16
    return ((tone + whine) * env).astype(np.float32)


def _laser_zap(dur: float = 0.32) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    freq = 620.0 + 5400.0 * np.exp(-32.0 * t)
    zap = np.sin(2.0 * np.pi * np.cumsum(freq) / SR) * np.exp(-13.0 * t)
    ping = np.sin(2.0 * np.pi * 4120.0 * t) * np.exp(-18.0 * t) * 0.38
    crack = _hp(RNG.standard_normal(len(t)).astype(np.float32), 4800.0) * np.exp(-55.0 * t) * 0.45
    return (0.72 * zap + ping + crack).astype(np.float32)


def _plasma_detonation(dur: float = 1.45) -> np.ndarray:
    """Hero Climax: 45 Hz sub-bass plasma boom + electric UV crackle."""
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    f_sub = 45.0 + 78.0 * np.exp(-18.0 * t)
    sub = np.sin(2.0 * np.pi * np.cumsum(f_sub) / SR) * np.exp(-2.6 * t)
    mid = _bp(RNG.standard_normal(len(t)).astype(np.float32), 220.0, 1900.0) * np.exp(-5.8 * t) * 0.70
    sparks = (RNG.random(len(t)) > 0.996).astype(np.float32) * RNG.standard_normal(len(t)).astype(np.float32)
    crackle = _hp(sparks * 3.5 + RNG.standard_normal(len(t)).astype(np.float32) * 0.35, 3800.0) * np.exp(-3.8 * t)
    return np.tanh(1.25 * (1.05 * sub + mid + 0.65 * crackle)).astype(np.float32)


def _sand_pour(dur: float = 0.95) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    env = np.minimum(t / 0.10, 1.0) * np.exp(-2.4 * np.maximum(t - 0.55, 0.0))
    grains = RNG.standard_normal(len(t)).astype(np.float32) * (0.55 + 0.45 * np.sin(2.0 * np.pi * 23.0 * t))
    return (_bp(grains, 3600.0, 12800.0) * env * 0.72).astype(np.float32)


def _whoosh(dur: float = 0.72) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * np.clip(t / dur, 0.0, 1.0))) ** 1.8
    raw = RNG.standard_normal(len(t)).astype(np.float32)
    return ((0.65 * _bp(raw, 280.0, 1800.0) + 0.45 * _bp(raw, 1800.0, 6200.0)) * env).astype(np.float32)


def generate_sfx(out_wav: Path | None = None) -> Path:
    out_dir = EP_DIR / "audio" / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_wav or (out_dir / "sfx_stem.wav")
    ev = C.EV
    buf = _room_tone()

    _add(buf, ev["screw_unspin"], _whirr(0.58), gain=0.46, pan=-0.22)
    _add(buf, ev["screw_bin_clink"], _clink(0.28), gain=0.48, pan=0.25)
    _add(buf, ev["caliper_snap"], _click_snap(0.14, 1950.0, 240.0), gain=0.52, pan=-0.12)
    _add(buf, ev["nanogrid_pulse"], _shimmer(1.10), gain=0.42, pan=0.0)

    _add(buf, ev["euv_drop_thud"], _thud(0.40, 122.0, 42.0), gain=0.78, pan=0.0)
    _add(buf, ev["bus_drop_click"], _click_snap(0.16, 1520.0, 190.0), gain=0.56, pan=-0.28)
    _add(buf, ev["euv_door_slide"], _pneumatic_slide(0.88), gain=0.48, pan=0.14)

    _add(buf, ev["tin_stream_start"], _vacuum_hum(3.40), gain=0.22, pan=0.0)
    _add(buf, ev["laser_pulse_1"], _laser_zap(0.32), gain=0.62, pan=-0.10)
    _add(buf, ev["laser_pulse_2_plasma"], _plasma_detonation(1.48), gain=0.95, pan=0.0)

    _add(buf, ev["germany_mirror_reveal"], _shimmer(0.92, (1760.0, 2637.0, 3520.0, 5274.0)), gain=0.44, pan=0.08)
    _add(buf, ev["bump_caliper_ping"], _clink(0.30, (2860.0, 4410.0, 6920.0)), gain=0.46, pan=-0.06)

    _add(buf, ev["sand_pour_shimmer"], _sand_pour(0.95), gain=0.48, pan=-0.26)
    _add(buf, ev["cuda_rail_lock"], _thud(0.24, 185.0, 72.0), gain=0.68, pan=0.10)
    _add(buf, ev["cuda_rail_lock"], _click_snap(0.12, 2200.0, 280.0), gain=0.48, pan=0.10)

    block_frames = [
        ev["ai_block_1"], ev["ai_block_1"] + 18,
        ev["ai_block_2"], ev["ai_block_2"] + 18,
        ev["ai_block_3"], ev["ai_block_3"] + 18,
    ]
    for idx, bf in enumerate(block_frames):
        pan = -0.22 if idx % 2 == 0 else 0.22
        _add(buf, bf, _click_snap(0.15, 1380.0 + idx * 140.0, 165.0 + idx * 14.0), gain=0.58, pan=pan)

    _add(buf, ev["loop_whip_start"], _whoosh(0.75), gain=0.45, pan=0.0)

    peak = float(np.max(np.abs(buf)))
    if peak > 0.94:
        buf *= 0.94 / peak
    sf.write(str(target), buf.astype(np.float32), SR, subtype="FLOAT")
    print(f"[SFX] Wrote {target.name} ({C.DURATION_S:.1f}s @ {SR} Hz, peak={float(np.max(np.abs(buf))):.3f})")
    return target


if __name__ == "__main__":
    generate_sfx()
