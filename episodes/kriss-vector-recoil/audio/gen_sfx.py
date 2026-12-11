"""gen_sfx.py — Hard-Hitting .45 ACP Super-V & 1,200 RPM Full-Auto Rapid-Fire Foley (<= 330 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
if str(EP_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(EP_ROOT / "src"))

import vector_contract as C  # noqa: E402

SR, N_SAMPLES = 48000, int(round(C.DURATION_S * 48000))
SAMPLES_DIR, SFX_WAV = AUDIO_DIR / "samples", AUDIO_DIR / "output" / "sfx_stem.wav"


def _bp(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, [max(20.0, lo), min(SR * 0.48, hi)], btype="bandpass", fs=SR, output="sos"), x)
def _lp(x: np.ndarray, cut: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, min(SR * 0.48, cut), btype="lowpass", fs=SR, output="sos"), x)
def _hp(x: np.ndarray, cut: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, max(20.0, cut), btype="highpass", fs=SR, output="sos"), x)
def _norm(x: np.ndarray) -> np.ndarray:
    pk = float(np.max(np.abs(x)))
    return x / pk if pk > 1e-9 else x
def _soft_clip(x: np.ndarray, drive: float = 1.32) -> np.ndarray:
    u = x * drive
    return (u / np.sqrt(1.0 + u * u)) / (drive / np.sqrt(1.0 + drive * drive))
def _pinkish(rng: np.random.Generator, n: int) -> np.ndarray:
    wn = rng.standard_normal(n)
    p = 0.76 * _lp(wn, 680.0, order=1) + 0.24 * _lp(wn, 2900.0, order=1)
    return p / (float(np.std(p)) + 1e-9)
def _delay(x: np.ndarray, ms: float) -> np.ndarray:
    d, out = int(round(ms * 1e-3 * SR)), np.zeros_like(x)
    if 0 < d < len(x):
        out[d:] = x[:-d]
    return out


def _load_sample(name: str) -> np.ndarray | None:
    p = SAMPLES_DIR / name
    if not p.is_file():
        return None
    with wave.open(str(p), "rb") as wf:
        ch = wf.getnchannels()
        arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
    return np.column_stack([arr, arr]) if ch == 1 else arr.reshape(-1, ch)[:, :2]


def _mix(buf: np.ndarray, sig: np.ndarray, t_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = int(round(t_s * SR))
    if i0 < 0:
        sig, i0 = sig[-i0:], 0
    n = min(len(sig), len(buf) - i0)
    if i0 >= len(buf) or n <= 0:
        return
    if sig.ndim == 2:
        buf[i0 : i0 + n] += sig[:n] * gain
        return
    ang = (pan + 1.0) * (np.pi / 4.0)
    buf[i0 : i0 + n, 0] += sig[:n] * (gain * float(np.cos(ang)))
    buf[i0 : i0 + n, 1] += sig[:n] * (gain * float(np.sin(ang)))


def _hangar_ambient_bed(rng: np.random.Generator) -> np.ndarray:
    """Aerospace testing hangar ambience: subtle HVAC air rush + steel room tone."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        tiled = np.tile(wind, (int(np.ceil(N_SAMPLES / len(wind))) + 1, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 65.0, 380.0) * 0.010
    t = np.arange(N_SAMPLES) / SR
    hum = (0.65 * np.sin(2 * np.pi * 60.0 * t) + 0.35 * np.sin(2 * np.pi * 120.0 * t)) * 0.0016
    for c in range(2):
        bed[:, c] += _bp(_pinkish(rng, N_SAMPLES), 220.0, 2200.0) * 0.0024 + _bp(_pinkish(rng, N_SAMPLES), 2800.0, 7200.0) * 0.0010 + hum
    return bed


def _shot_45acp(
    rng: np.random.Generator, pd_a: np.ndarray | None, pd_b: np.ndarray | None,
    slowmo: bool = False, rapid: bool = False, pitch_jit: float = 1.0, alt: int = 0,
) -> np.ndarray:
    """Crisp .45 ACP shot: razor transient crack + heavy subsonic chest punch + PD gunshot layers."""
    dur = 1.40 if slowmo else (0.095 if rapid else 1.15)
    n, t = int(dur * SR), np.arange(int(dur * SR)) / SR
    pink, wn = _pinkish(rng, n), rng.standard_normal(n)

    atk = 1.0 - np.exp(-t / (0.0014 if slowmo else (0.00028 if rapid else 0.00042)))
    snap = _norm(_bp(pink, 420.0, 2800.0)) * atk * np.exp(-t / (0.022 if slowmo else (0.0068 if rapid else 0.0092)))
    crack = _norm(_bp(wn, 2100.0, 6800.0)) * atk * np.exp(-t / (0.009 if slowmo else (0.0028 if rapid else 0.0038)))
    bore = (0.62 * np.sin(2 * np.pi * (510.0 if slowmo else 780.0) * pitch_jit * t) * np.exp(-t / (0.012 if slowmo else 0.0065))
            + 0.44 * np.sin(2 * np.pi * (1260.0 if slowmo else 1720.0) * pitch_jit * t) * np.exp(-t / 0.0045)) * atk
    layer_a = _soft_clip(_norm(0.76 * snap + 0.56 * crack + 0.48 * bore), 1.44)

    f0, f1 = ((92.0, 28.0) if slowmo else (132.0 * pitch_jit, 42.0 if rapid else 36.0))
    phi = 2.0 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / (0.042 if slowmo else (0.013 if rapid else 0.019)))) / SR
    sub_env = (1.0 - np.exp(-t / 0.0006)) * np.exp(-t / (0.24 if slowmo else (0.026 if rapid else 0.130)))
    layer_b = _norm(_hp((np.sin(phi) + 0.38 * np.sin(2 * phi) * np.exp(-t / 0.022)) * sub_env, 26.0))
    bark = _soft_clip(_norm(_bp(pink, 150.0, 1050.0, order=3)) * np.exp(-t / (0.088 if slowmo else (0.018 if rapid else 0.042))), 1.32)
    dry = 1.12 * layer_a + (1.05 if rapid else 1.16) * layer_b + 0.96 * bark

    if rapid:
        st = np.column_stack([dry, _delay(dry, 0.35) * 0.98])
        smp = pd_a if (alt % 2 == 0 and pd_a is not None) else (pd_b if pd_b is not None else pd_a)
        if smp is not None:
            m = min(n, len(smp))
            for c in range(2):
                st[:m, c] += _bp(smp[:m, c], 220.0, 5200.0) * 0.62 * np.exp(-t[:m] / 0.022)
        st *= np.clip((dur - t) / 0.014, 0.0, 1.0)[:, None]
        return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.24)

    ref = 0.70 * bark + 0.30 * _lp(layer_a, 2400.0)
    r1, r2, r3 = _bp(ref, 180.0, 2400.0), _bp(ref, 130.0, 1300.0), _bp(ref, 85.0, 620.0)
    st = np.column_stack([
        dry + 0.32 * _delay(r1, 29.0) + 0.21 * _delay(r2, 71.0) + 0.14 * _delay(r3, 142.0),
        dry + 0.30 * _delay(r1, 35.5) + 0.20 * _delay(r2, 81.0) + 0.13 * _delay(r3, 158.0),
    ])
    for smp, g in ((pd_a, 0.56), (pd_b, 0.38)):
        if smp is not None:
            m = min(n, len(smp))
            for c in range(2):
                st[:m, c] += _lp(smp[:m, c], 1650.0 if slowmo else 4000.0) * g * np.exp(-t[:m] / 0.62)
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.20)


def _muzzle_flip_whip(rng: np.random.Generator) -> np.ndarray:
    """Short upward kinetic recoil whip contrasting normal gun muzzle climb against flat Vector shot."""
    n = int(0.36 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / 0.36
    body = np.sin(2 * np.pi * np.cumsum(160.0 + 420.0 * (u ** 1.3)) / SR) * (1.0 - np.exp(-t / 0.018)) * np.exp(-t / 0.11)
    air = _norm(_bp(wn, 260.0, 1800.0)) * np.sin(np.pi * np.clip(u * 1.15, 0.0, 1.0)) ** 1.4
    mono = _soft_clip(_norm(0.65 * body + 0.72 * air), 1.18)
    return np.column_stack([mono * 0.90, _delay(mono, 3.2) * 0.90])


def _sapphire_cutaway_reveal(rng: np.random.Generator) -> np.ndarray:
    """Sapphire-glass side housing transition: crisp CNC latch + optical shimmer."""
    n = int(0.68 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    latch = _norm(_bp(wn, 2400.0, 7800.0)) * np.exp(-t / 0.0055) * 0.76
    glass = (0.55 * np.sin(2 * np.pi * 1760.0 * t) * np.exp(-t / 0.24) + 0.42 * np.sin(2 * np.pi * 2637.0 * t) * np.exp(-t / 0.19)
             + 0.26 * np.sin(2 * np.pi * 3951.0 * t) * np.exp(-t / 0.14)) * (1.0 - np.exp(-t / 0.024))
    glide = _norm(_bp(wn, 1200.0, 4400.0)) * (1.0 - np.exp(-t / 0.038)) * np.exp(-t / 0.28) * 0.42
    mono = _norm(latch + 0.50 * glass + glide)
    return np.column_stack([mono * 0.92, _delay(mono, 6.2) * 0.92])


def _cnc_steel_rail_zip(rng: np.random.Generator, dur_s: float = 0.72, rapid: bool = False) -> np.ndarray:
    """Precision CNC steel bolt & Super-V slanted rail zip + hardened roller engagement."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / max(dur_s, 1e-6)
    click = _norm(_bp(wn, 2400.0, 8600.0)) * np.exp(-t / (0.0022 if rapid else 0.0065)) * 0.88
    f_zip = (1450.0 - 620.0 * u) if rapid else (1120.0 - 520.0 * (u ** 1.15))
    ring = (0.64 * np.sin(2 * np.pi * np.cumsum(f_zip) / SR) + 0.42 * np.sin(2 * np.pi * np.cumsum(f_zip * 2.16) / SR)
            + 0.24 * np.sin(2 * np.pi * np.cumsum(f_zip * 3.45) / SR)) * (1.0 - np.exp(-t / (0.003 if rapid else 0.016))) * np.exp(-t / (dur_s * 0.58))
    rail = _norm(_bp(wn, 1700.0, 6400.0)) * (1.0 - np.exp(-t / (0.004 if rapid else 0.022))) * np.exp(-t / (dur_s * 0.68))
    rail *= 0.65 + 0.35 * np.sin(2 * np.pi * (120.0 if rapid else 58.0) * t)
    return _soft_clip(_norm(click + 0.62 * ring + 0.66 * rail), 1.26)


def _superv_cam_deflect(rng: np.random.Generator) -> np.ndarray:
    """Curved V-cam pivot arm snapping downward (+18 -> -48 deg) into vertical counterweight track."""
    n = int(0.88 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / 0.88
    detent = 0.78 * np.sin(2 * np.pi * 1620.0 * t) * np.exp(-t / 0.020) + 0.52 * np.sin(2 * np.pi * 3080.0 * t) * np.exp(-t / 0.013)
    snap = _norm(_bp(wn, 1900.0, 7200.0)) * np.exp(-t / 0.008)
    f_dn = 840.0 * (185.0 / 840.0) ** (u ** 1.25)
    track_zip = np.sin(2 * np.pi * np.cumsum(f_dn) / SR) * (1.0 - np.exp(-t / 0.022)) * np.exp(-t / 0.54) * 0.60
    grind = _norm(_bp(wn, 820.0, 3600.0)) * (1.0 - np.exp(-t / 0.026)) * np.exp(-t / 0.56) * 0.58
    return _soft_clip(_norm(0.72 * detent + 0.90 * snap + track_zip + grind), 1.26)


def _counterweight_downward_thud(rng: np.random.Generator, compact: bool = False, rapid: bool = False) -> np.ndarray:
    """HEAVY 65 Hz downward kinetic counterweight THUD + CNC steel piston anvil impact."""
    dur = 0.044 if rapid else (0.28 if compact else 0.94)
    n, t, wn = int(dur * SR), np.arange(int(dur * SR)) / SR, rng.standard_normal(int(dur * SR))

    f_core = 65.0 + 53.0 * np.exp(-t / (0.006 if rapid else (0.011 if compact else 0.018)))
    phi_c = 2.0 * np.pi * np.cumsum(f_core) / SR
    phi_s = 2.0 * np.pi * np.cumsum(36.0 + 34.0 * np.exp(-t / (0.009 if rapid else 0.024))) / SR
    env_c = (1.0 - np.exp(-t / 0.0005)) * np.exp(-t / (0.016 if rapid else (0.052 if compact else 0.145)))
    env_s = (1.0 - np.exp(-t / 0.0008)) * np.exp(-t / (0.020 if rapid else (0.068 if compact else 0.195)))
    thud_65 = _hp((np.sin(phi_c) + 0.42 * np.sin(2.0 * phi_c) * np.exp(-t / 0.018)) * env_c, 26.0)
    sub_floor = _hp(np.sin(phi_s) * env_s, 22.0)

    steel = (0.86 * np.sin(2 * np.pi * 392.0 * t) * np.exp(-t / (0.011 if rapid else 0.046))
             + 0.72 * np.sin(2 * np.pi * 835.0 * t) * np.exp(-t / (0.008 if rapid else 0.032))
             + 0.56 * np.sin(2 * np.pi * 1640.0 * t) * np.exp(-t / (0.005 if rapid else 0.020))
             + 0.36 * np.sin(2 * np.pi * 2880.0 * t) * np.exp(-t / (0.0035 if rapid else 0.012)))
    impact_n = _norm(_bp(wn, 340.0, 4800.0)) * np.exp(-t / (0.004 if rapid else (0.009 if compact else 0.016)))
    tb = 0.012 if rapid else 0.022
    coil_bind = (t >= tb) * _norm(_bp(wn, 1900.0, 6200.0)) * np.exp(-np.maximum(0.0, t - tb) / (0.008 if rapid else 0.028)) * 0.48
    mono = _soft_clip(_norm(1.28 * _norm(thud_65) + 0.68 * _norm(sub_floor) + 0.86 * steel + 0.90 * impact_n + coil_bind), 1.34)
    mono *= np.clip((dur - t) / (0.006 if rapid else 0.025), 0.0, 1.0)
    return np.column_stack([mono, _delay(mono, 0.9 if rapid else 1.8) * 0.96])


def _spring_rebound_snap(rng: np.random.Generator, dur_s: float = 0.72) -> np.ndarray:
    """Compressed vertical coiled recoil spring upward uncoil + crisp forward bolt battery lock."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    f_sp = 540.0 + 1520.0 * ((t / max(dur_s, 1e-6)) ** 1.35)
    coil = np.sin(2 * np.pi * np.cumsum(f_sp) / SR) * (0.68 + 0.32 * np.sin(2 * np.pi * 54.0 * t)) + 0.42 * np.sin(2 * np.pi * np.cumsum(f_sp * 1.92) / SR)
    slide = _norm(_bp(wn, 1750.0, 6000.0)) * (0.45 + 0.55 * (t / max(dur_s, 1e-6)))
    env = (1.0 - np.exp(-t / 0.015)) * np.clip((dur_s - t) / 0.042, 0.0, 1.0)
    tc = max(0.05, dur_s - 0.13)
    t2 = np.maximum(0.0, t - tc)
    clack = (t >= tc) * (0.92 * _norm(_bp(wn, 1300.0, 7000.0)) * np.exp(-t2 / 0.007)
                         + 0.68 * np.sin(2 * np.pi * 1680.0 * t2) * np.exp(-t2 / 0.024)
                         + 0.56 * np.sin(2 * np.pi * 245.0 * t2) * np.exp(-t2 / 0.020))
    return _soft_clip(_norm((0.56 * coil + 0.64 * slide) * env + 0.88 * clack), 1.24)


def _selector_full_auto_click(rng: np.random.Generator) -> np.ndarray:
    """Razor-sharp steel fire-selector snap to FULL AUTO + sear readiness click."""
    n = int(0.14 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    c1 = _norm(_bp(wn, 2600.0, 9200.0)) * np.exp(-t / 0.0032) + 0.55 * np.sin(2 * np.pi * 2920.0 * t) * np.exp(-t / 0.009)
    t2 = np.maximum(0.0, t - 0.028)
    c2 = (t >= 0.028) * (_norm(_bp(wn, 1800.0, 7400.0)) * np.exp(-t2 / 0.0045) + 0.62 * np.sin(2 * np.pi * 1840.0 * t2) * np.exp(-t2 / 0.014))
    mono = _soft_clip(_norm(0.85 * c1 + 1.00 * c2), 1.22)
    return np.column_stack([mono * 0.94, _delay(mono, 1.1) * 0.94])


def _brass_casing_bounce(rng: np.random.Generator, pan: float = 0.25, pitch_mul: float = 1.0) -> np.ndarray:
    """Authentic .45 ACP brass casing ejection ting + multi-bounce clinking on hangar concrete."""
    n = int(0.62 * SR)
    t, out = np.arange(n) / SR, np.zeros(n, dtype=np.float64)
    f1, f2, f3 = 4180.0 * pitch_mul, 6540.0 * pitch_mul, 9280.0 * pitch_mul
    for tb, amp, tau in ((0.0, 0.72, 0.085), (0.19, 1.00, 0.070), (0.31, 0.62, 0.055), (0.40, 0.38, 0.042), (0.46, 0.22, 0.032)):
        i0 = int(round(tb * SR))
        if i0 >= n:
            continue
        tb_t = t[: n - i0]
        wob = 1.0 + 0.010 * np.sin(2 * np.pi * 14.0 * tb_t)
        modes = (np.sin(2 * np.pi * np.cumsum(f1 * wob) / SR) * np.exp(-tb_t / tau)
                 + 0.70 * np.sin(2 * np.pi * np.cumsum(f2 * wob) / SR) * np.exp(-tb_t / (tau * 0.76))
                 + 0.40 * np.sin(2 * np.pi * np.cumsum(f3 * wob) / SR) * np.exp(-tb_t / (tau * 0.55)))
        ping = _norm(_bp(rng.standard_normal(n - i0), 4200.0, 11200.0)) * np.exp(-tb_t / 0.0022)
        out[i0:] += amp * (0.82 * modes + 0.45 * ping)
    mono, ang = _norm(out), (np.clip(pan, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * float(np.cos(ang)), mono * float(np.sin(ang))])


def _build_1200rpm_burst(
    rng: np.random.Generator, pd_a: np.ndarray | None, pd_b: np.ndarray | None,
    t_start: float = 12.40, t_end: float = 15.60, hero_times: tuple[float, ...] = (),
) -> np.ndarray:
    """BLISTERING 1,200 RPM (20 shots/sec = exact 0.050s) .45 ACP burst + piston hammer + brass shower."""
    bus, shots_bus = np.zeros((N_SAMPLES, 2), dtype=np.float64), np.zeros((N_SAMPLES, 2), dtype=np.float64)
    dt = 60.0 / float(C.CYCLIC_RPM)  # exact 0.0500s (20 shots/sec)
    n_shots = int(round((t_end - t_start) / dt)) + 1

    for i in range(n_shots):
        ts = t_start + i * dt
        is_hero = any(abs(ts - ht) < 0.012 for ht in hero_times)
        accent = 1.12 if is_hero else (1.03 if i % 4 == 0 else (0.94 + 0.06 * (i % 3) / 2.0))
        ramp = 0.88 + 0.14 * min(1.0, i / 10.0)
        shot = _shot_45acp(rng, pd_a, pd_b, slowmo=False, rapid=True, pitch_jit=float(rng.uniform(0.965, 1.035)), alt=i)
        _mix(shots_bus, shot, ts, gain=0.88 * accent * ramp)
        _mix(bus, _counterweight_downward_thud(rng, rapid=True), ts + 0.014, gain=0.64 * accent, pan=-0.08 + 0.04 * ((i % 2) * 2 - 1))
        if i % 2 == 0:
            _mix(bus, _cnc_steel_rail_zip(rng, dur_s=0.036, rapid=True), ts + 0.008, gain=0.30, pan=-0.10)
        b_pan = float(np.clip(-0.22 + 0.82 * ((i * 7) % 13) / 12.0 + rng.uniform(-0.08, 0.08), -0.75, 0.85))
        _mix(bus, _brass_casing_bounce(rng, pan=b_pan, pitch_mul=float(rng.uniform(0.92, 1.09))), ts + 0.16 + float(rng.uniform(0.0, 0.025)), gain=0.22)

    l_r1, r_r1 = _bp(shots_bus[:, 0], 190.0, 2600.0), _bp(shots_bus[:, 1], 190.0, 2600.0)
    l_r2, r_r2 = _bp(shots_bus[:, 0], 120.0, 1200.0), _bp(shots_bus[:, 1], 120.0, 1200.0)
    bus[:, 0] += shots_bus[:, 0] + 0.22 * _delay(l_r1, 28.0) + 0.14 * _delay(l_r2, 69.0) + 0.08 * _delay(l_r2, 138.0)
    bus[:, 1] += shots_bus[:, 1] + 0.21 * _delay(r_r1, 34.0) + 0.13 * _delay(r_r2, 79.0) + 0.08 * _delay(r_r2, 152.0)
    _mix(bus, _spring_rebound_snap(rng, dur_s=0.26), t_end + 0.03, gain=0.58, pan=-0.04)
    return _soft_clip(bus, 1.18)


def build_sfx_stem(out_wav: Path) -> Path:
    rng = np.random.default_rng(202645)
    buf, ev_s = _hangar_ambient_bed(rng), (lambda k: C.EV[k] / float(C.FPS))
    braam = _load_sample("cc0_sub_braam.wav")
    pd_a, pd_b = _load_sample("pd_gunshot_a.wav"), _load_sample("pd_gunshot_b.wav")

    # ── BEAT 1 (0.00–4.00s): Crisp .45 ACP Single Test Shot + Muzzle Flip Contrast -> Super-V Lock ──
    t_s1 = ev_s("shot1_fire")
    _mix(buf, _shot_45acp(rng, pd_a, pd_b), t_s1, gain=0.96)
    if braam is not None:
        _mix(buf, braam, t_s1 + 0.015, gain=0.14)
    _mix(buf, _muzzle_flip_whip(rng), t_s1 + 0.055, gain=0.34)
    _mix(buf, _cnc_steel_rail_zip(rng, dur_s=0.20), t_s1 + 0.11, gain=0.46, pan=-0.10)
    _mix(buf, _counterweight_downward_thud(rng, compact=True), t_s1 + 0.17, gain=0.58, pan=-0.04)
    _mix(buf, _brass_casing_bounce(rng, pan=0.35), t_s1 + 0.22, gain=0.34)

    # ── BEAT 2 (4.00–8.00s): Sapphire-Glass Cutaway Reveal + Precision CNC Super-V Track Inspection ──
    t_rev = ev_s("cam_reveal")
    _mix(buf, _sapphire_cutaway_reveal(rng), t_rev, gain=0.52)
    _mix(buf, _cnc_steel_rail_zip(rng, dur_s=0.34), t_rev + 1.95, gain=0.28, pan=-0.08)

    # ── BEAT 3 (8.00–12.25s): Slow-Mo Ignition -> CNC Rail Zip -> V-Cam -> HEAVY 65 Hz Counterweight THUD ──
    t_s2, t_cw, t_reb = ev_s("shot2_ignite"), ev_s("counterweight_bottom"), ev_s("spring_rebound")
    _mix(buf, _shot_45acp(rng, pd_a, pd_b, slowmo=True), t_s2, gain=0.86)
    if braam is not None:
        _mix(buf, braam, t_s2 + 0.02, gain=0.20)
    _mix(buf, _cnc_steel_rail_zip(rng, dur_s=0.72), ev_s("bolt_rear_start"), gain=0.74, pan=-0.12)
    _mix(buf, _superv_cam_deflect(rng), ev_s("slider_deflect_down"), gain=0.80, pan=-0.08)
    _mix(buf, _counterweight_downward_thud(rng, compact=False), t_cw, gain=1.08)
    if braam is not None:
        _mix(buf, braam, t_cw, gain=0.26)
    _mix(buf, _spring_rebound_snap(rng, dur_s=max(0.35, ev_s("bgm_silence_start") - t_reb - 0.04)), t_reb, gain=0.70, pan=-0.06)
    _mix(buf, _selector_full_auto_click(rng), 12.31, gain=0.68)

    # ── BEAT 4 (12.40–15.60s): BLISTERING 1,200 RPM (20 shots/sec!) Full-Auto .45 ACP Burst + Brass Shower ──
    heroes = (ev_s("burst_shot_1"), ev_s("burst_shot_2"), ev_s("burst_shot_3"))
    buf += _build_1200rpm_burst(rng, pd_a, pd_b, t_start=12.40, t_end=15.60, hero_times=heroes) * 0.92
    if braam is not None:
        _mix(buf, braam, ev_s("burst_shot_1"), gain=0.16)
        _mix(buf, braam, 15.55, gain=0.18)

    peak = float(np.max(np.abs(buf)))
    if peak > 0.94:
        buf *= 0.94 / peak
        peak = 0.94
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(out_wav), SR, (np.clip(buf, -1.0, 1.0) * 32767.0).astype(np.int16))
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, 1200RPM=65rds, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
