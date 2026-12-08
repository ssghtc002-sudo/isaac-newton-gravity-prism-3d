"""gen_sfx.py — 3-Layer Synced Foley & High-Altitude Atmospheric Room Tone (`±1f` to `EV`, <= 210 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, filtfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import nuke_contract as C  # noqa: E402
from studio_audio_dsp import mix_into_buffer  # noqa: E402

SR = 48000
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _f2s(frame: int) -> int:
    return int(round((frame / C.FPS) * SR))


def _bp(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    b, a = butter(3, [lo / (SR * 0.5), hi / (SR * 0.5)], btype="band")
    return filtfilt(b, a, x).astype(np.float32)


def _lp(x: np.ndarray, cut: float) -> np.ndarray:
    b, a = butter(3, cut / (SR * 0.5), btype="low")
    return filtfilt(b, a, x).astype(np.float32)


def _sub_impact(dur: float, f0: float, f1: float, rng: np.random.Generator, crack: float = 0.35) -> np.ndarray:
    """3-layer cinematic impact: Sub (40-80Hz) + Mid punch (200-1800Hz) + High transient (4-10kHz)."""
    t = np.linspace(0.0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
    phase = 2.0 * np.pi * (f1 * t + (f0 - f1) * (1.0 - np.exp(-t * 9.0)) / 9.0)
    sub = np.sin(phase) * np.exp(-t * (4.2 / max(0.3, dur)))
    mid = _bp(rng.standard_normal(t.size).astype(np.float32), 220.0, 1800.0) * np.exp(-t * 14.0) * 0.55
    hi = _bp(rng.standard_normal(t.size).astype(np.float32), 4000.0, 11000.0) * np.exp(-t * 38.0) * crack
    return (sub * 0.85 + mid + hi).astype(np.float32)


def _ping(freq: float, dur: float = 0.22) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
    return (np.sin(2.0 * np.pi * freq * t) + 0.35 * np.sin(2.0 * np.pi * freq * 2.02 * t)) * np.exp(-t * 18.0)


def generate_sfx() -> Path:
    SFX_WAV.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(19450716)
    n_tot = int(round(C.DURATION_S * SR))
    L = np.zeros(n_tot, dtype=np.float32)
    R = np.zeros(n_tot, dtype=np.float32)

    # 1. Room Tone & High-Altitude Air Rush Bed (loud during Beat-1 drop, quiet atmospheric hum in freeze)
    noise_l = _bp(rng.standard_normal(n_tot).astype(np.float32), 90.0, 1400.0)
    noise_r = _bp(rng.standard_normal(n_tot).astype(np.float32), 95.0, 1450.0)
    env_air = np.full(n_tot, 0.035, dtype=np.float32)
    f_frz = _f2s(C.EV["time_freeze"])
    env_air[:f_frz] = np.linspace(0.28, 0.06, f_frz, dtype=np.float32)
    f_blast = _f2s(C.EV["shell_break_blast"])
    env_air[f_blast:] = np.linspace(0.24, 0.08, n_tot - f_blast, dtype=np.float32)
    L += noise_l * env_air
    R += noise_r * env_air

    # 2. Altimeter double radar chirp (f=128, 140)
    for df in (0, 10):
        beep = _ping(2680.0, 0.14) * 0.42
        mix_into_buffer(L, beep, _f2s(C.EV["altimeter_pulse"] + df), 0.9)
        mix_into_buffer(R, beep, _f2s(C.EV["altimeter_pulse"] + df), 0.9)

    # 3. Cutaway hydraulic unlock & metallic air-slice (f=148)
    dur_c = 1.25
    tc = np.linspace(0.0, dur_c, int(dur_c * SR), endpoint=False, dtype=np.float32)
    swoosh = _bp(rng.standard_normal(tc.size).astype(np.float32), 380.0, 3200.0) * np.sin(np.pi * tc / dur_c) ** 1.6
    latch = _sub_impact(0.35, 190.0, 62.0, rng, crack=0.45) * 0.55
    mix_into_buffer(L, latch, _f2s(C.EV["cutaway_open"]), 0.8)
    mix_into_buffer(R, latch, _f2s(C.EV["cutaway_open"]) + 60, 0.8)
    mix_into_buffer(L, swoosh * 0.25, _f2s(C.EV["cutaway_open"] + 8), 0.8)
    mix_into_buffer(R, swoosh * 0.35, _f2s(C.EV["cutaway_open"] + 8), 1.0)

    # 4. Simultaneous explosive lenses ignition (f=250) + deep inward compression sweep (f=365..685)
    det = _sub_impact(0.95, 150.0, 44.0, rng, crack=0.65)
    mix_into_buffer(L, det, _f2s(C.EV["explosives_fire"]), 0.85)
    mix_into_buffer(R, det, _f2s(C.EV["explosives_fire"]), 0.85)

    dur_sq = 5.2
    ts = np.linspace(0.0, dur_sq, int(dur_sq * SR), endpoint=False, dtype=np.float32)
    f_sw = 42.0 + 78.0 * (ts / dur_sq) ** 2.0
    sq = np.sin(2.0 * np.pi * np.cumsum(f_sw) / SR) * np.sin(np.pi * ts / dur_sq) ** 0.7 * 0.48
    mix_into_buffer(L, sq, _f2s(C.EV["shockwave_start"]), 0.9)
    mix_into_buffer(R, sq, _f2s(C.EV["shockwave_start"]), 0.9)

    # Critical mass lock thump (f=685)
    crit = _sub_impact(0.75, 110.0, 40.0, rng, crack=0.50)
    mix_into_buffer(L, crit, _f2s(C.EV["critical_mass"]), 0.85)
    mix_into_buffer(R, crit, _f2s(C.EV["critical_mass"]), 0.85)

    # 5. Exponential neutron fission ping cascade (f=780..1080)
    ping_frames = [780, 845, 852, 859, 920, 926, 932, 938, 945, 952, 960, 968, 976, 985, 995, 1005, 1015, 1028, 1042, 1058]
    for i, pf in enumerate(ping_frames):
        freq = 880.0 + i * 110.0
        p = _ping(freq, 0.16) * (0.28 + 0.012 * i)
        pan = 0.5 + 0.35 * np.sin(i * 1.9)
        mix_into_buffer(L, p, _f2s(pf), float(1.0 - pan * 0.5))
        mix_into_buffer(R, p, _f2s(pf), float(0.5 + pan * 0.5))

    # 6. Light-speed violet X-ray shimmer (f=1460) + Stage-2 crush + Miniature Star ignition (f=1715)
    dur_x = 1.8
    tx = np.linspace(0.0, dur_x, int(dur_x * SR), endpoint=False, dtype=np.float32)
    xr = (np.sin(2.0 * np.pi * (1200.0 + 2400.0 * tx / dur_x) * tx) * 0.22 + _bp(rng.standard_normal(tx.size).astype(np.float32), 2500.0, 9500.0) * 0.25) * np.exp(-tx * 1.8)
    mix_into_buffer(L, xr, _f2s(C.EV["xray_race_start"]), 0.85)
    mix_into_buffer(R, xr, _f2s(C.EV["xray_race_start"]) + 90, 0.85)

    star = _sub_impact(1.65, 96.0, 38.0, rng, crack=0.45)
    t_st = np.linspace(0.0, 1.65, star.size, endpoint=False, dtype=np.float32)
    chord = (np.sin(2 * np.pi * 220 * t_st) + 0.6 * np.sin(2 * np.pi * 330 * t_st) + 0.4 * np.sin(2 * np.pi * 440 * t_st)) * np.exp(-t_st * 1.4) * 0.25
    mix_into_buffer(L, star * 0.9 + chord, _f2s(C.EV["fusion_star_ignite"]), 0.95)
    mix_into_buffer(R, star * 0.9 + chord, _f2s(C.EV["fusion_star_ignite"]), 0.95)

    # 7. Beat-6 shell break & subterranean mid-air detonation shockwave (f=1970)
    boom = _sub_impact(2.1, 88.0, 32.0, rng, crack=0.72)
    rumble = _lp(rng.standard_normal(boom.size).astype(np.float32), 240.0) * np.exp(-np.linspace(0, 3.2, boom.size)) * 0.65
    mix_into_buffer(L, boom + rumble, _f2s(C.EV["shell_break_blast"]), 0.95)
    mix_into_buffer(R, boom + rumble, _f2s(C.EV["shell_break_blast"]) + 120, 0.95)

    stereo = np.stack([L, R], axis=1)
    pk = float(np.max(np.abs(stereo))) or 1.0
    if pk > 0.92:
        stereo *= 0.92 / pk
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(SFX_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"[SFX] Wrote 3-layer synced Foley stem -> {SFX_WAV.name} ({C.DURATION_S:.2f}s)", flush=True)
    return SFX_WAV


if __name__ == "__main__":
    generate_sfx()
