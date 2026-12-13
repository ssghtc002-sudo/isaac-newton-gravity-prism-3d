"""gen_sfx.py — Hollywood 12-Gauge Shotgun & Wad Foley (CC0/PD layered, synced +/-1f to C.EV, <= 315 lines)."""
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

import shotgun_contract as C  # noqa: E402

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
def _soft_clip(x: np.ndarray, drive: float = 1.35) -> np.ndarray:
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
        ch, arr = wf.getnchannels(), np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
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

def _autumn_range_bed(rng: np.random.Generator) -> np.ndarray:
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        tiled = np.tile(wind, (int(np.ceil(N_SAMPLES / len(wind))) + 1, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 95.0, 540.0) * 0.014
    breeze_mod = 0.72 + 0.28 * np.sin(2.0 * np.pi * 0.22 * (np.arange(N_SAMPLES) / SR) + 0.6)
    for c in range(2):
        bed[:, c] += _bp(_pinkish(rng, N_SAMPLES), 2200.0, 6200.0) * 0.0028 * breeze_mod + _bp(_pinkish(rng, N_SAMPLES), 65.0, 290.0) * 0.0024
    return bed

def _firing_pin_click(rng: np.random.Generator) -> np.ndarray:
    n = int(0.068 * SR); t, wn = np.arange(n) / SR, rng.standard_normal(n)
    snap = _norm(_bp(wn, 2100.0, 8200.0)) * np.exp(-t / 0.0024)
    pin = 0.72 * np.sin(2 * np.pi * 2840 * t) * np.exp(-t / 0.0052) + 0.54 * np.sin(2 * np.pi * 4760 * t) * np.exp(-t / 0.0036) + 0.36 * np.sin(2 * np.pi * 1380 * t) * np.exp(-t / 0.0095)
    knock = np.sin(2 * np.pi * np.cumsum(190.0 + 320.0 * np.exp(-t / 0.004)) / SR) * np.exp(-t / 0.011)
    return _soft_clip(_norm(0.85 * snap + 0.75 * pin + 0.45 * knock), 1.25)

def _primer_pop(rng: np.random.Generator) -> np.ndarray:
    n = int(0.18 * SR); t, wn = np.arange(n) / SR, rng.standard_normal(n); atk = 1.0 - np.exp(-t / 0.00035)
    cap_snap = _norm(_bp(wn, 1600.0, 7600.0)) * atk * np.exp(-t / 0.0055)
    pop_body = np.sin(2 * np.pi * np.cumsum(220.0 + 780.0 * np.exp(-t / 0.007)) / SR) * atk * np.exp(-t / 0.018)
    sizzle = _norm(_bp(wn, 3400.0, 9800.0)) * (1.0 - np.exp(-t / 0.006)) * np.exp(-t / 0.068) * 0.42
    return _soft_clip(_norm(0.95 * cap_snap + 0.72 * pop_body + sizzle), 1.32)


def _powder_ignite_boom(rng: np.random.Generator) -> np.ndarray:
    """Booming 12-gauge low-end propellant blast inside the steel chamber (f=195)."""
    n = int(1.15 * SR)
    t = np.arange(n) / SR
    pink, wn = _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0025)
    # Deep 12-gauge breech pressure drop (118 Hz -> 29 Hz)
    phi = 2.0 * np.pi * np.cumsum(29.0 + 89.0 * np.exp(-t / 0.042)) / SR
    sub = _norm(_hp((np.sin(phi) + 0.36 * np.sin(2 * phi) * np.exp(-t / 0.055)) * atk * np.exp(-t / 0.24), 24.0))
    roar = _norm(_bp(pink, 110.0, 980.0, order=3)) * (1.0 - np.exp(-t / 0.014)) * np.exp(-t / 0.28)
    spark_crackle = _norm(_bp(wn, 1800.0, 5600.0)) * atk * np.exp(-t / 0.048) * 0.38
    mono = _soft_clip(_norm(1.18 * sub + 0.92 * roar + spark_crackle), 1.32)
    st = np.column_stack([mono, _delay(mono, 1.4) * 0.96 + mono * 0.04])
    shot_a = _load_sample("pd_gunshot_a.wav")
    if shot_a is not None:
        m = min(n, len(shot_a))
        for c in range(2):
            st[:m, c] += _lp(shot_a[:m, c], 1450.0) * 0.54
    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        m = min(n, len(braam))
        for c in range(2):
            st[:m, c] += _lp(braam[:m, c], 220.0) * 0.28 * np.exp(-t[:m] / 0.55)
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.22)


def _wad_compress_squeeze(rng: np.random.Generator) -> np.ndarray:
    """Pressurized polyethylene accordion wad compression crunch & gas-seal thump (f=255)."""
    n = int(0.42 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    seal_thump = np.sin(2 * np.pi * np.cumsum(68.0 + 140.0 * np.exp(-t / 0.022)) / SR) * (1.0 - np.exp(-t / 0.003)) * np.exp(-t / 0.095)
    # Tight elastomer/polymer pleat buckle & rubberized gas-seal squeeze
    creak_f = 520.0 + 680.0 * np.exp(-t / 0.075) + 120.0 * np.sin(2 * np.pi * 46 * t)
    creak = np.sin(2 * np.pi * np.cumsum(creak_f) / SR) * (1.0 - np.exp(-t / 0.012)) * np.exp(-t / 0.14) * 0.44
    crunch = _norm(_bp(wn, 780.0, 3400.0)) * (0.65 + 0.35 * np.sin(2 * np.pi * 38 * t)) * np.exp(-t / 0.13)
    hiss = _norm(_bp(wn, 2400.0, 6200.0)) * (1.0 - np.exp(-t / 0.015)) * np.exp(-t / 0.18) * 0.32
    return _soft_clip(_norm(0.88 * seal_thump + 0.72 * crunch + creak + hiss), 1.24)


def _bore_travel_whoosh(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Pressurized smoothbore steel barrel rush & rising gas whistle panning along +X (f=255..515)."""
    n = int(round(dur_s * SR))
    t = np.arange(n) / SR
    u = t / max(dur_s, 1e-6)
    p_l, p_r = _pinkish(rng, n), _pinkish(rng, n)
    env = (1.0 - np.exp(-t / 0.14)) * np.clip((dur_s - t) / 0.06, 0.0, 1.0) * (0.45 + 0.55 * (u ** 1.25))
    # Smoothbore tube resonance rising as shot column accelerates through choke
    tube_f = 340.0 + 690.0 * (u ** 1.45)
    tube = np.sin(2 * np.pi * np.cumsum(tube_f) / SR) * 0.24 + np.sin(2 * np.pi * np.cumsum(tube_f * 2.02) / SR) * 0.12
    rush_lo = _norm(_bp(p_l, 180.0, 920.0)) * 0.78
    rush_hi = _norm(_bp(p_r, 1100.0, 4200.0)) * (0.40 + 0.60 * u) * 0.68
    mono = _norm((rush_lo + rush_hi + tube) * env)
    ang = (np.clip(-0.35 + 0.75 * u, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def _shotgun_muzzle_boom(rng: np.random.Generator) -> np.ndarray:
    """Massive outdoor 12-gauge shotgun muzzle boom: 0.35ms blast + 128->28Hz cannon punch + autumn range reflections."""
    n = int(1.95 * SR)
    t = np.arange(n) / SR
    pink, wn = _pinkish(rng, n), rng.standard_normal(n)

    # Layer A: Ultra-sharp muzzle uncork transient & steel choke ring
    atk = 1.0 - np.exp(-t / 0.00035)
    n_wave = (1.0 - t / 0.0032) * atk * np.exp(-t / 0.0028)
    choke_ring = (
        0.52 * np.sin(2 * np.pi * 680 * t) * np.exp(-t / 0.0085)
        + 0.38 * np.sin(2 * np.pi * 1540 * t) * np.exp(-t / 0.0052)
    ) * atk
    mid_crack = _norm(_bp(pink, 320.0, 2100.0)) * atk * np.exp(-t / 0.014)
    hi_snap = _norm(_bp(wn, 2000.0, 7200.0)) * atk * np.exp(-t / 0.0042)
    layer_a = _soft_clip(_norm(0.75 * n_wave + 0.42 * choke_ring + 0.78 * mid_crack + 0.44 * hi_snap), 1.45)

    # Layer B: Massive 12-gauge chest-slamming sub drop (128 Hz -> 28 Hz)
    phi = 2.0 * np.pi * np.cumsum(28.0 + 100.0 * np.exp(-t / 0.028)) / SR
    sub_env = atk * (0.62 * 0.5 * (1.0 + np.cos(np.pi * np.minimum(t / 0.24, 1.0))) + 0.38 * np.exp(-t / 0.135)) * np.exp(-t / 0.22)
    sub_h = np.sin(phi) + 0.38 * np.sin(2 * phi) * np.exp(-t / 0.052) + 0.16 * np.sin(3 * phi) * np.exp(-t / 0.026)
    layer_b = _norm(_hp(sub_h * sub_env, 22.0))

    # Layer C: Wide open-field autumn shooting-range thunder & slapback echoes
    bark = _soft_clip(_norm(0.80 * _norm(_bp(pink, 110.0, 920.0, order=3)) * np.exp(-t / 0.072) +
                            0.62 * _norm(_bp(pink, 95.0, 360.0)) * np.exp(-t / 0.115)), 1.32)
    ref = 0.74 * bark + 0.26 * _lp(layer_a, 1950.0)
    r1, r2, r3 = _bp(ref, 130.0, 1750.0), _bp(ref, 95.0, 920.0), _bp(ref, 70.0, 480.0)
    refl_l = 0.36 * _delay(r1, 46.0) + 0.24 * (_delay(r2, 108.0) + 0.45 * _delay(r2, 134.0)) + 0.18 * _delay(r3, 235.0)
    refl_r = 0.33 * _delay(r1, 54.0) + 0.23 * (_delay(r2, 119.0) + 0.45 * _delay(r2, 148.0)) + 0.17 * _delay(r3, 258.0)
    t_env = (1.0 - np.exp(-t / 0.042)) * np.exp(-t / 0.46)
    tail_l = _bp(_pinkish(rng, n), 65.0, 460.0) * t_env * 0.26
    tail_r = _bp(_pinkish(rng, n), 65.0, 460.0) * t_env * 0.26

    dry = 1.12 * layer_a + 1.24 * layer_b + 1.08 * bark
    st = np.column_stack([dry + refl_l + tail_l, dry + refl_r + tail_r])
    for name, g in (("pd_gunshot_a.wav", 0.56), ("pd_gunshot_b.wav", 0.52)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            st[:m] += smp[:m] * g
    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        m = min(n, len(braam))
        st[:m] += braam[:m] * 0.20
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.18)


def _petals_peel_flutter(rng: np.random.Generator) -> np.ndarray:
    """Crisp snapping 4-petal plastic parachute rip open & aerodynamic flutter drag (f=565)."""
    n = int(0.95 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    fl_l, fl_r = np.zeros(n), np.zeros(n)
    # 4 staggered polymer petal snap-peels (45, 135, 225, 315 deg around wad)
    for dt, pan, f0 in ((0.000, -0.45, 1950.0), (0.022, 0.42, 2320.0), (0.046, -0.25, 1780.0), (0.072, 0.30, 2160.0)):
        ts = np.maximum(0.0, t - dt)
        mask = (t >= dt).astype(np.float64)
        snap = _norm(_bp(wn, 1400.0, 7400.0)) * mask * np.exp(-ts / 0.0075)
        twang = np.sin(2 * np.pi * np.cumsum(f0 * (0.48 + 0.52 * np.exp(-ts / 0.016))) / SR) * mask * np.exp(-ts / 0.032) * 0.48
        ang = (pan + 1.0) * (np.pi / 4.0)
        fl_l += (0.85 * snap + twang) * float(np.cos(ang))
        fl_r += (0.85 * snap + twang) * float(np.sin(ang))
    # Aerodynamic parachute wind-flutter across 0.06..0.90s
    fl_env = (1.0 - np.exp(-np.maximum(0.0, t - 0.04) / 0.045)) * np.exp(-t / 0.36)
    flutter_am = 0.52 + 0.48 * np.sin(2 * np.pi * (28.0 - 11.0 * (t / 0.95)) * t)
    wind_l = _norm(_bp(_pinkish(rng, n), 480.0, 3600.0)) * fl_env * flutter_am * 0.72
    wind_r = _norm(_bp(_pinkish(rng, n), 520.0, 3800.0)) * fl_env * (1.0 - 0.35 * flutter_am) * 0.72
    st = np.column_stack([fl_l + wind_l, fl_r + wind_r])
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.20)


def _pellet_supersonic_swarm(rng: np.random.Generator) -> np.ndarray:
    """9-pellet supersonic 00-buckshot air-crack stereo swarm & Doppler whiz (f=760)."""
    n = int(1.35 * SR)
    t = np.arange(n) / SR
    sw_l, sw_r = np.zeros(n), np.zeros(n)
    # 9 staggered supersonic pellets fanning wide across stereo image (-0.84..+0.84)
    specs = (
        (0.000, -0.78, 4200.0), (0.018,  0.74, 4650.0), (0.035, -0.32, 3920.0),
        (0.054,  0.40, 4480.0), (0.072, -0.84, 3780.0), (0.092,  0.12, 4900.0),
        (0.114,  0.82, 4120.0), (0.138, -0.52, 4560.0), (0.164,  0.56, 3840.0),
    )
    for dt, pan, f_hi in specs:
        wn = rng.standard_normal(n)
        ts = np.maximum(0.0, t - dt)
        mask = (t >= dt).astype(np.float64)
        # Sharp supersonic N-wave whip crack + Doppler lead-pellet zip down-sweep
        crack = _norm(_bp(wn, 2200.0, 9600.0)) * mask * np.exp(-ts / 0.0038)
        whip = np.sin(2 * np.pi * np.cumsum(720.0 + f_hi * np.exp(-ts / 0.024)) / SR) * mask * np.exp(-ts / 0.048) * 0.42
        whiz = _norm(_bp(wn, 900.0, 4200.0)) * mask * (1.0 - np.exp(-ts / 0.012)) * np.exp(-ts / 0.14) * 0.34
        sig = 0.92 * crack + whip + whiz
        ang = (pan + 1.0) * (np.pi / 4.0)
        sw_l += sig * float(np.cos(ang))
        sw_r += sig * float(np.sin(ang))
    st = np.column_stack([sw_l, sw_r])
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.24)


def _wad_tumble_flutter(rng: np.random.Generator) -> np.ndarray:
    """Empty 4-petal plastic shot cup tumbling & spinning away in autumn breeze (f=790)."""
    n = int(1.05 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / 1.05
    env = (1.0 - np.exp(-t / 0.04)) * np.exp(-t / 0.42) * (0.55 + 0.45 * np.sin(2 * np.pi * (9.5 - 3.5 * u) * t))
    hollow = (0.55 * np.sin(2 * np.pi * 640 * t) + 0.38 * np.sin(2 * np.pi * 1190 * t)) * env * 0.36
    mono = _norm(hollow + _norm(_bp(wn, 520.0, 2800.0)) * env * 0.78)
    ang = (np.clip(0.25 - 0.85 * u, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def _pump_rack_chkchk(rng: np.random.Generator) -> np.ndarray:
    n = int(0.46 * SR)
    t, wn, sig = np.arange(n) / SR, rng.standard_normal(n), np.zeros(n)
    for dt, f1, f2, g in ((0.00, 1480.0, 3250.0, 0.85), (0.155, 1720.0, 3850.0, 1.00)):
        ts, m = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64)
        scrape = _norm(_bp(wn, 1100.0, 5600.0)) * m * np.exp(-ts / 0.022)
        clack = (0.7 * np.sin(2 * np.pi * f1 * ts) + 0.5 * np.sin(2 * np.pi * f2 * ts)) * m * np.exp(-ts / 0.011)
        sig += (0.8 * scrape + 0.75 * clack + np.sin(2 * np.pi * 165.0 * ts) * m * np.exp(-ts / 0.018) * 0.55) * g
    return _soft_clip(_norm(sig), 1.32)

def _pellet_chest_impacts(rng: np.random.Generator) -> np.ndarray:
    """9 rapid punchy tactical-fabric chest-thump impacts synced to f=808..824 (ZERO gore, crisp action!)."""
    n = int(0.62 * SR)
    t, sl, sr = np.arange(n) / SR, np.zeros(n), np.zeros(n)
    t0 = C.EV["target_impact_start"] / float(C.FPS)
    for i in range(C.PELLET_COUNT):
        dt = max(0.0, C.pellet_impact_frame(i) / float(C.FPS) - t0)
        pan = float(np.clip(-C.pellet_hit_local(i)[0] * 6.5, -0.75, 0.75))
        ts, m, wn = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64), rng.standard_normal(n)
        thud = np.sin(2.0 * np.pi * np.cumsum(52.0 + 95.0 * np.exp(-ts / 0.014)) / SR) * m * np.exp(-ts / 0.042)
        cloth = _norm(_bp(wn, 420.0, 2600.0)) * m * np.exp(-ts / 0.0075)
        snap = _norm(_bp(wn, 2400.0, 6800.0)) * m * np.exp(-ts / 0.0032) * 0.45
        sig = 1.05 * thud + 0.82 * cloth + snap
        ang = (pan + 1.0) * (np.pi / 4.0)
        sl += sig * float(np.cos(ang)); sr += sig * float(np.sin(ang))
    st = np.column_stack([sl, sr])
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.32)

def _comedic_launch_whoosh(rng: np.random.Generator) -> np.ndarray:
    """Cartoonishly punchy ballistic knockback air-whoosh + subtle comic descending whistle (f=835..915)."""
    n = int(1.30 * SR)
    t = np.arange(n) / SR
    u = t / 1.30
    env = (1.0 - np.exp(-t / 0.035)) * np.exp(-t / 0.52)
    air = _norm(_bp(_pinkish(rng, n), 160.0, 1450.0)) * env * 0.92
    whistle = np.sin(2.0 * np.pi * np.cumsum(540.0 * np.exp(-u * 1.15) + 140.0) / SR) * env * 0.16
    mono = _soft_clip(_norm(air + whistle), 1.22)
    ang = (np.clip(-0.30 + 0.70 * u, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])

def _ragdoll_floor_flop(rng: np.random.Generator) -> np.ndarray:
    """Heavy comical autumn-dirt body-flop THUD + dirt scatter + tiny comedic bounce thump (f=915)."""
    n = int(0.85 * SR)
    t, wn, pk = np.arange(n) / SR, rng.standard_normal(n), _pinkish(rng, n)
    sig = np.zeros(n)
    for dt, g, f0 in ((0.00, 1.00, 34.0), (0.34, 0.38, 44.0)):
        ts, m = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64)
        sub = np.sin(2.0 * np.pi * np.cumsum(f0 + 68.0 * np.exp(-ts / 0.022)) / SR) * m * np.exp(-ts / 0.115)
        slap = _norm(_bp(pk, 120.0, 780.0)) * m * np.exp(-ts / 0.032) * 0.85
        dirt = _norm(_bp(wn, 1400.0, 5400.0)) * m * (1.0 - np.exp(-ts / 0.015)) * np.exp(-ts / 0.095) * 0.36
        sig += (1.18 * sub + slap + dirt) * g
    mono = _soft_clip(_norm(sig), 1.30)
    return np.column_stack([mono, _delay(mono, 1.8) * 0.95 + mono * 0.05])

def build_sfx_stem(out_wav: Path) -> Path:
    rng, ev_s = np.random.default_rng(202612), lambda k: C.EV[k] / float(C.FPS)
    buf = _autumn_range_bed(rng)
    _mix(buf, _pump_rack_chkchk(rng), 0.14, gain=0.72, pan=-0.12)
    _mix(buf, _firing_pin_click(rng), ev_s("pin_strike"), gain=0.76, pan=-0.18)
    _mix(buf, _primer_pop(rng), ev_s("primer_flash"), gain=0.78, pan=-0.14)
    _mix(buf, _powder_ignite_boom(rng), ev_s("powder_ignite"), gain=1.00)
    _mix(buf, _wad_compress_squeeze(rng), ev_s("wad_compress"), gain=0.80, pan=-0.10)
    bore_dur = max(0.80, ev_s("muzzle_exit") - ev_s("wad_compress") + 0.08)
    _mix(buf, _bore_travel_whoosh(rng, dur_s=bore_dur), ev_s("wad_compress"), gain=0.68)
    _mix(buf, _wad_compress_squeeze(rng), ev_s("barrel_mid"), gain=0.40, pan=0.05)
    _mix(buf, _shotgun_muzzle_boom(rng), ev_s("muzzle_exit"), gain=1.12)
    _mix(buf, _petals_peel_flutter(rng), ev_s("petals_peel"), gain=0.88)
    _mix(buf, _pellet_supersonic_swarm(rng), ev_s("pellet_spread"), gain=0.90)
    _mix(buf, _wad_tumble_flutter(rng), ev_s("wad_tumble"), gain=0.48)
    _mix(buf, _pellet_chest_impacts(rng), ev_s("target_impact_start"), gain=1.06)
    _mix(buf, _comedic_launch_whoosh(rng), ev_s("ragdoll_launch"), gain=0.82)
    _mix(buf, _ragdoll_floor_flop(rng), ev_s("ragdoll_flop"), gain=1.10)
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
