"""gen_sfx.py — Action-Cinema 9mm Hollow-Point Ballistics Foley (CC0/PD layered, synced +/-1f to C.EV, <= 340 lines)."""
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

import hollowpoint_contract as C  # noqa: E402

SR = 48000
N_SAMPLES = int(round(C.DURATION_S * SR))
SAMPLES_DIR = AUDIO_DIR / "samples"
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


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
    p = 0.74 * _lp(wn, 720.0, order=1) + 0.26 * _lp(wn, 3100.0, order=1)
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


def _lab_room_bed(rng: np.random.Generator) -> np.ndarray:
    """Clean tactical ballistics chamber room tone."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        tiled = np.tile(wind, (int(np.ceil(N_SAMPLES / len(wind))) + 1, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 48.0, 220.0) * 0.008
    for c in range(2):
        bed[:, c] += _bp(_pinkish(rng, N_SAMPLES), 160.0, 1200.0) * 0.0018
    return bed

def _glock_slide_rack(rng: np.random.Generator) -> np.ndarray:
    """Crisp metallic Glock slide pull-back & spring-loaded breech clack right before ignition."""
    n = int(0.19 * SR)
    t, wn, st = np.arange(n) / SR, rng.standard_normal(n), np.zeros((n, 2), dtype=np.float64)
    for dt, f_hi, f_ring, decay, gain, pan in (
        (0.000, 3400.0, 1980.0, 0.018, 0.72, -0.25), (0.036, 4800.0, 2740.0, 0.011, 0.64, -0.15),
        (0.088, 2900.0, 1460.0, 0.022, 1.00,  0.10), (0.102, 6200.0, 3850.0, 0.014, 0.68,  0.18),
    ):
        ts, m = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64)
        env = m * (1.0 - np.exp(-ts / 0.0004)) * np.exp(-ts / decay)
        clack = _norm(_bp(wn, f_hi * 0.65, min(14000.0, f_hi * 2.1))) * env
        ring = (0.55 * np.sin(2.0 * np.pi * f_ring * ts) + 0.35 * np.sin(2.0 * np.pi * f_ring * 1.63 * ts)) * env
        body = np.sin(2.0 * np.pi * (280.0 * np.exp(-ts / 0.012) + 140.0) * ts) * m * np.exp(-ts / 0.016) * 0.38
        sig, ang = (0.78 * clack + 0.42 * ring + body) * gain, (pan + 1.0) * (np.pi / 4.0)
        st[:, 0] += sig * float(np.cos(ang)); st[:, 1] += sig * float(np.sin(ang))
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.35)

def _gunshot_9mm_crack(rng: np.random.Generator) -> np.ndarray:
    """Harder-hitting 9mm action gunshot crack (pd_gunshot_a/b) + 48 Hz chest punch + supersonic whip."""
    n = int(1.15 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00028)
    phi = 2.0 * np.pi * np.cumsum(38.0 + 22.0 * np.exp(-t / 0.090) + 92.0 * np.exp(-t / 0.011)) / SR
    punch = _norm(_hp((np.sin(phi) + 0.40 * np.sin(2.0 * phi) * np.exp(-t / 0.028)) * atk * np.exp(-t / 0.155), 26.0))
    crack = _norm(_bp(wn, 2600.0, 11500.0, order=2)) * atk * np.exp(-t / 0.015)
    st = np.column_stack([0.92 * punch + 0.54 * crack, 0.92 * punch + 0.52 * _delay(crack, 0.5)])
    gun_a, gun_b = _load_sample("pd_gunshot_a.wav"), _load_sample("pd_gunshot_b.wav")
    if gun_a is not None:
        m = min(n, len(gun_a))
        st[:m] += _norm(gun_a[:m]) * 1.28
    if gun_b is not None:
        m = min(n, len(gun_b))
        st[:m, 0] += _norm(_delay(_hp(gun_b[:m, 0], 300.0), 12.0)) * 0.50
        st[:m, 1] += _norm(_delay(_hp(gun_b[:m, 1], 300.0), 19.0)) * 0.52
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.44)


def _brass_casing_ping(rng: np.random.Generator) -> np.ndarray:
    """Crisp ejected 9mm brass shell metallic ping + two micro-bounces panned right."""
    n = int(0.85 * SR)
    t, wn, mono = np.arange(n) / SR, rng.standard_normal(n), np.zeros(n, dtype=np.float64)
    for dt, g, dec in ((0.00, 1.00, 0.14), (0.24, 0.56, 0.095), (0.39, 0.30, 0.070)):
        ts, m = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64)
        env = m * (1.0 - np.exp(-ts / 0.0003)) * np.exp(-ts / dec)
        ring = sum(a * np.sin(2.0 * np.pi * f * ts) for a, f in ((0.48, 4180.0), (0.38, 6740.0), (0.24, 9480.0), (0.14, 12050.0))) * env
        mono += (ring + _norm(_bp(wn, 5200.0, 13000.0)) * m * np.exp(-ts / 0.0035) * 0.34) * g
    mono, ang = _norm(mono), (0.52 + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * float(np.cos(ang)), mono * float(np.sin(ang))])


def _bullet_time_whoosh(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Bullet-time slow-mo pitch-drop warp -> supersonic rifled air whoosh panning L->R into impact."""
    n = int(round(dur_s * SR))
    t = np.arange(n) / SR
    u = t / max(dur_s, 1e-6)
    warp = np.sin(2.0 * np.pi * np.cumsum(42.0 + 148.0 * np.exp(-t / 0.22)) / SR) * (1.0 - np.exp(-t / 0.015)) * np.exp(-t / 0.52) * 0.62
    env = np.clip(u / 0.10, 0.0, 1.0) * np.clip((1.0 - u) / 0.05, 0.0, 1.0) * (0.45 + 0.55 * (u ** 1.15))
    spin_am = 0.72 + 0.28 * np.sin(2.0 * np.pi * (16.0 + 18.0 * u) * t)
    hiss_l = _norm(_bp(_pinkish(rng, n), 1200.0, 7400.0)) * env * spin_am
    hiss_r = _norm(_bp(_pinkish(rng, n), 1200.0, 7400.0)) * env * spin_am
    whistle = np.sin(2.0 * np.pi * np.cumsum(340.0 + 440.0 * (u ** 1.35)) / SR) * env * 0.16
    w_layer, wind = np.zeros((n, 2), dtype=np.float64), _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > 1000:
        tiled = np.tile(wind, (int(np.ceil(n / len(wind))) + 1, 1))[:n]
        for c in range(2):
            w_layer[:, c] = _norm(_bp(tiled[:, c], 520.0, 4600.0)) * env * 0.58
    ang = (np.clip(-0.62 + 1.05 * u, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    st = np.column_stack([(0.70 * hiss_l + whistle + warp + w_layer[:, 0]) * np.cos(ang),
                          (0.70 * hiss_r + whistle + warp + w_layer[:, 1]) * np.sin(ang)])
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.18)


def _tactical_impact_thud(rng: np.random.Generator) -> np.ndarray:
    """Visceral bone-shaking chest impact THUD + tactical fabric tear rip + kinetic rib crunch (f=260)."""
    n = int(1.50 * SR)
    t, pink, wn = np.arange(n) / SR, _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0007)
    phi = 2.0 * np.pi * np.cumsum(28.0 + 16.0 * np.exp(-t / 0.18) + 86.0 * np.exp(-t / 0.022)) / SR
    sub = _norm(_hp((np.sin(phi) + 0.42 * np.sin(2.0 * phi) * np.exp(-t / 0.045)) * atk * np.exp(-t / 0.24), 22.0))
    slap = _norm(_bp(pink, 160.0, 1750.0, order=3)) * atk * np.exp(-t / 0.052)
    # Crisp tactical jacket cordura fabric tear + sternum/rib kinetic crunch micro-bursts
    fab_rip = _norm(_bp(wn, 1400.0, 6400.0)) * atk * np.exp(-t / 0.068) * (0.62 + 0.38 * np.sin(2.0 * np.pi * 68.0 * t))
    crunch = _norm(_bp(pink, 320.0, 1450.0, order=3)) * (np.exp(-((t - 0.014) / 0.011) ** 2) + 0.72 * np.exp(-((t - 0.042) / 0.014) ** 2))
    dry = 1.32 * sub + 0.92 * slap + 0.68 * fab_rip + 0.62 * crunch
    st = np.column_stack([dry + 0.26 * _delay(_lp(dry, 1200.0), 24.0), dry + 0.24 * _delay(_lp(dry, 1200.0), 33.0)])
    for name, fn, dec, g in (
        ("pd_explosion_heavy.wav", lambda x: _lp(x, 340.0, order=3), 0.45, 1.18),
        ("pd_water_plunge.wav", lambda x: _bp(x, 140.0, 2600.0), 0.36, 0.74),
    ):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            env_s = np.exp(-t[:m] / dec)
            for c in range(2):
                st[:m, c] += _norm(fn(smp[:m, c])) * env_s * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.36)


def _hydraulic_pressure_surge(rng: np.random.Generator) -> np.ndarray:
    """Pressurized wet hydraulic cavitation surge flooding hollow tip & stretching pectoral wall (f=340)."""
    n = int(1.90 * SR)
    t = np.arange(n) / SR
    env = (1.0 - np.exp(-t / 0.050)) * np.exp(-np.maximum(0.0, t - 0.70) / 0.52)
    p1, p2 = _pinkish(rng, n), _pinkish(rng, n)
    rush_l = (_norm(_bp(p1, 180.0, 1650.0)) * 0.84 + _norm(_bp(p2, 1300.0, 4400.0)) * 0.46) * env
    rush_r = (_norm(_bp(p2, 180.0, 1650.0)) * 0.84 + _norm(_bp(p1, 1300.0, 4400.0)) * 0.46) * env
    wedge = np.sin(2.0 * np.pi * np.cumsum(135.0 + 410.0 * ((t / 1.90) ** 1.3)) / SR) * env * 0.34
    st = np.column_stack([rush_l + wedge, rush_r + wedge * 0.92])
    for name, lo, hi, g in (("pd_water_bubbles.wav", 260.0, 3800.0, 0.86), ("pd_water_plunge.wav", 150.0, 1900.0, 0.58)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            for c in range(2):
                st[:m, c] += _norm(_bp(smp[:m, c], lo, hi)) * env[:m] * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.26)


def _copper_petal_and_vessel_tear(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """6-petal copper peel screech + visceral wet tissue/vascular filament tearing rips (f=485..740)."""
    n = int(round(dur_s * SR))
    t, wn, pk, st = np.arange(n) / SR, rng.standard_normal(n), _pinkish(rng, n), np.zeros((n, 2), dtype=np.float64)
    skives = (
        (0.00, 1580.0, 3190.0, -0.52), (0.34, 1890.0, 3720.0,  0.48), (0.72, 1460.0, 2940.0, -0.34),
        (1.12, 2120.0, 4180.0,  0.40), (1.56, 1740.0, 3490.0, -0.44), (2.04, 1420.0, 2860.0,  0.32),
    )
    for dt, f1, f2, pan in skives:
        ts, mask = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64)
        env = mask * (1.0 - np.exp(-ts / 0.008)) * np.exp(-ts / 0.36)
        f_sw1, f_sw2 = f1 * (0.82 + 0.18 * np.exp(-ts / 0.16)), f2 * (0.85 + 0.15 * np.exp(-ts / 0.12))
        screech = (0.50 * np.sin(2.0 * np.pi * np.cumsum(f_sw1) / SR) + 0.34 * np.sin(2.0 * np.pi * np.cumsum(f_sw2) / SR) + 0.20 * np.sin(2.0 * np.pi * np.cumsum(f_sw1 * 2.41) / SR)) * env * (0.64 + 0.36 * np.sin(2.0 * np.pi * 44.0 * ts))
        # Visceral wet elastic tissue & vascular strand tearing rip synced with petal peel
        t_rip = _norm(_bp(pk, 280.0, 2400.0)) * mask * (1.0 - np.exp(-ts / 0.004)) * np.exp(-ts / 0.16) * (0.60 + 0.40 * np.sin(2.0 * np.pi * 58.0 * ts)) * 0.96
        v_snap = _norm(_bp(wn, 2400.0, 8800.0)) * mask * np.exp(-ts / 0.012) * 0.62
        ang = (pan + 1.0) * (np.pi / 4.0)
        st[:, 0] += (screech + t_rip + v_snap) * float(np.cos(ang))
        st[:, 1] += (screech + t_rip + v_snap) * float(np.sin(ang))
    u = t / max(dur_s, 1e-6)
    g_env = np.clip(u / 0.08, 0.0, 1.0) * np.clip((1.0 - u) / 0.10, 0.0, 1.0)
    wet_tear = _norm(_bp(pk, 220.0, 1850.0)) * g_env * (0.65 + 0.35 * np.sin(2.0 * np.pi * 24.0 * t)) * 0.56
    st[:, 0] += wet_tear; st[:, 1] += _delay(wet_tear, 8.0)
    bub = _load_sample("pd_water_bubbles.wav")
    if bub is not None:
        m = min(n, len(bub))
        for c in range(2):
            st[:m, c] += _norm(_bp(bub[:m, c], 240.0, 3200.0)) * g_env[:m] * 0.52
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.32)

def _cavitation_roar_and_heartbeat(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Pressurized cavitation expansion roar + deep 55 Hz anatomical lub-dub heartbeat inside X-ray chest."""
    n = int(round(dur_s * SR))
    t = np.arange(n) / SR
    u = t / max(dur_s, 1e-6)
    env = (np.sin(np.pi * np.clip(u / 0.98, 0.0, 1.0)) ** 0.68) * np.clip((1.0 - u) / 0.04, 0.0, 1.0)
    f_sub = 32.0 + 30.0 * (u ** 0.92) * (1.0 - 0.28 * u)
    sub = (np.sin(2.0 * np.pi * np.cumsum(f_sub) / SR) + 0.38 * np.sin(2.0 * np.pi * np.cumsum(f_sub * 2.0) / SR)) * env
    roar = _norm(_bp(_pinkish(rng, n), 65.0, 420.0)) * env * 0.56
    st = np.column_stack([0.88 * sub + roar, 0.88 * sub + _delay(roar, 9.0)])
    # Deep 55 Hz anatomical lub-dub heartbeat pulsing inside chest cavity (stops cleanly before silence!)
    hb_t = 0.12
    while hb_t < dur_s - 0.42:
        for dt, f0, f1, dec, g in ((0.0, 62.0, 46.0, 0.065, 0.82), (0.185, 54.0, 36.0, 0.095, 0.64)):
            ts = np.maximum(0.0, t - (hb_t + dt))
            m = (t >= (hb_t + dt)).astype(np.float64)
            phi = 2.0 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-ts / 0.025)) / SR
            beat = np.sin(phi) * m * (1.0 - np.exp(-ts / 0.0025)) * np.exp(-ts / dec) * g * np.clip((dur_s - t) / 0.12, 0.0, 1.0)
            st[:, 0] += beat; st[:, 1] += beat
        hb_t += 0.84
    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        for off_s, g in ((0.05, 0.86), (max(0.1, dur_s - 1.95), 1.02)):
            i0 = int(round(off_s * SR))
            m = min(len(braam), n - i0)
            if m > 0:
                for c in range(2):
                    st[i0 : i0 + m, c] += _norm(_lp(braam[:m, c], 290.0)) * env[i0 : i0 + m] * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.28)

def _energy_dump_shockwave(rng: np.random.Generator) -> np.ndarray:
    """Seismic sub-bass energy-dump boom right after the 333ms digital silence (f=760)."""
    n = int(1.95 * SR)
    t, pink, wn = np.arange(n) / SR, _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0005)
    phi = 2.0 * np.pi * np.cumsum(26.0 + 92.0 * np.exp(-t / 0.028)) / SR
    sub = _norm(_hp((np.sin(phi) + 0.44 * np.sin(2.0 * phi) * np.exp(-t / 0.052)) * atk * np.exp(-t / 0.30), 20.0))
    dry = 1.36 * sub + 0.98 * _norm(_bp(pink, 80.0, 960.0, order=3)) * atk * np.exp(-t / 0.095) + 0.62 * _norm(_bp(wn, 1400.0, 7600.0)) * atk * np.exp(-t / 0.011)
    st = np.column_stack([dry + 0.30 * _delay(_lp(dry, 1100.0), 34.0), dry + 0.28 * _delay(_lp(dry, 1100.0), 43.0)])
    for name, cut, g in (("pd_explosion_heavy.wav", 480.0, 1.12), ("cc0_sub_braam.wav", 260.0, 0.82), ("pd_water_plunge.wav", 1800.0, 0.56)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            env_s = np.exp(-t[:m] / 0.60)
            for c in range(2):
                st[:m, c] += _norm(_lp(smp[:m, c], cut)) * env_s * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.34)


def _dead_stop_heartbeat_thump(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Deep 55 Hz anatomical dead-stop heartbeat ('lub-DUB' arrest) + damped cavity settling (f=860..960)."""
    n = int(round(dur_s * SR))
    t, u, st = np.arange(n) / SR, np.arange(n) / max(1.0, dur_s * SR), np.zeros((n, 2), dtype=np.float64)
    for dt, f0, f1, dec, g in ((0.000, 64.0, 38.0, 0.072, 0.84), (0.180, 56.0, 28.0, 0.160, 1.08)):
        ts, m = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64)
        phi = 2.0 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-ts / 0.022)) / SR
        thump = (np.sin(phi) + 0.28 * np.sin(2.0 * phi) * np.exp(-ts / 0.03)) * m * (1.0 - np.exp(-ts / 0.0020)) * np.exp(-ts / dec) * g
        st[:, 0] += thump; st[:, 1] += thump
    exp_h = _load_sample("pd_explosion_heavy.wav")
    if exp_h is not None:
        i0 = int(round(0.180 * SR))
        m = min(len(exp_h), n - i0)
        if m > 0:
            env_d = np.exp(-np.arange(m) / (0.15 * SR))
            for c in range(2):
                st[i0 : i0 + m, c] += _norm(_lp(exp_h[:m, c], 130.0, order=3)) * env_d * 0.56
    tail_env = (1.0 - np.exp(-t / 0.05)) * np.exp(-t / 0.62) * np.clip((1.0 - u) / 0.16, 0.0, 1.0)
    bub = _load_sample("pd_water_bubbles.wav")
    if bub is not None:
        m = min(n, len(bub))
        for c in range(2):
            st[:m, c] += _norm(_bp(bub[:m, c], 280.0, 3000.0)) * tail_env[:m] * 0.34
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.26)

def _ragdoll_floor_thud(rng: np.random.Generator) -> np.ndarray:
    """Heavy kinetic body-thud & concrete floor-drop Foley + secondary limb/boot flop synced to f=915."""
    n = int(0.72 * SR)
    t, pink, wn = np.arange(n) / SR, _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0012)
    phi = 2.0 * np.pi * np.cumsum(30.0 + 48.0 * np.exp(-t / 0.032)) / SR
    sub = _norm(_hp((np.sin(phi) + 0.35 * np.sin(2.0 * phi) * np.exp(-t / 0.04)) * atk * np.exp(-t / 0.14), 22.0))
    slap = _norm(_bp(pink, 110.0, 920.0, order=3)) * atk * np.exp(-t / 0.048)
    cloth = _norm(_bp(wn, 650.0, 3200.0)) * atk * np.exp(-t / 0.055) * 0.48
    ts2, m2 = np.maximum(0.0, t - 0.105), (t >= 0.105).astype(np.float64)
    limb = _norm(_bp(pink, 95.0, 680.0, order=2)) * m2 * (1.0 - np.exp(-ts2 / 0.002)) * np.exp(-ts2 / 0.062) * 0.54
    dry = 1.32 * sub + 0.94 * slap + cloth + limb
    st = np.column_stack([dry + 0.22 * _delay(_lp(dry, 820.0), 19.0), dry + 0.20 * _delay(_lp(dry, 820.0), 27.0)])
    exp_h = _load_sample("pd_explosion_heavy.wav")
    if exp_h is not None:
        m = min(n, len(exp_h))
        env_e = np.exp(-t[:m] / 0.19)
        for c in range(2):
            st[:m, c] += _norm(_lp(exp_h[:m, c], 190.0, order=3)) * env_e * 0.88
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.34)
def build_sfx_stem(out_wav: Path) -> Path:
    rng, ev_s = np.random.default_rng(202606), (lambda k: C.EV[k] / float(C.FPS))
    buf = _lab_room_bed(rng)
    _mix(buf, _glock_slide_rack(rng), 0.015, gain=0.68)
    _mix(buf, _gunshot_9mm_crack(rng), ev_s("bullet_spin_approach"), gain=1.06)
    _mix(buf, _brass_casing_ping(rng), ev_s("bullet_spin_approach") + 0.28, gain=0.44)
    _mix(buf, _bullet_time_whoosh(rng, max(1.0, ev_s("gel_impact") - ev_s("bullet_spin_approach") - 0.08)), ev_s("bullet_spin_approach") + 0.14, gain=0.58)
    _mix(buf, _tactical_impact_thud(rng), ev_s("gel_impact"), gain=1.08)
    _mix(buf, _hydraulic_pressure_surge(rng), ev_s("hydraulic_fill"), gain=0.80)
    _mix(buf, _copper_petal_and_vessel_tear(rng, max(1.5, ev_s("cavity_peak") - ev_s("petals_start_peel") + 0.60)), ev_s("petals_start_peel"), gain=0.82)
    _mix(buf, _cavitation_roar_and_heartbeat(rng, max(1.5, ev_s("bgm_silence_start") - ev_s("hydraulic_fill") + 0.45)), ev_s("hydraulic_fill") - 0.50, gain=0.86)
    _mix(buf, _energy_dump_shockwave(rng), ev_s("cavity_collapse"), gain=1.08)
    _mix(buf, _dead_stop_heartbeat_thump(rng, max(0.8, C.DURATION_S - ev_s("bullet_stop") - 0.06)), ev_s("bullet_stop"), gain=0.88)
    _mix(buf, _ragdoll_floor_thud(rng), ev_s("ragdoll_floor_thud"), gain=1.04)
    peak = float(np.max(np.abs(buf)))
    if peak > 0.94:
        buf *= 0.94 / peak; peak = 0.94
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(out_wav), SR, (np.clip(buf, -1.0, 1.0) * 32767.0).astype(np.int16))
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav
def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)
if __name__ == "__main__":
    generate_sfx()
