"""gen_sfx.py — Hard-Hitting Urban Tactical CornerShot Foley (CC0/PD layered, synced +/-1f to C.EV, <= 315 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import cornershot_contract as C  # noqa: E402
from studio_audio_dsp import safe_pow  # noqa: E402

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
    p = 0.74 * _lp(wn, 640.0, order=1) + 0.26 * _lp(wn, 2800.0, order=1)
    return p / (float(np.std(p)) + 1e-9)
def _delay(x: np.ndarray, ms: float) -> np.ndarray:
    d, out = int(round(ms * 1e-3 * SR)), np.zeros_like(x)
    if 0 < d < len(x):
        out[d:] = x[:-d]
    return out
def _pan_stereo(mono: np.ndarray, pan: np.ndarray | float) -> np.ndarray:
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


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


def _courtyard_ambient_bed(rng: np.random.Generator) -> np.ndarray:
    """Overcast urban concrete corridor room tone + subtle air dip into climax silence."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        tiled = np.tile(wind, (int(np.ceil(N_SAMPLES / len(wind))) + 1, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 85.0, 420.0) * 0.010
    for c in range(2):
        bed[:, c] += _bp(_pinkish(rng, N_SAMPLES), 46.0, 180.0) * 0.0042 + _bp(_pinkish(rng, N_SAMPLES), 850.0, 2900.0) * 0.0014
    t = np.arange(N_SAMPLES) / SR
    t_sil0, t_shot = C.EV["bgm_silence_start"] / float(C.FPS), C.EV["shot_fire"] / float(C.FPS)
    dip = 1.0 - 0.65 * np.exp(-(((t - 0.5 * (t_sil0 + t_shot)) / 0.14) ** 2))
    return bed * dip[:, None]


def _hinge_latch_unlock(rng: np.random.Generator) -> np.ndarray:
    """Heavy stainless-steel thumb-latch & detent pin release with machined housing ring (f=28)."""
    n = int(0.28 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    body = np.sin(2 * np.pi * np.cumsum(92.0 + 98.0 * np.exp(-t / 0.010)) / SR) * np.exp(-t / 0.032)
    pin = _norm(_bp(wn, 2200.0, 8600.0)) * np.exp(-t / 0.0055)
    ring = (0.65 * np.sin(2 * np.pi * 640 * t) * np.exp(-t / 0.034) + 0.78 * np.sin(2 * np.pi * 2380 * t) * np.exp(-t / 0.024) +
            0.52 * np.sin(2 * np.pi * 4320 * t) * np.exp(-t / 0.013))
    t2 = np.maximum(0.0, t - 0.024)
    spr = (t >= 0.024) * (_norm(_bp(wn, 1600.0, 6400.0)) * np.exp(-t2 / 0.0075) + 0.60 * np.sin(2 * np.pi * 1680 * t2) * np.exp(-t2 / 0.024))
    return _soft_clip(_norm(0.62 * body + 0.92 * pin + 0.70 * ring + 0.82 * spr), 1.25)


def _heavy_hinge_swing(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Heavy tactical forged-steel 60-deg hinge swing with breakaway torque, oiled bearing grind & ticks."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)
    vel = safe_pow(np.sin(np.pi * u), 0.95)
    brk = (_norm(_bp(wn, 480.0, 3400.0)) * np.exp(-t / 0.018) + 0.55 * np.sin(2 * np.pi * 245 * t) * np.exp(-t / 0.045)) * 0.62
    glide = _norm(_bp(wn, 340.0, 1950.0)) * vel * (0.72 + 0.28 * np.sin(2 * np.pi * 16.5 * t))
    oil_shear = _norm(_bp(wn, 2200.0, 6200.0)) * vel * 0.28
    torque = (0.58 * np.sin(2 * np.pi * np.cumsum(138.0 + 108.0 * vel) / SR) +
              0.36 * np.sin(2 * np.pi * np.cumsum(395.0 + 185.0 * vel) / SR) +
              0.22 * np.sin(2 * np.pi * np.cumsum(890.0 + 260.0 * vel) / SR)) * vel
    ticks = np.zeros(n)
    for frac in (0.32, 0.62, 0.86):
        ts = np.maximum(0.0, t - frac * dur_s)
        ticks += (t >= frac * dur_s) * (_norm(_bp(wn, 1800.0, 6800.0)) * np.exp(-ts / 0.0045) + 0.55 * np.sin(2 * np.pi * 2440 * ts) * np.exp(-ts / 0.011)) * 0.36
    mono = _soft_clip(_norm(brk + 0.74 * glide + oil_shear + 0.58 * torque + ticks), 1.18)
    return _pan_stereo(mono, -0.22 + 0.60 * u)


def _hinge_lock_clunk(rng: np.random.Generator) -> np.ndarray:
    """Authoritative 60-deg CNC steel locking detent CLUNK + hardened pin slam + concrete slap (f=210)."""
    n = int(0.55 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0005)
    mass = (np.sin(2 * np.pi * np.cumsum(48.0 + 142.0 * np.exp(-t / 0.014)) / SR) * np.exp(-t / 0.068) +
            0.68 * np.sin(2 * np.pi * 56.0 * t) * np.exp(-t / 0.082)) * atk
    anvil = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
                for f, a, tau in ((335, 0.82, 0.056), (748, 0.85, 0.044), (1410, 0.66, 0.028), (2210, 0.48, 0.019), (3680, 0.34, 0.012)))
    smash = _norm(_bp(wn, 420.0, 6400.0)) * atk * np.exp(-t / 0.011)
    t2, t3 = np.maximum(0.0, t - 0.022), np.maximum(0.0, t - 0.046)
    pin = (t >= 0.022) * (_norm(_bp(wn, 1850.0, 8800.0)) * np.exp(-t2 / 0.0065) +
                          0.72 * np.sin(2 * np.pi * 2660 * t2) * np.exp(-t2 / 0.026) + 0.48 * np.sin(2 * np.pi * 1240 * t2) * np.exp(-t2 / 0.032))
    settle = (t >= 0.046) * (_norm(_bp(wn, 2200.0, 7400.0)) * np.exp(-t3 / 0.004)) * 0.34
    mono = _soft_clip(_norm(1.08 * mass + 0.82 * anvil + 1.02 * smash + 0.94 * pin + settle), 1.34)
    r_hi, r_mid = _bp(mono, 320.0, 3800.0), _bp(mono, 180.0, 1800.0)
    return np.column_stack([mono + 0.26 * _delay(r_hi, 19.0) + 0.16 * _delay(r_mid, 45.0),
                            mono + 0.24 * _delay(r_hi, 25.0) + 0.15 * _delay(r_mid, 53.0)])


def _tactical_lcd_hud_boot(rng: np.random.Generator) -> np.ndarray:
    """Modern tactical LCD fold-out boot, piezo autofocus, and crisp MIL-SPEC HUD lock-on chirp (-0.28s pre-roll)."""
    n = int(0.72 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    boot_clk = _norm(_bp(wn, 2600.0, 8200.0)) * np.exp(-t / 0.0032) * 0.42
    cap_u = np.clip(t / 0.12, 0.0, 1.0)
    cap_wh = (t < 0.125) * np.sin(np.pi * cap_u) * np.sin(2 * np.pi * np.cumsum(380.0 + 1480.0 * cap_u) / SR) * 0.18
    u_sv = np.clip((t - 0.11) / 0.16, 0.0, 1.0)
    sv_env = ((t >= 0.11) & (t < 0.275)).astype(np.float64) * np.sin(np.pi * u_sv)
    servo = (_norm(_bp(wn, 2800.0, 7200.0)) * 0.30 + 0.42 * np.sin(2 * np.pi * np.cumsum(1320.0 + 840.0 * u_sv) / SR)) * sv_env * 0.46
    t1, t2 = np.maximum(0.0, t - 0.280), np.maximum(0.0, t - 0.348)
    e1 = (t >= 0.280) * (1.0 - np.exp(-t1 / 0.0018)) * np.exp(-t1 / 0.036)
    e2 = (t >= 0.348) * (1.0 - np.exp(-t2 / 0.0018)) * np.exp(-t2 / 0.088)
    p1 = e1 * (np.sin(2 * np.pi * 1975.5 * t1) + 0.22 * np.sin(2 * np.pi * 987.8 * t1) + 0.18 * np.sin(2 * np.pi * 3951.0 * t1) * np.exp(-t1 / 0.014))
    p2 = e2 * (np.sin(2 * np.pi * 2637.0 * t2) + 0.24 * np.sin(2 * np.pi * 1318.5 * t2) + 0.20 * np.sin(2 * np.pi * 5274.0 * t2) * np.exp(-t2 / 0.024))
    tick = ((t >= 0.280) * _norm(_bp(wn, 3800.0, 10500.0)) * np.exp(-t1 / 0.0020) * 0.32 +
            (t >= 0.348) * _norm(_bp(wn, 4200.0, 11200.0)) * np.exp(-t2 / 0.0022) * 0.36)
    mono = _norm(boot_clk + cap_wh + servo + 0.68 * p1 + 0.96 * p2 + tick)
    return np.column_stack([mono * 0.94 + 0.15 * _delay(mono, 16.0), mono * 1.00 + 0.15 * _delay(mono, 21.0)])


def _rear_trigger_pull(rng: np.random.Generator) -> np.ndarray:
    """Tactile rear trigger safety tab click + taut spring take-up squeeze (f=505)."""
    n = int(0.95 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    tab = _norm(_bp(wn, 2600.0, 8400.0)) * np.exp(-t / 0.0032) * 0.65
    env = (1.0 - np.exp(-t / 0.025)) * np.exp(-t / 0.58)
    scrape = _norm(_bp(wn, 1350.0, 4600.0)) * env * (0.70 + 0.30 * np.sin(2 * np.pi * 42.0 * t))
    coil = np.sin(2 * np.pi * np.cumsum(380.0 + 310.0 * (t / 0.95)) / SR) * env * 0.32
    return _soft_clip(_norm(tab + 0.80 * scrape + coil), 1.18)


def _steel_linkage_rod_pull(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Taut metallic linkage rod pulling through 60-deg hinge bell-crank cam (pan -0.32 -> +0.34)."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = np.clip(t / max(dur_s, 1e-6), 0.0, 1.0)
    env = (1.0 - np.exp(-t / 0.035)) * np.clip((dur_s - t) / 0.04, 0.0, 1.0)
    rod = _norm(_bp(wn, 1550.0, 5800.0)) * env * (0.64 + 0.36 * np.sin(2 * np.pi * 29.0 * t))
    tension = (0.54 * np.sin(2 * np.pi * np.cumsum(540.0 + 520.0 * u) / SR) +
               0.34 * np.sin(2 * np.pi * np.cumsum(1280.0 + 880.0 * u) / SR)) * env
    ticks = np.zeros(n)
    for dt in (0.16, 0.48, 0.86, 1.24, 1.62):
        if dt < dur_s - 0.05:
            ts = np.maximum(0.0, t - dt)
            ticks += (t >= dt) * (np.sin(2 * np.pi * 2880 * ts) * np.exp(-ts / 0.0065) +
                                  0.72 * _norm(_bp(wn, 2400.0, 8200.0)) * np.exp(-ts / 0.0028)) * 0.42
    mono = _soft_clip(_norm(0.78 * rod + 0.54 * tension + ticks), 1.20)
    return _pan_stereo(mono, -0.32 + 0.66 * u)


def _pistol_trigger_break_click(rng: np.random.Generator) -> np.ndarray:
    """Razor-sharp front Glock Safe-Action trigger break & striker sear snap (f=685)."""
    n = int(0.14 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    snap = _norm(_bp(wn, 2600.0, 10200.0)) * np.exp(-t / 0.0020)
    sear = (0.82 * np.sin(2 * np.pi * 3140 * t) * np.exp(-t / 0.0046) +
            0.62 * np.sin(2 * np.pi * 5280 * t) * np.exp(-t / 0.0032) +
            0.55 * np.sin(2 * np.pi * 1560 * t) * np.exp(-t / 0.0085))
    frame = 0.42 * np.sin(2 * np.pi * 390 * t) * np.exp(-t / 0.012)
    mono = _soft_clip(_norm(0.96 * snap + 0.78 * sear + frame), 1.28)
    return np.column_stack([mono + 0.20 * _delay(mono, 18.0), mono + 0.18 * _delay(mono, 23.0)])


def _urban_corridor_9mm_crack(rng: np.random.Generator) -> np.ndarray:
    """Explosive urban concrete corridor 9mm pistol crack + hard tiled-hallway slapback + 55Hz punch (f=756)."""
    n = int(2.40 * SR)
    t, pink, wn = np.arange(n) / SR, _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00025)
    n_wave = (1.0 - t / 0.0019) * atk * np.exp(-t / 0.0016)
    whip = _norm(_bp(wn, 3200.0, 10800.0)) * atk * np.exp(-t / 0.0032)
    crack = _soft_clip(_norm(0.84 * n_wave + 0.62 * whip + 0.78 * _norm(_bp(pink, 750.0, 3600.0)) * atk * np.exp(-t / 0.0068)), 1.48)
    bark = _soft_clip(_norm(_bp(pink, 220.0, 1650.0, order=3)) * atk * np.exp(-t / 0.036), 1.36)
    phi55 = 2.0 * np.pi * np.cumsum(55.0 + 82.0 * np.exp(-t / 0.016)) / SR
    punch55 = _norm(_hp((np.sin(phi55) + 0.28 * np.sin(2.0 * phi55) * np.exp(-t / 0.028)) * atk * np.exp(-t / 0.088), 30.0))
    pd_st = np.zeros((n, 2), dtype=np.float64)
    smp_a, smp_b = _load_sample("pd_gunshot_a.wav"), _load_sample("pd_gunshot_b.wav")
    if smp_a is not None:
        m = min(n, len(smp_a))
        pd_st[:m] += smp_a[:m] * 0.92
        for c in range(2):
            pd_st[:m, c] += _bp(smp_a[:m, c], 1800.0, 7200.0) * 0.34
    if smp_b is not None:
        d, m = int(0.0022 * SR), min(n - int(0.0022 * SR), len(smp_b))
        pd_st[d : d + m, 0] += smp_b[:m, 1] * 0.66
        pd_st[d : d + m, 1] += smp_b[:m, 0] * 0.66
    dry_m = 1.12 * crack + 1.00 * bark + 0.50 * (pd_st[:, 0] + pd_st[:, 1])
    b_hi, b_m1, b_m2, b_lo = _bp(dry_m, 340, 5200), _bp(dry_m, 220, 3100), _bp(dry_m, 160, 1850), _bp(dry_m, 110, 960)
    refl_l = sum(g * _delay(s, ms) for s, ms, g in ((b_hi, 17, 0.44), (b_hi, 39, 0.35), (b_m1, 71, 0.29), (b_m1, 118, 0.23), (b_m2, 178, 0.18), (b_m2, 252, 0.13), (b_lo, 345, 0.10)))
    refl_r = sum(g * _delay(s, ms) for s, ms, g in ((b_hi, 21.5, 0.42), (b_hi, 46, 0.33), (b_m1, 83, 0.27), (b_m1, 134, 0.21), (b_m2, 198, 0.17), (b_m2, 276, 0.12), (b_lo, 378, 0.09)))
    tail_env = (1.0 - np.exp(-t / 0.022)) * np.exp(-t / 0.48)
    core = 1.05 * crack + 1.18 * punch55 + 0.92 * bark
    st = np.column_stack([
        core + pd_st[:, 0] + refl_l + _bp(_pinkish(rng, n), 130.0, 1280.0) * tail_env * 0.26,
        core + pd_st[:, 1] + refl_r + _bp(_pinkish(rng, n), 130.0, 1280.0) * tail_env * 0.26,
    ])
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.24)


def _glock_slide_cycle(rng: np.random.Generator) -> np.ndarray:
    """Crisp Glock steel slide blowback slam + rapid double-clack return to battery (f=760)."""
    n = int(0.32 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    back = _norm(_bp(wn, 1400.0, 7600.0)) * np.exp(-t / 0.007) + 0.60 * np.sin(2 * np.pi * 1880 * t) * np.exp(-t / 0.017)
    t2, t3 = np.maximum(0.0, t - 0.098), np.maximum(0.0, t - 0.116)
    ret1 = (t >= 0.098) * (_norm(_bp(wn, 1600.0, 8200.0)) * np.exp(-t2 / 0.006) + 0.64 * np.sin(2 * np.pi * 1660 * t2) * np.exp(-t2 / 0.022))
    lock = (t >= 0.116) * (_norm(_bp(wn, 2200.0, 9200.0)) * np.exp(-t3 / 0.005) + 0.56 * np.sin(2 * np.pi * 3260 * t3) * np.exp(-t3 / 0.016))
    return _soft_clip(_norm(0.90 * back + 0.86 * ret1 + 0.78 * lock), 1.22)


def _brass_casing_concrete_bounces(rng: np.random.Generator) -> np.ndarray:
    """Crisp ejected 9mm hollow brass casing spinning out & bouncing on concrete floor (f=774)."""
    n = int(1.55 * SR)
    t, u = np.arange(n) / SR, np.arange(n) / (1.55 * SR)
    wob = 1.0 + 0.018 * np.sin(2 * np.pi * 14.0 * t)
    air_ring = (1.00 * np.sin(2 * np.pi * np.cumsum(4820.0 * wob) / SR) * np.exp(-t / 0.24) +
                0.76 * np.sin(2 * np.pi * np.cumsum(7410.0 * wob) / SR) * np.exp(-t / 0.17) +
                0.46 * np.sin(2 * np.pi * np.cumsum(10860.0 * wob) / SR) * np.exp(-t / 0.11)) * (0.60 + 0.40 * np.sin(2 * np.pi * 14.0 * t + 0.35))
    eject_ping = _norm(_bp(rng.standard_normal(n), 5000.0, 12800.0)) * np.exp(-t / 0.0026)
    bounces = np.zeros(n)
    for dt, amp, pm, tau in ((0.42, 1.00, 1.000, 0.044), (0.67, 0.68, 1.014, 0.036), (0.84, 0.46, 0.992, 0.028),
                             (0.96, 0.30, 1.022, 0.022), (1.04, 0.19, 1.006, 0.017), (1.10, 0.11, 1.018, 0.012)):
        ts = np.maximum(0.0, t - dt)
        hit = (np.sin(2 * np.pi * 4780 * pm * ts) * np.exp(-ts / tau) +
               0.72 * np.sin(2 * np.pi * 7360 * pm * ts) * np.exp(-ts / (tau * 0.72)) +
               0.42 * np.sin(2 * np.pi * 10680 * pm * ts) * np.exp(-ts / (tau * 0.48)) +
               0.56 * _norm(_bp(rng.standard_normal(n), 3800.0, 12400.0)) * np.exp(-ts / 0.0022))
        bounces += (t >= dt) * amp * hit
    mono = _norm(0.62 * air_ring + 0.42 * eject_ping + 0.96 * bounces)
    st = _pan_stereo(mono, 0.12 + 0.70 * safe_pow(u, 0.80))
    st[:, 0] += 0.22 * _delay(st[:, 1], 14.0)
    st[:, 1] += 0.20 * _delay(st[:, 0], 18.0)
    return st


def build_sfx_stem(out_wav: Path) -> Path:
    rng = np.random.default_rng(20260703)
    buf = _courtyard_ambient_bed(rng)
    ev_s = lambda k: C.EV[k] / float(C.FPS)

    _mix(buf, _hinge_latch_unlock(rng), ev_s("hinge_unlock"), gain=0.68, pan=-0.12)
    swing_dur = max(0.50, ev_s("swing_lock_60") - ev_s("swing_start"))
    _mix(buf, _heavy_hinge_swing(rng, dur_s=swing_dur), ev_s("swing_start"), gain=0.46)
    _mix(buf, _hinge_lock_clunk(rng), ev_s("swing_lock_60"), gain=0.96)

    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        _mix(buf, braam[: int(0.55 * SR)], ev_s("swing_lock_60") + 0.006, gain=0.16)
        _mix(buf, braam, ev_s("shot_fire") + 0.015, gain=0.22)

    _mix(buf, _tactical_lcd_hud_boot(rng), ev_s("camera_lock_on") - 0.280, gain=0.54)
    _mix(buf, _rear_trigger_pull(rng), ev_s("rear_trigger_pull"), gain=0.46, pan=-0.28)
    link_dur = max(0.50, ev_s("front_trigger_break") - ev_s("linkage_transfer"))
    _mix(buf, _steel_linkage_rod_pull(rng, dur_s=link_dur), ev_s("linkage_transfer"), gain=0.56)
    _mix(buf, _pistol_trigger_break_click(rng), ev_s("front_trigger_break"), gain=0.84, pan=0.24)

    _mix(buf, _urban_corridor_9mm_crack(rng), ev_s("shot_fire"), gain=1.08)
    _mix(buf, _glock_slide_cycle(rng), ev_s("slide_kick"), gain=0.76, pan=0.16)
    _mix(buf, _brass_casing_concrete_bounces(rng), ev_s("casing_eject"), gain=0.70)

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
