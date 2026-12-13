"""gen_sfx.py — Hard-Hitting Nocturnal .50 BMG, Chemical Fuse, Strontium Flare & Supersonic Doppler SFX (<= 315 lines)."""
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

import tracer_contract as C  # noqa: E402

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
def _soft_clip(x: np.ndarray, drive: float = 1.40) -> np.ndarray:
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


def _resample_pitch(sig: np.ndarray, ratio: float) -> np.ndarray:
    """Resample 1D/2D audio by playback speed ratio (<1.0 = deeper/heavier .50 BMG weight)."""
    n_out = max(16, int(round(len(sig) / max(0.25, ratio))))
    idx = np.linspace(0.0, len(sig) - 1, n_out)
    if sig.ndim == 1:
        return np.interp(idx, np.arange(len(sig)), sig)
    return np.column_stack([np.interp(idx, np.arange(len(sig)), sig[:, c]) for c in range(sig.shape[1])])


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


def _crackle_shower(rng: np.random.Generator, n: int, count: int, t_lo: float, t_hi: float, lo_hz: float, hi_hz: float) -> np.ndarray:
    """Pyrotechnic filtered-impulse spark crackles across stereo (zero metallic sine pings)."""
    imp_l, imp_r = np.zeros(n), np.zeros(n)
    i_lo, i_hi = max(0, int(t_lo * SR)), min(n - 120, int(t_hi * SR))
    if i_hi <= i_lo:
        return np.zeros((n, 2))
    for _ in range(count):
        pos, mlen = int(rng.integers(i_lo, i_hi)), int(rng.integers(24, 96))
        burst = rng.standard_normal(mlen) * np.exp(-np.arange(mlen) / float(rng.uniform(7.0, 26.0)))
        amp, ang = float(rng.uniform(0.35, 1.00)), (float(rng.uniform(-0.88, 0.88)) + 1.0) * (np.pi / 4.0)
        imp_l[pos : pos + mlen] += burst * amp * float(np.cos(ang))
        imp_r[pos : pos + mlen] += burst * amp * float(np.sin(ang))
    return np.column_stack([_norm(_bp(imp_l, lo_hz, hi_hz)), _norm(_bp(imp_r, lo_hz, hi_hz))])


def _valley_echo(dry_l: np.ndarray, dry_r: np.ndarray) -> np.ndarray:
    """Open-field dark-valley canyon slap-backs + progressively darkened horizon reflections."""
    el, er = np.zeros_like(dry_l), np.zeros_like(dry_r)
    for dl, dr, g, lo, hi in (
        (74.0, 88.0, 0.42, 160.0, 2600.0), (162.0, 184.0, 0.30, 120.0, 1550.0),
        (285.0, 318.0, 0.22, 95.0, 980.0), (460.0, 504.0, 0.16, 75.0, 620.0),
        (710.0, 768.0, 0.11, 60.0, 420.0), (1020.0, 1095.0, 0.07, 50.0, 300.0),
    ):
        bl, br = _bp(dry_l, lo, hi), _bp(dry_r, lo, hi)
        el += g * _delay(bl, dl) + (0.28 * g) * _delay(br, dr + 18.0)
        er += g * _delay(br, dr) + (0.28 * g) * _delay(bl, dl + 18.0)
    return np.column_stack([el, er])


def _nocturnal_range_bed(rng: np.random.Generator) -> np.ndarray:
    """Deep starry-night open firing-range wind bed + subtle dark-field ambient crickets."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        tiled = np.tile(wind, (int(np.ceil(N_SAMPLES / len(wind))) + 1, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 52.0, 460.0) * 0.020 + _bp(tiled[:, c], 1200.0, 3200.0) * 0.0025
    for c in range(2):
        bed[:, c] += _bp(_pinkish(rng, N_SAMPLES), 160.0, 880.0) * 0.0025
    t_all = np.arange(N_SAMPLES) / SR
    for f0, rate, phase, pan, amp in ((4180.0, 2.30, 0.12, -0.72, 0.0020), (4420.0, 2.68, 0.50, 0.68, 0.0016)):
        cyc = (t_all * rate + phase) % 1.0
        burst = np.where(cyc < 0.21, np.sin(np.pi * cyc / 0.21) ** 2, 0.0)
        chirp = np.sin(2.0 * np.pi * f0 * t_all) * burst * (0.5 + 0.5 * np.sin(2.0 * np.pi * 44.0 * t_all))
        ang = (pan + 1.0) * (np.pi / 4.0)
        bed[:, 0] += chirp * amp * float(np.cos(ang))
        bed[:, 1] += chirp * amp * float(np.sin(ang))
    return bed


def _heavy_bolt_lock(rng: np.random.Generator) -> np.ndarray:
    """Heavy .50 BMG machined steel bolt slide & twin-lug breech lock-in (chamber_lock @ f=28)."""
    n = int(0.42 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    slide = _norm(_bp(wn, 1450.0, 5600.0)) * (1.0 - np.exp(-t / 0.007)) * np.exp(-t / 0.045) * 0.56
    t1, t2 = np.maximum(0.0, t - 0.024), np.maximum(0.0, t - 0.066)
    thud = (t >= 0.024) * np.sin(2 * np.pi * np.cumsum(48.0 + 118.0 * np.exp(-t1 / 0.014)) / SR) * np.exp(-t1 / 0.068)
    lug = (t >= 0.024) * (0.74 * np.sin(2 * np.pi * 890 * t1) * np.exp(-t1 / 0.032) +
                          0.56 * np.sin(2 * np.pi * 2180 * t1) * np.exp(-t1 / 0.018) +
                          0.92 * _norm(_bp(wn, 1700.0, 7400.0)) * np.exp(-t1 / 0.008))
    latch = (t >= 0.066) * (_norm(_bp(wn, 2600.0, 8800.0)) * np.exp(-t2 / 0.0048) + 0.52 * np.sin(2 * np.pi * 2740 * t2) * np.exp(-t2 / 0.015))
    return _soft_clip(_norm(slide + 0.96 * thud + 0.90 * lug + 0.78 * latch), 1.30)


def _bmg50_powder_blast(rng: np.random.Generator) -> np.ndarray:
    """Thunderous .50 BMG chamber powder detonation: real PD gunshots + 50Hz punch + dark valley echo."""
    n = int(2.15 * SR)
    t, wn, pink = np.arange(n) / SR, rng.standard_normal(n), _pinkish(rng, n)
    atk = 1.0 - np.exp(-t / 0.0003)
    crack = _soft_clip(_norm(0.80 * (1.0 - t / 0.0028) * atk * np.exp(-t / 0.0026) +
                             0.72 * _norm(_bp(pink, 240.0, 1950.0)) * atk * np.exp(-t / 0.018) +
                             0.48 * _norm(_bp(wn, 2100.0, 8400.0)) * atk * np.exp(-t / 0.0045)), 1.50)
    phi50 = 2.0 * np.pi * np.cumsum(29.0 + 21.0 * np.exp(-t / 0.085) + 78.0 * np.exp(-t / 0.018)) / SR
    sub50 = _norm(_hp((np.sin(phi50) + 0.44 * np.sin(2 * phi50) * np.exp(-t / 0.048)) * (1.0 - np.exp(-t / 0.0004)) * np.exp(-t / 0.175), 24.0))
    roar = _soft_clip(_norm(0.82 * _norm(_bp(pink, 95.0, 760.0, order=3)) * np.exp(-t / 0.095) +
                            0.55 * _norm(_bp(pink, 75.0, 310.0)) * np.exp(-t / 0.160)), 1.35)
    dry = 1.05 * crack + 1.35 * sub50 + 1.06 * roar
    st = np.column_stack([dry, dry]) + 0.42 * _valley_echo(dry, dry)
    for name, ratio, g in (("pd_gunshot_a.wav", 1.0, 0.78), ("pd_gunshot_b.wav", 0.78, 0.68)):
        smp = _load_sample(name)
        if smp is not None:
            s2 = _resample_pitch(smp, ratio) if ratio != 1.0 else smp
            st[: min(n, len(s2))] += s2[: min(n, len(s2))] * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.28)


def _chemical_fuse_sizzle(rng: np.random.Generator, dur_s: float = 2.15, ramp_up: bool = False) -> np.ndarray:
    """Intense pressurized sizzling chemical primer/fuse ignition hiss + incandescent spark crackles."""
    n = int(round(dur_s * SR))
    t, u = np.arange(n) / SR, np.arange(n) / max(dur_s * SR, 1.0)
    wn_l, wn_r, p_l, p_r = rng.standard_normal(n), rng.standard_normal(n), _pinkish(rng, n), _pinkish(rng, n)
    if ramp_up:
        env = (0.35 + 0.65 * (u ** 1.35)) * (1.0 - np.exp(-t / 0.020)) * np.clip((dur_s - t) / 0.025, 0.0, 1.0)
    else:
        env = (1.0 - np.exp(-t / 0.012)) * (0.48 + 0.52 * np.exp(-t / 0.62)) * np.clip((dur_s - t) / 0.09, 0.0, 1.0)
    flut_l, flut_r = 0.78 + 0.22 * _lp(rng.standard_normal(n), 28.0), 0.78 + 0.22 * _lp(rng.standard_normal(n), 28.0)
    sput_l, sput_r = _norm(_bp(p_l, 620.0, 1750.0)) * env * flut_l, _norm(_bp(p_r, 620.0, 1750.0)) * env * flut_r
    hiss_l, hiss_r = _norm(_bp(wn_l, 2500.0, 6400.0)) * env * flut_l, _norm(_bp(wn_r, 2500.0, 6400.0)) * env * flut_r
    sear_l, sear_r = _norm(_bp(wn_l, 6400.0, 12200.0)) * env, _norm(_bp(wn_r, 6400.0, 12200.0)) * env
    crk = _crackle_shower(rng, n, count=95 if not ramp_up else 48, t_lo=0.01, t_hi=dur_s - 0.04, lo_hz=2800.0, hi_hz=11500.0)
    pop = 0.0 if ramp_up else 0.50 * (1.0 - np.exp(-t / 0.001)) * np.exp(-t / 0.028) * (
        0.55 * _norm(_bp(wn_l, 1400.0, 7200.0)) + 0.45 * np.sin(2 * np.pi * np.cumsum(140.0 + 260.0 * np.exp(-t / 0.010)) / SR)
    )
    st = np.column_stack([
        0.52 * sput_l + 0.88 * hiss_l + 0.76 * sear_l + 0.72 * crk[:, 0] + pop,
        0.52 * sput_r + 0.88 * hiss_r + 0.76 * sear_r + 0.72 * crk[:, 1] + pop,
    ])
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.24)


def _rifled_barrel_roar(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Pressurized .50 BMG rifled barrel acceleration + copper-on-steel spin rasp (barrel_travel)."""
    n = int(round(dur_s * SR))
    t, u = np.arange(n) / SR, np.arange(n) / max(dur_s * SR, 1.0)
    p_l, p_r = _pinkish(rng, n), _pinkish(rng, n)
    env = (1.0 - np.exp(-t / 0.040)) * np.clip((dur_s - t) / 0.030, 0.0, 1.0) * (0.48 + 0.52 * (u ** 1.15))
    bore_l = _norm(_bp(p_l, 130.0, 1450.0)) * 0.82 + _norm(_bp(p_l, 1500.0, 4800.0)) * 0.42
    bore_r = _norm(_bp(p_r, 130.0, 1450.0)) * 0.82 + _norm(_bp(p_r, 1500.0, 4800.0)) * 0.42
    rasp = _norm(_bp(p_l + p_r, 900.0, 3600.0)) * (0.65 + 0.35 * np.sin(2 * np.pi * np.cumsum(460.0 + 1480.0 * (u ** 1.45)) / SR)) * 0.34
    ang = (-0.42 + 0.84 * u + 1.0) * (np.pi / 4.0)
    st = np.column_stack([(bore_l + rasp) * env * np.cos(ang), (bore_r + rasp) * env * np.sin(ang)])
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.22)


def _night_range_rifle_crack(rng: np.random.Generator) -> np.ndarray:
    """Deep night-range .50 BMG rifle crack: pd_gunshot_a/b + 50Hz punch + open-field dark valley echo."""
    n = int(2.65 * SR)
    t, wn, pink = np.arange(n) / SR, rng.standard_normal(n), _pinkish(rng, n)
    atk = 1.0 - np.exp(-t / 0.00025)
    crack = _soft_clip(_norm(0.88 * (1.0 - t / 0.0018) * atk * np.exp(-t / 0.0016) +
                             0.82 * _norm(_bp(wn, 2000.0, 11200.0)) * atk * np.exp(-t / 0.0048) +
                             0.72 * _norm(_bp(pink, 240.0, 2200.0)) * atk * np.exp(-t / 0.017)), 1.55)
    phi50 = 2.0 * np.pi * np.cumsum(32.0 + 18.0 * np.exp(-t / 0.075) + 85.0 * np.exp(-t / 0.015)) / SR
    punch50 = _norm(_hp((np.sin(phi50) + 0.42 * np.sin(2 * phi50) * np.exp(-t / 0.042)) * atk * np.exp(-t / 0.135), 25.0))
    baffle = (0.42 * np.sin(2 * np.pi * 1420 * t) * np.exp(-t / 0.014) + 0.28 * np.sin(2 * np.pi * 2960 * t) * np.exp(-t / 0.008)) * atk
    dry = 1.22 * crack + 1.28 * punch50 + 0.34 * baffle
    st = np.column_stack([dry, dry])
    for name, ratio, g in (("pd_gunshot_a.wav", 1.0, 0.88), ("pd_gunshot_b.wav", 0.82, 0.72)):
        smp = _load_sample(name)
        if smp is not None:
            s2 = _resample_pitch(smp, ratio) if ratio != 1.0 else smp
            st[: min(n, len(s2))] += s2[: min(n, len(s2))] * g
    st += 0.56 * _valley_echo(st[:, 0], st[:, 1])
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.26)


def _strontium_flare_eruption(rng: np.random.Generator, dur_s: float = 3.20) -> np.ndarray:
    """Dramatic 50m strontium flare ignition WHOOSH & crackling roaring rocket-flare tail."""
    n = int(round(dur_s * SR))
    t = np.arange(n) / SR
    wn_l, wn_r, p_l, p_r = rng.standard_normal(n), rng.standard_normal(n), _pinkish(rng, n), _pinkish(rng, n)
    w_env = (1.0 - np.exp(-t / 0.014)) * np.exp(-t / 0.24)
    w_lo_l, w_lo_r = _norm(_bp(p_l, 120.0, 720.0)) * w_env * np.exp(-t / 0.18), _norm(_bp(p_r, 120.0, 720.0)) * w_env * np.exp(-t / 0.18)
    w_hi_l = _norm(_bp(wn_l, 900.0, 4800.0)) * (1.0 - np.exp(-t / 0.032)) * np.exp(-t / 0.32)
    w_hi_r = _norm(_bp(wn_r, 900.0, 4800.0)) * (1.0 - np.exp(-t / 0.032)) * np.exp(-t / 0.32)
    ign_boom = _norm(np.sin(2 * np.pi * np.cumsum(38.0 + 145.0 * np.exp(-t / 0.026)) / SR) * (1.0 - np.exp(-t / 0.002)) * np.exp(-t / 0.16))

    jet_env = (1.0 - np.exp(-t / 0.042)) * np.clip((dur_s - t) / 0.34, 0.0, 1.0)
    spin_l = 0.78 + 0.22 * np.sin(2.0 * np.pi * 18.5 * t) * (0.7 + 0.3 * _lp(rng.standard_normal(n), 8.0))
    spin_r = 0.78 + 0.22 * np.sin(2.0 * np.pi * 18.5 * t + 1.57) * (0.7 + 0.3 * _lp(rng.standard_normal(n), 8.0))
    roar_l, roar_r = _norm(_bp(p_l, 140.0, 1180.0, order=3)) * jet_env * spin_l, _norm(_bp(p_r, 140.0, 1180.0, order=3)) * jet_env * spin_r
    torch_l, torch_r = _norm(_bp(p_l, 1550.0, 5200.0)) * jet_env * spin_l, _norm(_bp(p_r, 1550.0, 5200.0)) * jet_env * spin_r
    sear_l, sear_r = _norm(_bp(wn_l, 5200.0, 12400.0)) * jet_env, _norm(_bp(wn_r, 5200.0, 12400.0)) * jet_env
    crk = _crackle_shower(rng, n, count=125, t_lo=0.02, t_hi=dur_s - 0.12, lo_hz=3000.0, hi_hz=12000.0)
    st = np.column_stack([
        1.15 * w_lo_l + 0.92 * w_hi_l + 0.92 * ign_boom + 0.88 * roar_l + 0.78 * torch_l + 0.62 * sear_l + 0.78 * crk[:, 0],
        1.15 * w_lo_r + 0.92 * w_hi_r + 0.92 * ign_boom + 0.88 * roar_r + 0.78 * torch_r + 0.62 * sear_r + 0.78 * crk[:, 1],
    ])
    smp = _load_sample("pd_gunshot_b.wav")
    if smp is not None:
        thump = _resample_pitch(smp, 0.65)
        m = min(n, len(thump))
        for c in range(2):
            st[:m, c] += _lp(thump[:m, c], 680.0) * 0.45
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.30)


def _supersonic_doppler_zip(rng: np.random.Generator, dur_s: float = 0.94, pan0: float = -0.92, pan1: float = 0.94) -> np.ndarray:
    """Razor-sharp supersonic Doppler zip streaking left-to-right across stereo night air."""
    n = int(round(dur_s * SR))
    t, tc = np.arange(n) / SR, 0.34 * dur_s
    u, dt_c = t / max(dur_s, 1e-6), (t - tc) / (0.095 * dur_s)
    prox = 1.0 / (1.0 + dt_c * dt_c)
    wn, pk = rng.standard_normal(n), _pinkish(rng, n)
    jet_hi = _norm(_bp(wn, 3400.0, 9600.0)) * (np.clip(1.0 - (t / max(tc, 1e-6)), 0.0, 1.0) ** 0.7) * prox
    jet_mid = _norm(_bp(pk, 1200.0, 4200.0)) * np.exp(-((t - tc) / (0.14 * dur_s)) ** 2) * (0.4 + 0.6 * prox)
    jet_lo = _norm(_bp(pk, 260.0, 1150.0)) * (np.clip((t - tc) / max(dur_s - tc, 1e-6), 0.0, 1.0) ** 0.6) * np.exp(-np.maximum(0.0, t - tc) / (0.36 * dur_s))
    ts = np.maximum(0.0, t - tc)
    atk_c = (t >= tc).astype(np.float64) * (1.0 - np.exp(-ts / 0.00025))
    mach = atk_c * (
        0.95 * (1.0 - ts / 0.0014) * np.exp(-ts / 0.0012) + 0.90 * _norm(_bp(wn, 2200.0, 11800.0)) * np.exp(-ts / 0.0042)
        + 0.58 * np.sin(2 * np.pi * np.cumsum(46.0 + 130.0 * np.exp(-ts / 0.012)) / SR) * np.exp(-ts / 0.048)
    )
    whine = np.sin(2 * np.pi * np.cumsum(2150.0 / (1.0 + 0.88 * np.tanh(dt_c) + 0.94) + 280.0) / SR) * prox * 0.24
    tail = _norm(_bp(wn, 2800.0, 9200.0)) * (t >= tc) * np.exp(-ts / (0.28 * dur_s)) * 0.42
    fade = (1.0 - np.exp(-t / 0.018)) * np.clip((dur_s - t) / 0.075, 0.0, 1.0)
    mono = _soft_clip(_norm((0.88 * jet_hi + 1.05 * jet_mid + 0.92 * jet_lo + 1.25 * mach + whine + tail) * fade), 1.32)
    ang = (np.clip(pan0 + (pan1 - pan0) * (u ** 0.82), -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    left, right = mono * np.cos(ang), _delay(mono, 0.35) * np.sin(ang)
    return np.column_stack([left + 0.14 * _delay(_bp(left, 200.0, 1800.0), 95.0), right + 0.14 * _delay(_bp(right, 200.0, 1800.0), 112.0)])


def _helmet_impact_burst(rng: np.random.Generator, is_exit: bool = False) -> np.ndarray:
    """Ballistic composite helmet crack, crunch, 42-65Hz pass-through sub-bass boom & exit spark hiss."""
    dur_s = 1.45 if is_exit else 1.05
    n = int(round(dur_s * SR))
    t, wn, pk = np.arange(n) / SR, rng.standard_normal(n), _pinkish(rng, n)
    atk = 1.0 - np.exp(-t / 0.00025)
    crack = _soft_clip(_norm(0.92 * _norm(_bp(wn, 2200.0, 11800.0)) * atk * np.exp(-t / 0.0065) +
                             0.85 * _norm(_bp(pk, 620.0, 3400.0)) * atk * np.exp(-t / (0.042 if is_exit else 0.028))), 1.45)
    f_sub = (40.0 + 25.0 * np.exp(-t / 0.095)) if is_exit else (46.0 + 38.0 * np.exp(-t / 0.060))
    sub = _norm(_hp(np.sin(2.0 * np.pi * np.cumsum(f_sub) / SR) * atk * np.exp(-t / (0.28 if is_exit else 0.19)), 26.0))
    crunch = _crackle_shower(rng, n, count=68 if is_exit else 42, t_lo=0.002, t_hi=0.52 if is_exit else 0.24, lo_hz=900.0, hi_hz=8800.0)
    hiss = _norm(_bp(wn, 3200.0, 11500.0)) * (1.0 - np.exp(-t / 0.012)) * np.exp(-t / (0.42 if is_exit else 0.14)) * (0.62 if is_exit else 0.28)
    dry = 1.10 * crack + (1.42 if is_exit else 1.24) * sub + hiss
    st = np.column_stack([dry + 0.72 * crunch[:, 0], dry + 0.72 * crunch[:, 1]]) + 0.28 * _valley_echo(dry, dry)
    smp = _load_sample("pd_gunshot_b.wav" if is_exit else "pd_gunshot_a.wav")
    if smp is not None:
        s2 = _resample_pitch(smp, 0.76 if is_exit else 1.18)
        st[: min(n, len(s2))] += s2[: min(n, len(s2))] * (0.72 if is_exit else 0.68)
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.30)


def build_sfx_stem(out_wav: Path) -> Path:
    rng, ev_s = np.random.default_rng(202650), lambda k: C.EV[k] / float(C.FPS)
    buf = _nocturnal_range_bed(rng)
    t_open = ev_s("opening_shot")
    _mix(buf, _night_range_rifle_crack(rng), t_open, gain=0.86)
    _mix(buf, _supersonic_doppler_zip(rng, dur_s=0.92, pan0=-0.78, pan1=0.94), t_open + 0.02, gain=0.90)
    _mix(buf, _supersonic_doppler_zip(rng, dur_s=0.82, pan0=-0.62, pan1=0.84), t_open + 0.46, gain=0.44)
    _mix(buf, _heavy_bolt_lock(rng), ev_s("chamber_lock"), gain=0.76, pan=-0.14)
    _mix(buf, _bmg50_powder_blast(rng), ev_s("powder_ignite"), gain=0.98)
    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        _mix(buf, braam, ev_s("powder_ignite") + 0.015, gain=0.20)
        _mix(buf, braam, ev_s("strontium_eruption") + 0.010, gain=0.24)
        _mix(buf, braam, ev_s("impact_entry") + 0.005, gain=0.28)
        _mix(buf, braam, ev_s("exit_burst") + 0.005, gain=0.34)
    _mix(buf, _chemical_fuse_sizzle(rng, dur_s=2.40, ramp_up=False), ev_s("sub_igniter_lit"), gain=0.72)
    _mix(buf, _rifled_barrel_roar(rng, dur_s=max(0.80, ev_s("muzzle_exit") - ev_s("barrel_travel") + 0.05)), ev_s("barrel_travel"), gain=0.58)
    _mix(buf, _night_range_rifle_crack(rng), ev_s("muzzle_exit"), gain=1.00)
    _mix(buf, _chemical_fuse_sizzle(rng, dur_s=max(0.32, ev_s("strontium_eruption") - ev_s("delay_burn_end") + 0.06), ramp_up=True), ev_s("delay_burn_end"), gain=0.68)
    _mix(buf, _strontium_flare_eruption(rng, dur_s=max(2.80, ev_s("bgm_silence_start") - ev_s("strontium_eruption") + 0.14)), ev_s("strontium_eruption"), gain=0.94)
    _mix(buf, _supersonic_doppler_zip(rng, dur_s=0.92, pan0=-0.94, pan1=0.60), ev_s("bgm_resume") + 0.06, gain=0.84)
    _mix(buf, _helmet_impact_burst(rng, is_exit=False), ev_s("impact_entry"), gain=1.02)
    _mix(buf, _chemical_fuse_sizzle(rng, dur_s=0.95, ramp_up=False), ev_s("impact_entry") + 0.08, gain=0.58)
    _mix(buf, _helmet_impact_burst(rng, is_exit=True), ev_s("exit_burst"), gain=1.10)
    _mix(buf, _supersonic_doppler_zip(rng, dur_s=0.86, pan0=-0.10, pan1=0.96), ev_s("exit_burst") + 0.04, gain=0.86)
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
