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
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    st = np.zeros((n, 2), dtype=np.float64)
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
    """Explosive real 9mm pistol gunshot crack (pd_gunshot_a/b) + 55 Hz chest punch + range slapback."""
    n = int(1.15 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00035)
    phi = 2.0 * np.pi * np.cumsum(36.0 + 19.0 * np.exp(-t / 0.095) + 73.0 * np.exp(-t / 0.014)) / SR
    punch = _norm(_hp((np.sin(phi) + 0.32 * np.sin(2.0 * phi) * np.exp(-t / 0.032)) * atk * np.exp(-t / 0.145), 28.0))
    crack = _norm(_bp(wn, 2200.0, 9800.0, order=2)) * atk * np.exp(-t / 0.016)
    st = np.column_stack([0.82 * punch + 0.44 * crack, 0.82 * punch + 0.42 * _delay(crack, 0.6)])
    gun_a, gun_b = _load_sample("pd_gunshot_a.wav"), _load_sample("pd_gunshot_b.wav")
    if gun_a is not None:
        m = min(n, len(gun_a))
        st[:m] += _norm(gun_a[:m]) * 1.18
    if gun_b is not None:
        m = min(n, len(gun_b))
        st[:m, 0] += _norm(_delay(_hp(gun_b[:m, 0], 320.0), 13.0)) * 0.44
        st[:m, 1] += _norm(_delay(_hp(gun_b[:m, 1], 320.0), 21.0)) * 0.46
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.38)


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
    """Heavy cinematic tactical torso impact thud: low-passed explosion + 45 Hz shockwave sub-drop + wet slam."""
    n = int(1.45 * SR)
    t, pink, wn = np.arange(n) / SR, _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0009)
    phi = 2.0 * np.pi * np.cumsum(30.0 + 15.0 * np.exp(-t / 0.16) + 78.0 * np.exp(-t / 0.024)) / SR
    sub = _norm(_hp((np.sin(phi) + 0.34 * np.sin(2.0 * phi) * np.exp(-t / 0.048)) * atk * np.exp(-t / 0.21), 24.0))
    slap = _norm(_bp(pink, 180.0, 1650.0, order=3)) * atk * np.exp(-t / 0.048)
    crack = _norm(_bp(wn, 1900.0, 6800.0)) * (1.0 - np.exp(-t / 0.0005)) * np.exp(-t / 0.012)
    dry = 1.15 * sub + 0.88 * slap + 0.46 * crack
    st = np.column_stack([dry + 0.24 * _delay(_lp(dry, 1200.0), 26.0), dry + 0.22 * _delay(_lp(dry, 1200.0), 34.0)])
    for name, fn, dec, g in (
        ("pd_explosion_heavy.wav", lambda x: _lp(x, 310.0, order=3), 0.42, 1.05),
        ("pd_water_plunge.wav", lambda x: _bp(x, 140.0, 2400.0), 0.34, 0.68),
    ):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            env_s = np.exp(-t[:m] / dec)
            for c in range(2):
                st[:m, c] += _norm(fn(smp[:m, c])) * env_s * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.30)


def _hydraulic_pressure_surge(rng: np.random.Generator) -> np.ndarray:
    """Pressurized fluid rushing violently into the scooped-out hollow tip (f=340)."""
    n = int(1.80 * SR)
    t = np.arange(n) / SR
    env = (1.0 - np.exp(-t / 0.055)) * np.exp(-np.maximum(0.0, t - 0.65) / 0.50)
    p1, p2 = _pinkish(rng, n), _pinkish(rng, n)
    rush_l = (_norm(_bp(p1, 200.0, 1550.0)) * 0.78 + _norm(_bp(p2, 1300.0, 4200.0)) * 0.42) * env
    rush_r = (_norm(_bp(p2, 200.0, 1550.0)) * 0.78 + _norm(_bp(p1, 1300.0, 4200.0)) * 0.42) * env
    wedge = np.sin(2.0 * np.pi * np.cumsum(145.0 + 380.0 * ((t / 1.80) ** 1.3)) / SR) * env * 0.30
    st = np.column_stack([rush_l + wedge, rush_r + wedge * 0.92])
    for name, lo, hi, g in (("pd_water_bubbles.wav", 300.0, 3600.0, 0.72), ("pd_water_plunge.wav", 180.0, 1800.0, 0.46)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            for c in range(2):
                st[:m, c] += _norm(_bp(smp[:m, c], lo, hi)) * env[:m] * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.22)


def _copper_petal_tear_screech(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Visceral slow-mo 6-petal copper tearing/peeling metallic screech & shear snaps (f=485..670)."""
    n = int(round(dur_s * SR))
    t, wn, st = np.arange(n) / SR, rng.standard_normal(n), np.zeros((n, 2), dtype=np.float64)
    skives = (
        (0.00, 1580.0, 3190.0, -0.52), (0.36, 1890.0, 3720.0,  0.48), (0.76, 1460.0, 2940.0, -0.34),
        (1.18, 2120.0, 4180.0,  0.40), (1.64, 1740.0, 3490.0, -0.44), (2.14, 1420.0, 2860.0,  0.32),
    )
    for dt, f1, f2, pan in skives:
        ts, mask = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64)
        env = mask * (1.0 - np.exp(-ts / 0.009)) * np.exp(-ts / 0.38)
        f_sw1, f_sw2 = f1 * (0.82 + 0.18 * np.exp(-ts / 0.16)), f2 * (0.85 + 0.15 * np.exp(-ts / 0.12))
        screech = (
            0.52 * np.sin(2.0 * np.pi * np.cumsum(f_sw1) / SR)
            + 0.36 * np.sin(2.0 * np.pi * np.cumsum(f_sw2) / SR)
            + 0.22 * np.sin(2.0 * np.pi * np.cumsum(f_sw1 * 2.41) / SR)
        ) * env * (0.64 + 0.36 * np.sin(2.0 * np.pi * 44.0 * ts))
        rip = _norm(_bp(wn, f1 * 0.72, min(12000.0, f2 * 1.65))) * mask * (1.0 - np.exp(-ts / 0.003)) * np.exp(-ts / 0.11) * 0.92
        snap = _norm(_bp(wn, 3600.0, 10500.0)) * mask * np.exp(-ts / 0.008) * 0.46
        ang = (pan + 1.0) * (np.pi / 4.0)
        st[:, 0] += (screech + rip + snap) * float(np.cos(ang))
        st[:, 1] += (screech + rip + snap) * float(np.sin(ang))
    u = t / max(dur_s, 1e-6)
    g_env = np.clip(u / 0.10, 0.0, 1.0) * np.clip((1.0 - u) / 0.12, 0.0, 1.0)
    grind = _norm(_bp(wn, 1450.0, 5600.0)) * g_env * (0.68 + 0.32 * np.sin(2.0 * np.pi * 29.0 * t)) * 0.40
    st[:, 0] += grind; st[:, 1] += _delay(grind, 7.0)
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.28)


def _cavitation_bass_swell(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Resonant bass swell & cavitation balloon (cc0_sub_braam.wav) cutting cleanly into pre-climax mute."""
    n = int(round(dur_s * SR))
    t = np.arange(n) / SR
    u = t / max(dur_s, 1e-6)
    env = (np.sin(np.pi * np.clip(u / 0.98, 0.0, 1.0)) ** 0.70) * np.clip((1.0 - u) / 0.04, 0.0, 1.0)
    f_sub = 34.0 + 28.0 * (u ** 0.92) * (1.0 - 0.30 * u)
    sub = (np.sin(2.0 * np.pi * np.cumsum(f_sub) / SR) + 0.34 * np.sin(2.0 * np.pi * np.cumsum(f_sub * 2.0) / SR)) * env
    strain = _norm(_bp(_pinkish(rng, n), 70.0, 360.0)) * env * 0.44
    st = np.column_stack([0.84 * sub + strain, 0.84 * sub + _delay(strain, 9.0)])
    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        for off_s, g in ((0.05, 0.82), (max(0.1, dur_s - 1.90), 0.96)):
            i0 = int(round(off_s * SR))
            m = min(len(braam), n - i0)
            if m > 0:
                for c in range(2):
                    st[i0 : i0 + m, c] += _norm(_lp(braam[:m, c], 280.0)) * env[i0 : i0 + m] * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.24)


def _energy_dump_shockwave(rng: np.random.Generator) -> np.ndarray:
    """Deep cinematic energy-dump shockwave boom right after the 333ms digital silence (f=760)."""
    n = int(1.90 * SR)
    t, pink, wn = np.arange(n) / SR, _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0006)
    phi = 2.0 * np.pi * np.cumsum(28.0 + 84.0 * np.exp(-t / 0.030)) / SR
    sub = _norm(_hp((np.sin(phi) + 0.38 * np.sin(2.0 * phi) * np.exp(-t / 0.055)) * atk * np.exp(-t / 0.28), 22.0))
    dry = 1.20 * sub + 0.94 * _norm(_bp(pink, 85.0, 920.0, order=3)) * atk * np.exp(-t / 0.092) + 0.58 * _norm(_bp(wn, 1400.0, 7400.0)) * atk * np.exp(-t / 0.011)
    st = np.column_stack([dry + 0.28 * _delay(_lp(dry, 1100.0), 34.0), dry + 0.26 * _delay(_lp(dry, 1100.0), 43.0)])
    for name, cut, g in (("pd_explosion_heavy.wav", 460.0, 0.98), ("cc0_sub_braam.wav", 260.0, 0.68), ("pd_water_plunge.wav", 1800.0, 0.52)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            env_s = np.exp(-t[:m] / 0.58)
            for c in range(2):
                st[:m, c] += _norm(_lp(smp[:m, c], cut)) * env_s * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.30)


def _dead_stop_heartbeat_thump(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Heartbeat-tight dead-stop thump ('lub-DUB' arrest) + damped elastic settling tail (f=860..960)."""
    n = int(round(dur_s * SR))
    t, u, st = np.arange(n) / SR, np.arange(n) / max(1.0, dur_s * SR), np.zeros((n, 2), dtype=np.float64)
    for dt, f0, f1, dec, g in ((0.000, 68.0, 36.0, 0.068, 0.74), (0.175, 56.0, 28.0, 0.145, 1.00)):
        ts, m = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64)
        phi = 2.0 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-ts / 0.022)) / SR
        thump = (np.sin(phi) + 0.25 * np.sin(2.0 * phi) * np.exp(-ts / 0.03)) * m * (1.0 - np.exp(-ts / 0.0022)) * np.exp(-ts / dec) * g
        st[:, 0] += thump; st[:, 1] += thump
    exp_h = _load_sample("pd_explosion_heavy.wav")
    if exp_h is not None:
        i0 = int(round(0.175 * SR))
        m = min(len(exp_h), n - i0)
        if m > 0:
            env_d = np.exp(-np.arange(m) / (0.14 * SR))
            for c in range(2):
                st[i0 : i0 + m, c] += _norm(_lp(exp_h[:m, c], 130.0, order=3)) * env_d * 0.52
    tail_env = (1.0 - np.exp(-t / 0.05)) * np.exp(-t / 0.62) * np.clip((1.0 - u) / 0.16, 0.0, 1.0)
    bub = _load_sample("pd_water_bubbles.wav")
    if bub is not None:
        m = min(n, len(bub))
        for c in range(2):
            st[:m, c] += _norm(_bp(bub[:m, c], 280.0, 3000.0)) * tail_env[:m] * 0.30
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.24)


def build_sfx_stem(out_wav: Path) -> Path:
    rng = np.random.default_rng(202606)
    buf, ev_s = _lab_room_bed(rng), (lambda k: C.EV[k] / float(C.FPS))

    # Beat 1 (0.0-3.8s): Glock slide rack -> explosive 9mm gunshot crack -> brass casing ping -> bullet-time air whoosh
    _mix(buf, _glock_slide_rack(rng), 0.015, gain=0.66)
    _mix(buf, _gunshot_9mm_crack(rng), ev_s("bullet_spin_approach"), gain=1.00)
    _mix(buf, _brass_casing_ping(rng), ev_s("bullet_spin_approach") + 0.28, gain=0.44)
    _mix(buf, _bullet_time_whoosh(rng, max(1.0, ev_s("gel_impact") - ev_s("bullet_spin_approach") - 0.08)), ev_s("bullet_spin_approach") + 0.14, gain=0.58)

    # Beat 2 (4.0-8.0s): Heavy tactical torso impact thud (f=260) + pressurized fluid hydraulic surge (f=340)
    _mix(buf, _tactical_impact_thud(rng), ev_s("gel_impact"), gain=1.00)
    _mix(buf, _hydraulic_pressure_surge(rng), ev_s("hydraulic_fill"), gain=0.74)

    # Beat 3 (8.0-12.2s): 6-petal copper tearing metallic screech + resonant bass swell cutting cleanly before silence
    _mix(buf, _copper_petal_tear_screech(rng, max(1.5, ev_s("cavity_peak") - ev_s("petals_start_peel") + 0.60)), ev_s("petals_start_peel"), gain=0.74)
    _mix(buf, _cavitation_bass_swell(rng, max(1.5, ev_s("bgm_silence_start") - ev_s("petals_start_peel") - 0.02)), ev_s("petals_start_peel"), gain=0.84)

    # Beat 4 (12.2-16.0s): Energy-dump shockwave boom (f=760) + heartbeat-tight dead-stop thump (f=860)
    _mix(buf, _energy_dump_shockwave(rng), ev_s("cavity_collapse"), gain=1.00)
    _mix(buf, _dead_stop_heartbeat_thump(rng, max(0.8, C.DURATION_S - ev_s("bullet_stop") - 0.06)), ev_s("bullet_stop"), gain=0.82)

    peak = float(np.max(np.abs(buf)))
    if peak > 0.94:
        buf *= 0.94 / peak
        peak = 0.94
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(out_wav), SR, (np.clip(buf, -1.0, 1.0) * 32767.0).astype(np.int16))
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
