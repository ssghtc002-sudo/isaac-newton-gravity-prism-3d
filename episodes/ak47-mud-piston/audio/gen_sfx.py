"""gen_sfx.py — Hard-Hitting Ballistic & Mud-Trench AK-47 Foley (real PD/CC0 layered, +/-1f C.EV, <= 330 lines)."""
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

import ak47_contract as C  # noqa: E402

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
def _soft_clip(x: np.ndarray, drive: float = 1.45) -> np.ndarray:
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

def _trench_ambient_bed(rng: np.random.Generator) -> np.ndarray:
    """Overcast wet forest-trench ambience: real howling wind + soft pine-canopy drizzle."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        tiled = np.tile(wind, (int(np.ceil(N_SAMPLES / len(wind))) + 1, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 80.0, 580.0) * 0.015
    for c in range(2):
        bed[:, c] += _bp(_pinkish(rng, N_SAMPLES), 1800.0, 6600.0) * 0.0038 + _bp(_pinkish(rng, N_SAMPLES), 55.0, 290.0) * 0.0025
    return bed

def _ak_trigger_pull(rng: np.random.Generator) -> np.ndarray:
    """Gritty stamped-steel AK trigger take-up scrape (f=14..26)."""
    n = int(0.19 * SR)
    t = np.arange(n) / SR
    env = (1.0 - np.exp(-t / 0.012)) * np.exp(-t / 0.13)
    scrape = _norm(_bp(rng.standard_normal(n), 1500.0, 4800.0)) * env * (0.68 + 0.32 * np.sin(2 * np.pi * 72 * t))
    return _norm(0.75 * scrape + np.sin(2 * np.pi * 2380 * t) * np.exp(-t / 0.007) * 0.40)

def _ak_trigger_break(rng: np.random.Generator) -> np.ndarray:
    """Crisp two-stage AK sear break & heavy steel hammer drop."""
    n = int(0.050 * SR)
    t = np.arange(n) / SR
    sear = (np.sin(2 * np.pi * 2720 * t) + 0.65 * np.sin(2 * np.pi * 4480 * t)) * np.exp(-t / 0.0045)
    hammer = np.sin(2 * np.pi * 1240 * t) * np.exp(-t / 0.0085) * 0.62
    return _norm(0.55 * sear + hammer + 0.85 * _norm(_bp(rng.standard_normal(n), 1900.0, 7200.0)) * np.exp(-t / 0.0024))

def _ak47_rifle_crack(rng: np.random.Generator) -> np.ndarray:
    """Hard-hitting 7.62x39mm AK-47 crack: real PD gunshots + 2-6kHz supersonic burst + 55Hz thump + carrier clack."""
    n = int(1.65 * SR)
    t, pink, wn = np.arange(n) / SR, _pinkish(rng, n), rng.standard_normal(n)

    # Layer A: Razor 0.32ms supersonic crack (2-6 kHz burst + N-wave + barrel shock harmonics)
    atk = 1.0 - np.exp(-t / 0.00032)
    n_wave = (1.0 - t / 0.0024) * atk * np.exp(-t / 0.0020)
    crack_hi = _norm(_bp(wn, 2000.0, 6200.0, order=3)) * atk * (np.exp(-t / 0.0032) + 0.42 * np.exp(-np.maximum(0.0, t - 0.006) / 0.0085))
    imp_mid = _norm(_bp(pink, 520.0, 2400.0)) * atk * np.exp(-t / 0.0095)
    bore_res = (0.58 * np.sin(2 * np.pi * 860 * t) * np.exp(-t / 0.0065) +
                0.48 * np.sin(2 * np.pi * 1790 * t) * np.exp(-t / 0.0042) +
                0.34 * np.sin(2 * np.pi * 3240 * t) * np.exp(-t / 0.0024)) * atk
    layer_a = _soft_clip(_norm(0.80 * n_wave + 0.98 * crack_hi + 0.72 * imp_mid + 0.50 * bore_res), 1.55)

    # Layer B: Deep 55 Hz chest thump (145 Hz -> 55 Hz punch with subharmonic weight)
    phi = 2.0 * np.pi * np.cumsum(55.0 + 95.0 * np.exp(-t / 0.017)) / SR
    cos_atk = np.where(t < 0.00035, 0.5 * (1.0 - np.cos(np.pi * t / 0.00035)), 1.0)
    sub_env = cos_atk * (0.68 * np.exp(-t / 0.082) + 0.32 * np.exp(-t / 0.165))
    sub_harm = np.sin(phi) + 0.42 * np.sin(2 * phi) * np.exp(-t / 0.036) + 0.18 * np.sin(0.5 * phi) * np.exp(-t / 0.11)
    layer_b = _soft_clip(_norm(_hp(sub_harm * sub_env, 26.0)), 1.35)

    # Layer C: Immediate steel bolt-carrier clack (+14ms receiver shock)
    tc = np.maximum(0.0, t - 0.014)
    carrier_clack = (t >= 0.014) * (
        0.78 * _norm(_bp(wn, 1400.0, 5600.0)) * np.exp(-tc / 0.0065)
        + 0.55 * np.sin(2 * np.pi * 1160 * tc) * np.exp(-tc / 0.022)
        + 0.45 * np.sin(2 * np.pi * 2640 * tc) * np.exp(-tc / 0.014)
    )

    # Layer D: Propellant bark + wet trench slapback reflections
    bark = _soft_clip(_norm(0.82 * _norm(_bp(pink, 170.0, 1180.0, order=3)) * np.exp(-t / 0.048) +
                            0.58 * _norm(_bp(pink, 120.0, 420.0)) * np.exp(-t / 0.085)), 1.35)
    ref_src = 0.65 * bark + 0.35 * _lp(layer_a, 2800.0)
    r1, r2, r3 = _bp(ref_src, 160.0, 2200.0), _bp(ref_src, 110.0, 1100.0), _bp(ref_src, 75.0, 540.0)
    refl_l = 0.34 * _delay(r1, 36.0) + 0.24 * (_delay(r2, 84.0) + 0.45 * _delay(r2, 102.0)) + 0.16 * _delay(r3, 176.0)
    refl_r = 0.32 * _delay(r1, 43.0) + 0.23 * (_delay(r2, 95.0) + 0.45 * _delay(r2, 113.0)) + 0.15 * _delay(r3, 194.0)
    t_env = (1.0 - np.exp(-t / 0.028)) * np.exp(-t / 0.30)
    tail = np.column_stack([_bp(_pinkish(rng, n), 75.0, 520.0) * t_env * 0.20, _bp(_pinkish(rng, n), 75.0, 520.0) * t_env * 0.20])

    dry = 1.25 * layer_a + 1.22 * layer_b + 0.95 * bark + 0.65 * carrier_clack
    st = np.column_stack([dry + refl_l, dry + refl_r]) + tail
    for name, g, d_ms in (("pd_gunshot_a.wav", 1.18, 0.0), ("pd_gunshot_b.wav", 0.85, 5.5)):
        smp = _load_sample(name)
        if smp is not None:
            smp_n, d = _norm(smp), int(round(d_ms * 1e-3 * SR))
            m = min(n - d, len(smp_n))
            if m > 0:
                st[d : d + m] += smp_n[:m] * g
    return _soft_clip(_norm(st), 1.35)

def _bore_bullet_rip(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Supersonic 7.62mm bullet tearing down rifled barrel (L->R sweep into gas port)."""
    n = int(round(dur_s * SR))
    t, u = np.arange(n) / SR, np.arange(n) / max(dur_s * SR, 1.0)
    rifling = _norm(_bp(rng.standard_normal(n), 1400.0, 5200.0)) * (0.35 + 0.65 * (u ** 0.7))
    whine = np.sin(2 * np.pi * np.cumsum(980.0 + 1850.0 * (u ** 1.4)) / SR) * 0.26
    rumble = _norm(_bp(_pinkish(rng, n), 140.0, 580.0)) * (0.5 + 0.5 * u) * 0.55
    mono = _norm((0.75 * rifling + whine + rumble) * (1.0 - np.exp(-t / 0.06)) * np.clip((dur_s - t) / 0.08, 0.0, 1.0))
    ang = (np.clip(-0.55 + 1.10 * u, -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])

def _gas_port_roar(rng: np.random.Generator, dur_to_piston: float) -> np.ndarray:
    """Roaring high-pressure superheated gas jet blasting up port & surging through steel gas tube."""
    dur = max(1.15, dur_to_piston + 0.42)
    n = int(round(dur * SR))
    t, u = np.arange(n) / SR, np.arange(n) / (dur * SR)
    surge = (1.0 - np.exp(-t / 0.006)) * (0.72 + 0.44 * np.exp(-((t - dur_to_piston * 0.78) / 0.24) ** 2))
    surge *= np.exp(-np.maximum(0.0, t - dur_to_piston * 0.96) / 0.20)
    hiss_l = _norm(_bp(rng.standard_normal(n), 2200.0, 7400.0, order=3)) * surge
    hiss_r = _norm(_bp(rng.standard_normal(n), 2200.0, 7400.0, order=3)) * surge
    roar_l, roar_r = _norm(_bp(_pinkish(rng, n), 320.0, 1650.0)) * surge * 0.92, _norm(_bp(_pinkish(rng, n), 320.0, 1650.0)) * surge * 0.92
    pop = np.sin(2 * np.pi * np.cumsum(78.0 + 210.0 * np.exp(-t / 0.014)) / SR) * np.exp(-t / 0.055) * 0.88
    jet = np.sin(2 * np.pi * np.cumsum(1680.0 * (560.0 / 1680.0) ** u) / SR) * surge * 0.24
    return _soft_clip(_norm(np.column_stack([0.85 * hiss_l + roar_l + pop + jet, 0.85 * hiss_r + roar_r + pop + jet * 0.92])), 1.30)

def _steel_piston_slam(rng: np.random.Generator) -> np.ndarray:
    """Heavy raw steel piston slam: deep sub thud + resonant hardened-steel ring + carrier rail grind."""
    n = int(1.35 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    thud = np.sin(2 * np.pi * np.cumsum(46.0 + 135.0 * np.exp(-t / 0.012)) / SR) * (1.0 - np.exp(-t / 0.0008)) * np.exp(-t / 0.085)
    ring = (0.85 * np.sin(2 * np.pi * 620 * t) * np.exp(-t / 0.058) + 0.72 * np.sin(2 * np.pi * 1460 * t) * np.exp(-t / 0.042) +
            0.56 * np.sin(2 * np.pi * 2790 * t) * np.exp(-t / 0.028) + 0.40 * np.sin(2 * np.pi * 4210 * t) * np.exp(-t / 0.016))
    smash = _norm(_bp(wn, 420.0, 6200.0)) * (1.0 - np.exp(-t / 0.0005)) * np.exp(-t / 0.015)
    rail_env = (1.0 - np.exp(-np.maximum(0.0, t - 0.022) / 0.032)) * np.exp(-np.maximum(0.0, t - 0.08) / 0.62)
    rail = _norm(_bp(wn, 1450.0, 5400.0)) * rail_env * (0.68 + 0.32 * np.sin(2 * np.pi * 58 * t)) * 0.48
    mono = 1.15 * thud + 0.88 * ring + 1.05 * smash + rail
    st, snap = np.column_stack([mono, _delay(mono, 1.4)]), _load_sample("pd_gunshot_b.wav")
    if snap is not None:
        m = min(int(0.045 * SR), len(snap))
        for c in range(2):
            st[:m, c] += _norm(_hp(snap[:m, c], 1100.0)) * np.exp(-t[:m] / 0.012) * 0.55
    return _soft_clip(_norm(st), 1.38)

def _bolt_unlock_twist(rng: np.random.Generator) -> np.ndarray:
    """Hardened-steel 2-lug rotating bolt cam-slot twist & crisp metallic double unlock clink."""
    n = int(0.24 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    cam = _norm(_bp(wn, 2200.0, 7800.0)) * np.exp(-t / 0.008)
    ring = 0.72 * np.sin(2 * np.pi * 2140 * t) * np.exp(-t / 0.028) + 0.50 * np.sin(2 * np.pi * 3680 * t) * np.exp(-t / 0.018)
    t2 = np.maximum(0.0, t - 0.030)
    lug = (t >= 0.030) * (_norm(_bp(wn, 1500.0, 6200.0)) * np.exp(-t2 / 0.006) + 0.52 * np.sin(2 * np.pi * 2920 * t2) * np.exp(-t2 / 0.022))
    return _norm(0.88 * cam + 0.68 * ring + 0.80 * lug)

def _brass_casing_ping(rng: np.random.Generator) -> np.ndarray:
    """Crisp spinning 7.62x39mm brass casing ping panning outward past camera."""
    n = int(0.88 * SR)
    t, u = np.arange(n) / SR, np.arange(n) / (0.88 * SR)
    wob, am = 1.0 + 0.016 * np.sin(2 * np.pi * 10.4 * t), 0.62 + 0.38 * np.sin(2 * np.pi * 10.4 * t + 0.4)
    modes = (1.00 * np.sin(2 * np.pi * np.cumsum(3720.0 * wob) / SR) * np.exp(-t / 0.28) +
             0.78 * np.sin(2 * np.pi * np.cumsum(5940.0 * wob) / SR) * np.exp(-t / 0.21) +
             0.52 * np.sin(2 * np.pi * np.cumsum(8780.0 * wob) / SR) * np.exp(-t / 0.14) +
             0.28 * np.sin(2 * np.pi * np.cumsum(11200.0 * wob) / SR) * np.exp(-t / 0.09))
    kick = _norm(_bp(rng.standard_normal(n), 4200.0, 11400.0)) * np.exp(-t / 0.0032)
    mono = _norm((0.92 * modes * am + 0.62 * kick) * (0.85 + 0.25 * np.sin(np.pi * np.minimum(u / 0.65, 1.0))))
    ang = (np.clip(-0.45 + 1.15 * (u ** 0.85), -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])

def _wet_mud_and_gravel_burst(rng: np.random.Generator) -> np.ndarray:
    """Visceral wet squelchy mud-splatter & gravel spray bursts layered with real pd_water_plunge slices."""
    n = int(1.65 * SR)
    t, p1, p2, wn = np.arange(n) / SR, _pinkish(rng, n), _pinkish(rng, n), rng.standard_normal(n)
    sq_l, sq_r = np.zeros(n), np.zeros(n)
    bursts = (
        (0.00, 960.0, 240.0, -0.45, 0.85), (0.06, 820.0, 200.0, 0.35, 0.90), (0.14, 1120.0, 290.0, -0.22, 0.95),
        (0.24, 740.0, 185.0, 0.48, 1.00), (0.35, 980.0, 230.0, -0.52, 1.05), (0.46, 680.0, 175.0, 0.30, 1.10),
        (0.54, 1080.0, 260.0, -0.15, 1.15), (0.65, 760.0, 195.0, 0.55, 0.92), (0.79, 890.0, 220.0, -0.38, 0.82),
        (0.95, 640.0, 170.0, 0.25, 0.72),
    )
    for idx, (dt, f_hi, f_lo, pan, amp) in enumerate(bursts):
        ts, mask = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64)
        env = mask * (1.0 - np.exp(-ts / 0.0035)) * np.exp(-ts / 0.092)
        f_sw = f_lo + (f_hi - f_lo) * np.exp(-ts / 0.028)
        bub = (np.sin(2 * np.pi * np.cumsum(f_sw) / SR) + 0.35 * np.sin(2 * np.pi * np.cumsum(f_sw * 1.6) / SR)) * env * 0.56
        slap = _norm(_bp(p1 if idx % 2 == 0 else p2, f_lo * 0.75, f_hi * 1.8)) * env * 0.88
        sig = (bub + slap + np.sin(2 * np.pi * 115.0 * ts) * mask * np.exp(-ts / 0.024) * 0.42) * amp
        ang = (pan + 1.0) * (np.pi / 4.0)
        sq_l, sq_r = sq_l + sig * float(np.cos(ang)), sq_r + sig * float(np.sin(ang))

    grit_hi = _norm(_bp(wn, 2800.0, 9600.0))
    for k in range(28):
        dt = 0.02 + 0.038 * k + float(rng.uniform(-0.012, 0.012))
        if 0.0 <= dt < 1.35:
            ts = np.maximum(0.0, t - dt)
            eg = (t >= dt) * np.exp(-ts / float(rng.uniform(0.005, 0.016))) * float(rng.uniform(0.32, 0.72))
            ang = (float(rng.uniform(-0.85, 0.85)) + 1.0) * (np.pi / 4.0)
            sq_l, sq_r = sq_l + grit_hi * eg * float(np.cos(ang)), sq_r + grit_hi * eg * float(np.sin(ang))

    st, plunge = np.column_stack([sq_l, sq_r]), _load_sample("pd_water_plunge.wav")
    if plunge is not None:
        pl_n = _norm(plunge)
        for off_s, lo, hi, g in ((0.00, 160.0, 2400.0, 0.85), (0.38, 120.0, 1400.0, 0.95), (0.58, 1600.0, 5600.0, 0.65)):
            i0 = int(round(off_s * SR))
            m = min(n - i0, len(pl_n))
            if m > 0:
                env_p = np.exp(-np.arange(m) / (0.45 * SR))
                for c in range(2):
                    st[i0 : i0 + m, c] += _bp(pl_n[:m, c], lo, hi) * env_p * g
    return _soft_clip(_norm(st), 1.30)

def _spring_zip_and_feed(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Brutal helical steel recoil spring snap-release + surging carrier zip forward."""
    n = int(round(dur_s * SR))
    t, wn, u = np.arange(n) / SR, rng.standard_normal(n), np.arange(n) / max(dur_s * SR, 1.0)
    snap0 = (_norm(_bp(wn, 1400.0, 6400.0)) * np.exp(-t / 0.012) + 0.6 * np.sin(2 * np.pi * 880 * t) * np.exp(-t / 0.025)) * 0.95
    f_sp = 580.0 + 1620.0 * (u ** 1.30)
    coil = np.sin(2 * np.pi * np.cumsum(f_sp) / SR) * (0.62 + 0.38 * np.sin(2 * np.pi * 46 * t)) + 0.48 * np.sin(2 * np.pi * np.cumsum(f_sp * 1.92) / SR)
    slide = _norm(_bp(wn, 1800.0, 6400.0)) * (0.38 + 0.62 * u)
    env = (1.0 - np.exp(-t / 0.018)) * np.clip((dur_s - t) / 0.03, 0.0, 1.0)
    return _soft_clip(_norm(snap0 + (0.62 * coil + 0.78 * slide) * env), 1.25)

def _ak_bolt_clack_shut(rng: np.random.Generator) -> np.ndarray:
    """Thunderous spring-loaded AK bolt-closing CLACK: 55Hz mass slam + 2-lug breech lock + receiver ring."""
    n = int(0.45 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.0004)
    mass = np.sin(2 * np.pi * np.cumsum(55.0 + 135.0 * np.exp(-t / 0.011)) / SR) * atk * np.exp(-t / 0.062)
    slam = _norm(_bp(wn, 680.0, 6800.0)) * atk * np.exp(-t / 0.012)
    t2 = np.maximum(0.0, t - 0.022)
    lock = (t >= 0.022) * (1.05 * _norm(_bp(wn, 1800.0, 8200.0)) * np.exp(-t2 / 0.008) +
                           0.72 * np.sin(2 * np.pi * 1720 * t2) * np.exp(-t2 / 0.038) +
                           0.52 * np.sin(2 * np.pi * 3080 * t2) * np.exp(-t2 / 0.024) +
                           0.35 * np.sin(2 * np.pi * 4680 * t2) * np.exp(-t2 / 0.014))
    ring = 0.65 * np.sin(2 * np.pi * 1140 * t) * np.exp(-t / 0.055) + 0.42 * np.sin(2 * np.pi * 2280 * t) * np.exp(-t / 0.036)
    mono = 1.15 * mass + 1.20 * slam + 1.05 * lock + ring
    st, snap = np.column_stack([mono + 0.22 * _delay(mono, 28.0), _delay(mono, 1.2) + 0.20 * _delay(mono, 35.0)]), _load_sample("pd_gunshot_a.wav")
    if snap is not None:
        m = min(int(0.032 * SR), len(snap))
        for c in range(2):
            st[:m, c] += _norm(_hp(snap[:m, c], 1300.0)) * np.exp(-t[:m] / 0.009) * 0.62
    return _soft_clip(_norm(st), 1.38)

def build_sfx_stem(out_wav: Path) -> Path:
    rng, ev_s = np.random.default_rng(202647), (lambda k: C.EV[k] / float(C.FPS))
    buf = _trench_ambient_bed(rng)
    _mix(buf, _ak_trigger_pull(rng), ev_s("trigger_pull"), gain=0.30, pan=-0.15)
    _mix(buf, _ak_trigger_break(rng), ev_s("trigger_break"), gain=0.60, pan=-0.12)
    _mix(buf, _ak47_rifle_crack(rng), ev_s("shot_fire"), gain=1.18)
    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        _mix(buf, _norm(np.column_stack([_lp(braam[:, 0], 135.0), _lp(braam[:, 1], 135.0)])), ev_s("shot_fire") + 0.008, gain=0.36)
    _mix(buf, _bore_bullet_rip(rng, max(0.50, ev_s("gas_port_hit") - ev_s("shot_fire") - 0.06)), ev_s("shot_fire") + 0.08, gain=0.40)
    _mix(buf, _gas_port_roar(rng, max(0.45, ev_s("piston_slam") - ev_s("gas_port_hit"))), ev_s("gas_port_hit"), gain=0.72)
    _mix(buf, _steel_piston_slam(rng), ev_s("piston_slam"), gain=0.96)
    _mix(buf, _bolt_unlock_twist(rng), ev_s("bolt_unlock"), gain=0.72, pan=-0.18)
    _mix(buf, _brass_casing_ping(rng), ev_s("casing_eject"), gain=0.72)
    _mix(buf, _wet_mud_and_gravel_burst(rng), ev_s("mud_burst") - 0.50, gain=0.92)
    _mix(buf, _spring_zip_and_feed(rng, max(0.30, ev_s("bolt_clack_shut") - ev_s("spring_snap"))), ev_s("spring_snap"), gain=0.72, pan=-0.10)
    _mix(buf, _bolt_unlock_twist(rng), ev_s("fresh_round_feed"), gain=0.48, pan=0.14)
    _mix(buf, _ak_bolt_clack_shut(rng), ev_s("bolt_clack_shut"), gain=1.10)

    buf = _soft_clip(buf, drive=1.18)
    peak = float(np.max(np.abs(buf)))
    if peak > 0.95:
        buf *= 0.95 / peak
        peak = 0.95
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(out_wav), SR, (np.clip(buf, -1.0, 1.0) * 32767.0).astype(np.int16))
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav

def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)

if __name__ == "__main__":
    generate_sfx()
