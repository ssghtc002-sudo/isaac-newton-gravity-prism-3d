"""gen_sfx.py — 3-Layer Hollywood Crash-Lab Foley Stem for Episode #11 `car-airbag`.
48000 Hz stereo 30.000s -> `audio/output/sfx_stem.wav`, synced ±0f to `car_airbag_contract.EV`.
"""
from __future__ import annotations

import math, sys, wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt
try:
    import soundfile as sf  # type: ignore[import-not-found]
except ImportError:
    sf = None

AUDIO_DIR = Path(__file__).resolve().parent
EP_DIR = AUDIO_DIR.parent
for _p in (AUDIO_DIR, EP_DIR / "src", EP_DIR.parent.parent / "src"):
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import car_airbag_contract as C  # noqa: E402
from studio_audio_dsp import mix_into_buffer, safe_pow  # noqa: E402

SR = 48000
N_SAMPLES = int(round(float(C.DURATION_S) * SR))
RNG = np.random.default_rng(11011)

def _wn(n: int) -> np.ndarray:
    return RNG.standard_normal(n).astype(np.float32)

def _bp(x: np.ndarray, lo: float, hi: float, order: int = 3) -> np.ndarray:
    lo_c, hi_c = max(20.0, float(lo)), min(float(hi), SR * 0.48)
    return sosfilt(butter(order, [lo_c, max(lo_c + 10.0, hi_c)], btype="bandpass", fs=SR, output="sos"), x, axis=0).astype(np.float32)

def _lp(x: np.ndarray, cut: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, min(float(cut), SR * 0.48), btype="low", fs=SR, output="sos"), x, axis=0).astype(np.float32)

def _hp(x: np.ndarray, cut: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, max(20.0, float(cut)), btype="high", fs=SR, output="sos"), x, axis=0).astype(np.float32)

def _pink(n: int) -> np.ndarray:
    f = np.fft.rfftfreq(n, d=1.0 / SR)
    sc = np.zeros_like(f)
    sc[1:] = 1.0 / np.sqrt(f[1:])
    y = np.fft.irfft(np.fft.rfft(RNG.standard_normal(n).astype(np.float64)) * sc, n=n).astype(np.float32)
    return y / (float(np.max(np.abs(y))) + 1e-8)

def _ad(n: int, att: float, dec: float, p: float = 1.6) -> np.ndarray:
    t = np.arange(n, dtype=np.float32) / SR
    return (np.clip(t / max(1e-4, att), 0.0, 1.0) * np.exp(-safe_pow(np.maximum(0.0, t - att) / max(1e-4, dec), p))).astype(np.float32)

def _asr(n: int, att: float, rel: float) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    na, nr = min(n, max(1, int(att * SR))), min(n, max(1, int(rel * SR)))
    env[:na] *= (0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, na)))).astype(np.float32)
    env[-nr:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, nr)))).astype(np.float32)
    return env

def _pan(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    ang = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (0.25 * math.pi)
    return np.stack([mono * math.cos(ang), mono * math.sin(ang)], axis=-1).astype(np.float32)

def _pan_sweep(mono: np.ndarray, p0: float, p1: float) -> np.ndarray:
    u = np.linspace(0.0, 1.0, len(mono), dtype=np.float32)
    ang = (np.clip(p0 + (p1 - p0) * (3 * u * u - 2 * u * u * u), -1.0, 1.0) + 1.0) * (0.25 * math.pi)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=-1).astype(np.float32)

def _norm(x: np.ndarray, peak: float = 0.92, drive: float = 0.0) -> np.ndarray:
    y = (np.tanh(x * drive) / math.tanh(drive)) if drive > 1e-4 else x
    return (y * (peak / (float(np.max(np.abs(y))) + 1e-8))).astype(np.float32)

def _place(buf: np.ndarray, frame: float, sig: np.ndarray, gain: float = 1.0, pan: float = 0.0) -> None:
    mix_into_buffer(buf, _pan(sig, pan) if sig.ndim == 1 else sig, int(round((float(frame) / float(C.FPS)) * SR)), gain)

def _room_tone_bed() -> np.ndarray:
    """Continuous Crash-Lab room tone + cabin hum (-36 dB), dropping softly in Stage 2 (f=301..870)."""
    n, t = N_SAMPLES, np.arange(N_SAMPLES, dtype=np.float32) / SR
    lab_l = _bp(_pink(n), 85.0, 720.0, 2) + 0.14 * _bp(_wn(n), 4200.0, 7800.0, 2)
    lab_r = _bp(_pink(n), 95.0, 760.0, 2) + 0.14 * _bp(_wn(n), 4400.0, 8100.0, 2)
    hum = 0.32 * np.sin(2 * math.pi * 58.0 * t) + 0.16 * np.sin(2 * math.pi * 116.0 * t + 0.4) + 0.25 * _bp(_pink(n), 42.0, 82.0, 2)
    s1 = np.stack([0.62 * lab_l + hum, 0.62 * lab_r + hum], axis=-1).astype(np.float32)
    s2 = np.stack([_bp(_pink(n), 60.0, 440.0, 2), _bp(_pink(n), 68.0, 460.0, 2)], axis=-1).astype(np.float32) * 1.45
    mask = np.zeros(n, dtype=np.float32)
    i0, i1, xf = int(round(C.BEATS["B2"][0] / C.FPS * SR)), int(round(C.BEATS["B3"][1] / C.FPS * SR)), int(round(0.18 * SR))
    mask[i0:i1] = 1.0
    mask[i0 - xf : i0] = np.linspace(0.0, 1.0, xf, dtype=np.float32)
    mask[i1 : i1 + xf] = np.linspace(1.0, 0.0, xf, dtype=np.float32)
    bed = s1 * (1.0 - mask)[:, None] + s2 * mask[:, None]
    bed *= (10.0 ** (-36.0 / 20.0)) / (float(np.sqrt(np.mean(bed.astype(np.float64) ** 2))) + 1e-9)
    dip = np.ones(n, dtype=np.float32)
    d0, d1, d2 = int(C.EV["bgm_silence_start"] / C.FPS * SR), int(C.EV["climax_peak"] / C.FPS * SR), int((C.EV["bgm_resume"] + 12) / C.FPS * SR)
    dip[d0:d1] = np.linspace(1.0, 0.22, max(1, d1 - d0), dtype=np.float32)
    dip[d1:d2] = np.linspace(0.30, 1.0, max(1, d2 - d1), dtype=np.float32)
    return (bed * dip[:, None] * _asr(n, 0.05, 0.08)[:, None]).astype(np.float32)

def _plastic_creak_swell() -> np.ndarray:
    """EV['hook_seam_glow'] (f=28): Crisp ABS stress creak + rising low sub tension swell."""
    n = int(round(0.88 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    st = _pan(0.55 * _lp(np.sin(2 * math.pi * np.cumsum(46.0 + 28.0 * (t / 0.88)) / SR) * _asr(n, 0.22, 0.24), 120.0), 0.0)
    for k in range(11):
        ml = int(round(RNG.uniform(0.024, 0.048) * SR))
        w, tm = _wn(ml), np.arange(ml, dtype=np.float32) / SR
        creak = (0.58 * _bp(w, 720.0, 2500.0) + 0.45 * _bp(w, 4600.0, 10400.0) + 0.35 * np.sin(2 * math.pi * RNG.uniform(1100, 2100) * tm)) * _ad(ml, 0.001, 0.016, 2.0)
        mix_into_buffer(st, _pan(creak, float(RNG.uniform(-0.28, 0.28))), int((0.03 + k * 0.068 + RNG.uniform(-0.008, 0.008)) * SR), 0.46)
    return _norm(st, 0.88, 1.15)

def _bumper_impact_warp() -> np.ndarray:
    """EV['bumper_impact'] (f=85): Heavy metallic crunch + 120->32 Hz time-warp sub-drop + 4-10 kHz windshield crack."""
    n = int(round(1.65 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    sub = _lp(np.sin(2 * math.pi * np.cumsum(32.0 + 88.0 * np.exp(-t / 0.24)) / SR) * _ad(n, 0.003, 0.68, 1.4), 160.0)
    metal = (0.72 * _bp(_pink(n), 220.0, 1850.0) + 0.35 * np.sin(2 * math.pi * 410.0 * t) * np.exp(-11.0 * t) + 0.28 * np.sin(2 * math.pi * 870.0 * t) * np.exp(-15.0 * t)) * _ad(n, 0.002, 0.34, 1.5)
    st = np.stack([0.92 * sub + 0.68 * metal, 0.92 * sub + 0.68 * np.roll(metal, 19)], axis=-1).astype(np.float32)
    mix_into_buffer(st, _pan(_bp(_wn(n), 4000.0, 10200.0) * _ad(n, 0.001, 0.16, 1.8), 0.08), int(0.012 * SR), 0.64)
    for _ in range(18):
        sl = int(round(RNG.uniform(0.022, 0.065) * SR))
        ts = np.arange(sl, dtype=np.float32) / SR
        tick = 0.55 * np.sin(2 * math.pi * RNG.uniform(4100.0, 8800.0) * ts) * np.exp(-42 * ts) + 0.60 * _bp(_wn(sl), 4200.0, 10000.0) * _ad(sl, 0.0004, 0.012, 2.2)
        mix_into_buffer(st, _pan(tick.astype(np.float32), float(RNG.uniform(-0.75, 0.75))), int(min(0.018 + RNG.exponential(0.18), 1.45) * SR), float(RNG.uniform(0.22, 0.44)))
    return _norm(st, 0.95, 1.32)

def _pretensioner_clack_zip() -> np.ndarray:
    """EV['pretensioner_fire'] (f=145): Sharp pyrotechnic CLACK-ZIP seatbelt lock."""
    n, zn = int(round(0.46 * SR)), int(round(0.24 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    sub = np.sin(2 * math.pi * (55.0 + 42.0 * np.exp(-38.0 * t)) * t) * _ad(n, 0.001, 0.065, 1.9)
    clack = (_bp(_wn(n), 950.0, 2600.0) + 0.75 * _bp(_wn(n), 4800.0, 11200.0)) * _ad(n, 0.0005, 0.022, 2.4)
    st = _pan(0.68 * sub + 0.95 * clack, -0.32)
    uz = np.linspace(0.0, 1.0, zn, dtype=np.float32)
    mod = 0.55 + 0.45 * np.sin(2 * math.pi * np.cumsum(90.0 + 180.0 * uz) / SR)
    zsig = (_bp(_wn(zn), 1600.0, 5200.0) * 0.75 + 0.38 * np.sin(2 * math.pi * np.cumsum(1400.0 + 2800.0 * uz) / SR)) * mod * _asr(zn, 0.015, 0.05)
    mix_into_buffer(st, _pan_sweep(zsig.astype(np.float32), -0.45, -0.10), int(0.032 * SR), 0.78)
    return _norm(st, 0.92, 1.25)

def _mems_electric_zip() -> np.ndarray:
    """EV['mems_pulse_start'] (f=198): Stereo electric current zip panning left-to-center."""
    dur, n = 1.62, int(round(1.62 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    u = t / dur
    ph = 2 * math.pi * np.cumsum(340.0 + 1750.0 * safe_pow(u, 1.35)) / SR
    buzz = (0.45 * np.sin(ph + 1.4 * np.sin(2 * math.pi * 120.0 * t)) + 0.26 * np.sin(2.5 * ph)) * _asr(n, 0.05, 0.14)
    sparks = _hp((RNG.random(n) > 0.988).astype(np.float32) * _wn(n) * 2.8 + 0.22 * _wn(n), 4400.0) * _asr(n, 0.04, 0.12)
    sub = 0.35 * np.sin(2 * math.pi * (62.0 + 28.0 * u) * t) * _asr(n, 0.08, 0.18)
    return _norm(_pan_sweep((sub + 0.68 * _bp(buzz, 260.0, 3200.0) + 0.42 * sparks).astype(np.float32), -0.88, 0.0), 0.88, 1.18)

def _squib_relay_spark() -> np.ndarray:
    """EV['squib_spark'] (f=440): Ultra-crisp micro-chamber electric relay tick-BZZZT!"""
    n, tn, bn = int(round(0.68 * SR)), int(round(0.035 * SR)), int(round(0.42 * SR))
    st = np.zeros((n, 2), dtype=np.float32)
    tt, tb = np.arange(tn, dtype=np.float32) / SR, np.arange(bn, dtype=np.float32) / SR
    tick = 0.65 * np.sin(2 * math.pi * 3850.0 * tt) * np.exp(-130 * tt) + 0.85 * _bp(_wn(tn), 4800.0, 11800.0) * _ad(tn, 0.0003, 0.007, 2.5)
    mix_into_buffer(st, _pan(tick.astype(np.float32), -0.10), 0, 0.95)
    arc = np.tanh(3.2 * np.sin(2 * math.pi * 420.0 * tb + 2.4 * np.sin(2 * math.pi * 1180.0 * tb))) * 0.42
    crackle = _bp(_wn(bn), 2400.0, 11200.0) * (0.45 + 0.55 * (RNG.random(bn) > 0.94))
    bzz = (0.55 * np.sin(2 * math.pi * 68.0 * tb) * _ad(bn, 0.002, 0.12, 1.7) + (arc + 0.88 * crackle) * _ad(bn, 0.002, 0.22, 1.5)).astype(np.float32)
    mix_into_buffer(st, np.stack([bzz, np.roll(bzz, 11)], axis=-1), int(0.028 * SR), 0.92)
    return _norm(st, 0.94, 1.28)

def _pellet_ignition() -> np.ndarray:
    """EV['rehook_pellet_burn'] (f=571): Igniting solid rocket-pellet crackle & thermal swell."""
    n = int(round(1.55 * SR))
    swell = safe_pow(np.linspace(0.0, 1.0, n, dtype=np.float32), 0.85) * _asr(n, 0.06, 0.26)
    sub, burn = _bp(_pink(n), 46.0, 110.0, 2) * swell * 0.65, _bp(_wn(n), 380.0, 2400.0) * swell * 0.58
    st = np.stack([sub + burn, sub + np.roll(burn, 23)], axis=-1).astype(np.float32)
    for k in range(42):
        pl = int(round(RNG.uniform(0.012, 0.032) * SR))
        pop = _bp(_wn(pl), 2200.0, 11500.0) * _ad(pl, 0.0005, 0.009, 2.2)
        mix_into_buffer(st, _pan(pop, float(RNG.uniform(-0.62, 0.62))), int((safe_pow(k / 41.0, 1.25) * 1.25 + RNG.uniform(0.0, 0.04)) * SR), float(RNG.uniform(0.28, 0.65)))
    return _norm(st, 0.90, 1.20)

def _nitrogen_jet_surge() -> np.ndarray:
    """EV['nitrogen_surge'] (f=640): Roaring pressurized nitrogen gas jet surging toward Beat 4."""
    dur, n = 3.85, int(round(3.85 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    env = (0.35 + 0.65 * safe_pow(np.sin(math.pi * np.clip(t / dur * 0.88 + 0.06, 0.0, 1.0)), 0.75)) * _asr(n, 0.14, 0.28)
    sub = _bp(_pink(n), 42.0, 96.0, 2) * (0.80 + 0.20 * np.sin(2 * math.pi * 14.0 * t))
    ml = _bp(_pink(n), 240.0, 1950.0) * (0.78 + 0.22 * np.sin(2 * math.pi * 19.0 * t))
    mr = _bp(_pink(n), 260.0, 2050.0) * (0.78 + 0.22 * np.sin(2 * math.pi * 17.5 * t + 1.1))
    st = np.stack([0.62 * sub + 0.68 * ml + 0.42 * _bp(_wn(n), 3800.0, 11600.0, 2), 0.62 * sub + 0.68 * mr + 0.42 * _bp(_wn(n), 4000.0, 11800.0, 2)], axis=-1) * env[:, None]
    return _norm(st.astype(np.float32), 0.92, 1.15)

def _climax_airbag_blast() -> np.ndarray:
    """EV['climax_peak'] (f=994): HERO CLIMAX — 45 Hz THOOM + violent plastic tear + 200 mph nylon whip-crack."""
    n = int(round(1.95 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    sub = _bp(np.tanh(1.65 * np.sin(2 * math.pi * np.cumsum(45.0 + 52.0 * np.exp(-t / 0.042)) / SR)) * _ad(n, 0.0015, 0.42, 1.45), 34.0, 92.0, 2)
    tl, tr = _bp(_pink(n), 220.0, 1980.0) * _ad(n, 0.001, 0.28, 1.55), _bp(_pink(n), 240.0, 2050.0) * _ad(n, 0.0012, 0.30, 1.55)
    wl, wr = _bp(_wn(n), 4000.0, 12000.0) * _ad(n, 0.0004, 0.11, 2.0), _bp(_wn(n), 4200.0, 12000.0) * _ad(n, 0.0005, 0.12, 2.0)
    st = np.stack([1.15 * sub + 0.85 * tl + 0.78 * wl, 1.15 * sub + 0.85 * tr + 0.78 * wr], axis=-1).astype(np.float32)
    for k in range(8):
        fl = int(round(0.045 * SR))
        flap = (_bp(_wn(fl), 520.0, 3400.0) * 0.65 + _bp(_wn(fl), 4800.0, 11400.0) * 0.75) * _ad(fl, 0.0005, 0.016, 2.1)
        mix_into_buffer(st, _pan(flap, -0.55 if k % 2 == 0 else 0.55), int((0.006 + k * 0.017) * SR), 0.52 * math.exp(-k * 0.16))
    return _norm(st, 0.98, 1.40)

def _no_vent_concrete_thud() -> np.ndarray:
    """EV['no_vent_hit'] (f=1300): Hard dull concrete-thud impact."""
    n = int(round(0.52 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    sub = _lp(np.sin(2 * math.pi * np.cumsum(38.0 + 48.0 * np.exp(-26.0 * t)) / SR) * _ad(n, 0.001, 0.14, 1.8), 130.0)
    slab, slap = _bp(_pink(n), 180.0, 960.0) * _ad(n, 0.0008, 0.075, 2.1), _bp(_wn(n), 2600.0, 6200.0) * _ad(n, 0.0005, 0.022, 2.5)
    return _norm(_pan((1.05 * sub + 0.75 * slab + 0.34 * slap).astype(np.float32), 0.04), 0.94, 1.35)

def _rewind_flash_zip() -> np.ndarray:
    """EV['rewind_flash'] (f=1380): Crisp 200 ms high-speed tape/optical rewind zip."""
    n = int(round(0.20 * SR))
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    ph = 2 * math.pi * np.cumsum(440.0 + 3800.0 * safe_pow(np.sin(math.pi * u), 0.85)) / SR
    flutter = _bp(_wn(n), 4200.0, 11500.0) * (0.4 + 0.6 * np.sin(2 * math.pi * 95.0 * u))
    return _norm(_pan_sweep(((0.58 * (np.sin(ph) + 0.35 * np.sin(2 * ph)) + 0.52 * flutter) * safe_pow(np.sin(math.pi * u), 0.9)).astype(np.float32), 0.58, -0.58), 0.88, 1.15)

def _vent_pssh_rush() -> np.ndarray:
    """EV['vent_open']..B5 end: Soft rushing pressurized nitrogen vent PSSSSSHHH."""
    n = int(round(((C.BEATS["B5"][1] - C.EV["vent_open"]) / float(C.FPS) + 0.25) * SR))
    pressure = safe_pow(np.clip(1.0 - 0.72 * np.linspace(0.0, 1.0, n, dtype=np.float32), 0.0, 1.0), 1.2) * _asr(n, 0.06, 0.42)
    st = np.stack([0.65 * _bp(_wn(n), 1900.0, 9800.0, 2) + 0.48 * _bp(_pink(n), 280.0, 1250.0, 2), 0.65 * _bp(_wn(n), 2100.0, 10200.0, 2) + 0.48 * _bp(_pink(n), 310.0, 1300.0, 2)], axis=-1) * pressure[:, None]
    return _norm(st.astype(np.float32), 0.84)

def _pillow_cushion_thump() -> np.ndarray:
    """EV['pillow_cushion'] (f=1510): Soft damped cushioned pillow catch thump."""
    n = int(round(0.48 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    sub = _lp(np.sin(2 * math.pi * np.cumsum(40.0 + 26.0 * np.exp(-14.0 * t)) / SR) * _ad(n, 0.018, 0.16, 1.5), 110.0)
    puff, fabric = _bp(_pink(n), 140.0, 680.0, 2) * _ad(n, 0.022, 0.15, 1.4), _bp(_wn(n), 1800.0, 4600.0, 2) * _ad(n, 0.015, 0.09, 1.6)
    return _norm(_pan((0.88 * sub + 0.68 * puff + 0.20 * fabric).astype(np.float32), -0.06), 0.82)

def _whip_pan_whoosh(dur: float = 1.06, p0: float = -0.62, p1: float = 0.62) -> np.ndarray:
    """Smooth stereo whip-pan whoosh (`f=1736..1800`) looping cleanly into `f=1`."""
    n = int(round(dur * SR))
    bell = safe_pow(np.sin(math.pi * np.linspace(0.0, 1.0, n, dtype=np.float32)), 1.65)
    sub = _bp(np.sin(2 * math.pi * np.cumsum(52.0 + 26.0 * bell) / SR).astype(np.float32), 36.0, 92.0, 2) * bell
    return _norm(_pan_sweep((0.46 * sub + 0.62 * _bp(_pink(n), 240.0, 2100.0, 2) * bell + 0.24 * _bp(_wn(n), 3800.0, 9600.0, 2) * safe_pow(bell, 1.4)).astype(np.float32), p0, p1), 0.82)

def _write_wav(path: Path, buf: np.ndarray) -> None:
    if sf is not None:
        sf.write(str(path), buf.astype(np.float32), SR, subtype="FLOAT")
        return
    pcm = np.round(np.clip(buf, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())

def build_sfx(out_wav: Path | None = None) -> Path:
    out_dir = EP_DIR / "audio" / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_wav or (out_dir / "sfx_stem.wav")
    ev, buf = C.EV, _room_tone_bed()
    for key, sig, gain in (
        ("hook_seam_glow", _plastic_creak_swell(), 0.58),
        ("bumper_impact", _bumper_impact_warp(), 0.92),
        ("pretensioner_fire", _pretensioner_clack_zip(), 0.78),
        ("mems_pulse_start", _mems_electric_zip(), 0.66),
        ("squib_spark", _squib_relay_spark(), 0.82),
        ("rehook_pellet_burn", _pellet_ignition(), 0.74),
        ("nitrogen_surge", _nitrogen_jet_surge(), 0.72),
        ("cover_rupture_start", _whip_pan_whoosh(0.42, 0.25, -0.25), 0.34),
        ("climax_peak", _climax_airbag_blast(), 1.00),
        ("no_vent_hit", _no_vent_concrete_thud(), 0.90),
        ("rewind_flash", _rewind_flash_zip(), 0.76),
        ("vent_open", _vent_pssh_rush(), 0.68),
        ("pillow_cushion", _pillow_cushion_thump(), 0.74),
        ("payoff_exhale", _whip_pan_whoosh(0.70, -0.18, 0.18), 0.22),
    ):
        _place(buf, ev[key], sig, gain=gain)
    f_lp0, f_lp1 = C.SUBSHOTS["6B_loop_return"]
    _place(buf, f_lp0, _whip_pan_whoosh((f_lp1 - f_lp0) / float(C.FPS), -0.62, 0.62), gain=0.58)
    peak = float(np.max(np.abs(buf)))
    if peak > 0.94:
        buf *= 0.94 / peak
    edge = int(round(0.008 * SR))
    ramp = np.linspace(0.0, 1.0, edge, dtype=np.float32)[:, None]
    buf[:edge] *= ramp
    buf[-edge:] *= ramp[::-1]
    _write_wav(target, buf)
    print(f"[SFX] Wrote {target.name} ({C.DURATION_S:.3f}s @ {SR} Hz, peak={float(np.max(np.abs(buf))):.3f})")
    return target

if __name__ == "__main__":
    build_sfx()
