"""gen_sfx.py — Precision Gunsmith & Explosive 1,200 RPM (20 rds/s) Glock-Switch Foley (<= 310 lines)."""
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

import glockswitch_contract as C  # noqa: E402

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
    p = 0.74 * _lp(wn, 740.0, order=1) + 0.26 * _lp(wn, 3200.0, order=1)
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

def _resample_stereo(sig: np.ndarray, rate_mul: float) -> np.ndarray:
    n_in, n_out = len(sig), max(16, int(round(len(sig) / max(0.5, rate_mul))))
    idx, x_in = np.linspace(0.0, n_in - 1.0, n_out), np.arange(n_in, dtype=np.float64)
    return np.column_stack([np.interp(idx, x_in, sig[:, 0]), np.interp(idx, x_in, sig[:, 1])])

def _mix(buf: np.ndarray, sig: np.ndarray, t_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = int(round(t_s * SR))
    if i0 < 0:
        sig, i0 = sig[-i0:], 0
    n = min(len(sig), len(buf) - i0)
    if i0 >= len(buf) or n <= 0:
        return
    ang = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (np.pi / 4.0)
    if sig.ndim == 2:
        if abs(pan) > 1e-4:
            buf[i0 : i0 + n, 0] += sig[:n, 0] * (gain * float(np.cos(ang)) * 1.4142)
            buf[i0 : i0 + n, 1] += sig[:n, 1] * (gain * float(np.sin(ang)) * 1.4142)
        else:
            buf[i0 : i0 + n] += sig[:n] * gain
        return
    buf[i0 : i0 + n, 0] += sig[:n] * (gain * float(np.cos(ang)))
    buf[i0 : i0 + n, 1] += sig[:n] * (gain * float(np.sin(ang)))

def _machine_shop_room_tone(rng: np.random.Generator) -> np.ndarray:
    """Quiet CNC gunsmith bench room tone: subtle HVAC airflow + steel bench floor."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    air = _load_sample("cc0_howling_wind.wav")
    if air is not None and len(air) > SR:
        tiled = np.tile(air, (int(np.ceil(N_SAMPLES / len(air))) + 1, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 65.0, 280.0) * 0.0075
    t = np.arange(N_SAMPLES) / SR
    hum = (0.55 * np.sin(2 * np.pi * 60.0 * t) + 0.25 * np.sin(2 * np.pi * 120.0 * t)) * 0.0012
    for c in range(2):
        bed[:, c] += _bp(_pinkish(rng, N_SAMPLES), 180.0, 1400.0) * 0.0018 + hum
    return bed

def _safe_action_trigger_pull(rng: np.random.Generator) -> np.ndarray:
    n = int(0.15 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    glide = _norm(_bp(wn, 2000.0, 5800.0)) * (1.0 - np.exp(-t / 0.010)) * np.exp(-t / 0.10) * 0.42
    tb = np.maximum(0.0, t - 0.108)
    brk = (t >= 0.108) * (_norm(_bp(wn, 2600.0, 8400.0)) * np.exp(-tb / 0.0022) + 0.62 * np.sin(2 * np.pi * 3240 * tb) * np.exp(-tb / 0.0042))
    return _norm(glide + 0.95 * brk)

def _pistol_9mm_crack(
    rng: np.random.Generator, pd_bank: list[np.ndarray], sample_idx: int = 0,
    tail_s: float = 0.85, pitch_shift: float = 1.0, burst: bool = False,
) -> np.ndarray:
    """Crisp 9mm crack + 55 Hz chest punch + staggered real pd_gunshot_a/b/c.wav + gunsmith slapback."""
    n = int(round(tail_s * SR))
    t, pink, wn = np.arange(n) / SR, _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00026)
    n_wave = (1.0 - t / 0.0015) * atk * np.exp(-t / 0.0014)
    bore = (0.54 * np.sin(2 * np.pi * 1160 * pitch_shift * t) * np.exp(-t / 0.0042)
            + 0.46 * np.sin(2 * np.pi * 2420 * pitch_shift * t) * np.exp(-t / 0.0028)
            + 0.36 * np.sin(2 * np.pi * 4350 * pitch_shift * t) * np.exp(-t / 0.0018)) * atk
    imp_mid = _norm(_bp(pink, 680.0, 3500.0)) * atk * np.exp(-t / (0.0048 if burst else 0.0068))
    imp_hi = _norm(_bp(wn, 2800.0, 9200.0)) * atk * np.exp(-t / 0.0024)
    crack = _soft_clip(_norm(0.82 * n_wave + 0.46 * bore + 0.78 * imp_mid + 0.54 * imp_hi), 1.50)

    f_sub = (55.0 + 100.0 * np.exp(-t / (0.009 if burst else 0.014))) * (0.96 + 0.04 * pitch_shift)
    phi = 2.0 * np.pi * np.cumsum(f_sub) / SR
    sub_env = (1.0 - np.exp(-t / 0.00035)) * np.exp(-t / (0.024 if burst else 0.078))
    punch_55 = _norm(_hp((np.sin(phi) + 0.34 * np.sin(2.0 * phi) * np.exp(-t / 0.016)) * sub_env, 36.0))

    bark_tau = 0.018 if burst else 0.038
    bark = _soft_clip(_norm(0.82 * _norm(_bp(pink, 260.0, 1850.0, order=3)) * np.exp(-t / bark_tau)
                            + 0.50 * _norm(_bp(pink, 140.0, 560.0)) * np.exp(-t / (bark_tau * 1.4))), 1.32)
    dry = 1.24 * crack + (1.14 if burst else 1.04) * punch_55 + (0.82 if burst else 0.96) * bark
    if burst:
        r_src = _bp(dry, 260.0, 2400.0)
        st = np.column_stack([dry + 0.14 * _delay(r_src, 16.5), dry + 0.14 * _delay(r_src, 21.0)])
    else:
        r1, r2 = _bp(0.65 * bark + 0.35 * _lp(crack, 3000.0), 220.0, 2800.0), _bp(bark, 130.0, 1350.0)
        refl_l = 0.30 * _delay(r1, 17.5) + 0.19 * _delay(r2, 41.5) + 0.10 * _delay(r2, 76.0)
        refl_r = 0.28 * _delay(r1, 21.5) + 0.18 * _delay(r2, 48.0) + 0.09 * _delay(r2, 84.0)
        t_env = (1.0 - np.exp(-t / 0.015)) * np.exp(-t / 0.20)
        st = np.column_stack([dry + refl_l + _bp(_pinkish(rng, n), 120.0, 920.0) * t_env * 0.13,
                              dry + refl_r + _bp(_pinkish(rng, n), 120.0, 920.0) * t_env * 0.13])

    if pd_bank:
        s1 = _resample_stereo(pd_bank[sample_idx % len(pd_bank)], pitch_shift)
        s2 = _resample_stereo(pd_bank[(sample_idx + 1) % len(pd_bank)], pitch_shift * 1.03)
        for smp, g, tau_w in ((s1, 0.72 if burst else 0.64, 0.036 if burst else 0.19),
                              (s2, 0.32 if burst else 0.36, 0.026 if burst else 0.14)):
            m = min(n, len(smp))
            st[:m] += smp[:m] * np.exp(-t[:m] / tau_w)[:, None] * g
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.22)

def _steel_slide_cycle(rng: np.random.Generator, dur_s: float = 0.36, fast: bool = False) -> np.ndarray:
    """Nitride-steel Glock slide rail zip rearward + breech lock slam forward."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    rail = _norm(_bp(wn, 2200.0, 7800.0)) * (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (0.026 if fast else 0.11)) * 0.58
    t_st = 0.020 if fast else 0.095
    ts, tf = np.maximum(0.0, t - t_st), np.maximum(0.0, t - dur_s * 0.60)
    stop = (t >= t_st) * (_norm(_bp(wn, 1400.0, 6200.0)) * np.exp(-ts / 0.005)
                          + 0.56 * np.sin(2 * np.pi * 2040 * ts) * np.exp(-ts / 0.014)
                          + 0.44 * np.sin(2 * np.pi * 3560 * ts) * np.exp(-ts / 0.009))
    slam = (t >= dur_s * 0.60) * (0.74 * np.sin(2 * np.pi * np.cumsum(72.0 + 185.0 * np.exp(-tf / 0.007)) / SR) * np.exp(-tf / 0.020)
                                  + _norm(_bp(wn, 1600.0, 7400.0)) * np.exp(-tf / 0.0045)
                                  + 0.52 * np.sin(2 * np.pi * 2680 * tf) * np.exp(-tf / 0.013))
    return _soft_clip(_norm(0.62 * rail + 0.85 * stop + 0.94 * slam), 1.22)

def _disconnector_sear_click(rng: np.random.Generator) -> np.ndarray:
    """Crisp metallic disconnector drop + hardened-steel cruciform sear catch CLICK (f=142)."""
    n = int(0.14 * SR)
    t, wn, t2 = np.arange(n) / SR, rng.standard_normal(n), np.maximum(0.0, np.arange(n) / SR - 0.016)
    disc = _norm(_bp(wn, 3400.0, 11400.0)) * np.exp(-t / 0.0018)
    ping = 0.85 * np.sin(2 * np.pi * 3620 * t) * np.exp(-t / 0.013) + 0.72 * np.sin(2 * np.pi * 5840 * t) * np.exp(-t / 0.0085) + 0.48 * np.sin(2 * np.pi * 8460 * t) * np.exp(-t / 0.0045)
    catch = (t >= 0.016) * (_norm(_bp(wn, 2600.0, 9200.0)) * np.exp(-t2 / 0.0026) + 0.60 * np.sin(2 * np.pi * 2920 * t2) * np.exp(-t2 / 0.012) + 0.42 * np.sin(2 * np.pi * 4920 * t2) * np.exp(-t2 / 0.008))
    return _soft_clip(_norm(0.92 * disc + 0.82 * ping + 0.78 * catch), 1.24)

def _aluminum_dovetail_slide(rng: np.random.Generator) -> np.ndarray:
    """CNC anodized 7075 aluminum Glock switch sliding flush onto steel slide backplate (f=248..325)."""
    n = int(1.30 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    env = (1.0 - np.exp(-t / 0.04)) * np.clip((1.18 - t) / 0.06, 0.0, 1.0)
    glide = (_norm(_bp(wn, 2800.0, 8800.0)) * (0.62 + 0.38 * np.sin(2 * np.pi * 44 * t)) * 0.44 + 0.16 * np.sin(2 * np.pi * 3140 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 19 * t))) * env
    ts = np.maximum(0.0, t - 1.15)
    seat = (t >= 1.15) * (0.88 * np.sin(2 * np.pi * np.cumsum(92.0 + 210.0 * np.exp(-ts / 0.006)) / SR) * np.exp(-ts / 0.022)
                          + _norm(_bp(wn, 2200.0, 9600.0)) * np.exp(-ts / 0.0032) + 0.70 * np.sin(2 * np.pi * 2880 * ts) * np.exp(-ts / 0.014) + 0.52 * np.sin(2 * np.pi * 4680 * ts) * np.exp(-ts / 0.009))
    return _soft_clip(_norm(0.85 * glide + 1.18 * seat), 1.24)

def _glock_switch_snap_lock(rng: np.random.Generator) -> np.ndarray:
    """Authoritative machined aluminum Glock switch SNAP-LOCK + internal steel trip arm drop (f=360)."""
    n = int(0.36 * SR)
    t, wn, t2 = np.arange(n) / SR, rng.standard_normal(n), np.maximum(0.0, np.arange(n) / SR - 0.092)
    body = np.sin(2 * np.pi * np.cumsum(62.0 + 145.0 * np.exp(-t / 0.0055)) / SR) * np.exp(-t / 0.024)
    snap = _norm(_bp(wn, 3000.0, 12600.0)) * np.exp(-t / 0.0022)
    alu = 0.90 * np.sin(2 * np.pi * 2880 * t) * np.exp(-t / 0.016) + 0.78 * np.sin(2 * np.pi * 4620 * t) * np.exp(-t / 0.011) + 0.56 * np.sin(2 * np.pi * 7180 * t) * np.exp(-t / 0.006)
    arm = (t >= 0.092) * (0.58 * np.sin(2 * np.pi * np.cumsum(98.0 + 150.0 * np.exp(-t2 / 0.005)) / SR) * np.exp(-t2 / 0.016)
                          + _norm(_bp(wn, 2600.0, 10800.0)) * np.exp(-t2 / 0.0030) + 0.76 * np.sin(2 * np.pi * 3260 * t2) * np.exp(-t2 / 0.016) + 0.54 * np.sin(2 * np.pi * 5420 * t2) * np.exp(-t2 / 0.010))
    return _soft_clip(_norm(0.86 * body + 1.12 * snap + 0.94 * alu + 0.88 * arm), 1.30)

def _slowmo_slide_slam_sear_trip(rng: np.random.Generator) -> np.ndarray:
    """Sharp slow-mo hardened-steel slide slam into battery + metallic steel sear-trip CLICK (f=636)."""
    n = int(0.24 * SR)
    t, wn, tc = np.arange(n) / SR, rng.standard_normal(n), np.maximum(0.0, np.arange(n) / SR - 0.038)
    slam_thump = np.sin(2 * np.pi * np.cumsum(56.0 + 160.0 * np.exp(-t / 0.007)) / SR) * np.exp(-t / 0.028)
    slam_steel = _norm(_bp(wn, 1400.0, 7400.0)) * np.exp(-t / 0.0055) + 0.64 * np.sin(2 * np.pi * 1840 * t) * np.exp(-t / 0.022) + 0.48 * np.sin(2 * np.pi * 3120 * t) * np.exp(-t / 0.014)
    trip = (t >= 0.038) * (_norm(_bp(wn, 3100.0, 12200.0)) * np.exp(-tc / 0.0022) + 0.92 * np.sin(2 * np.pi * 3180 * tc) * np.exp(-tc / 0.015) + 0.78 * np.sin(2 * np.pi * 5480 * tc) * np.exp(-tc / 0.009) + 0.52 * np.sin(2 * np.pi * 8420 * tc) * np.exp(-tc / 0.005))
    return _soft_clip(_norm(0.92 * slam_thump + 0.86 * slam_steel + 1.15 * trip), 1.28)

def _brass_casing_bench_bounce(
    rng: np.random.Generator, pitch_mul: float = 1.0,
    pan_start: float = -0.35, pan_end: float = 0.65, shower_mode: bool = False,
) -> np.ndarray:
    """Spinning 9mm brass casing ping + crisp tumbling bounces hitting a steel workbench."""
    dur = 0.46 if shower_mode else 0.72
    n = int(round(dur * SR))
    t, f0, wn = np.arange(n) / SR, 4620.0 * pitch_mul, rng.standard_normal(n)
    wob, spin = 1.0 + 0.016 * np.sin(2 * np.pi * 15.0 * t), 0.66 + 0.34 * np.sin(2 * np.pi * 15.0 * t + 0.35)
    eject = (np.sin(2 * np.pi * np.cumsum(f0 * wob) / SR) * np.exp(-t / (0.065 if shower_mode else 0.13))
             + 0.72 * np.sin(2 * np.pi * np.cumsum(f0 * 1.61 * wob) / SR) * np.exp(-t / (0.045 if shower_mode else 0.088))
             + 0.44 * np.sin(2 * np.pi * np.cumsum(f0 * 2.29 * wob) / SR) * np.exp(-t / (0.030 if shower_mode else 0.055))) * spin
    bounces = np.zeros(n, dtype=np.float64)
    hits = ((0.04, 1.00, 1.04), (0.13, 0.78, 0.98), (0.21, 0.54, 1.07), (0.29, 0.34, 0.94)) if shower_mode else ((0.26, 0.74, 1.04), (0.42, 0.48, 0.98), (0.54, 0.28, 1.03))
    for dt, gb, fm in hits:
        tb, m = np.maximum(0.0, t - dt), (t >= dt).astype(np.float64)
        steel_tap = _norm(_bp(wn, 5800.0, 13800.0)) * np.exp(-tb / 0.0018) * 0.65
        brass_ring = np.sin(2 * np.pi * f0 * fm * tb) * np.exp(-tb / 0.055) + 0.65 * np.sin(2 * np.pi * f0 * fm * 1.63 * tb) * np.exp(-tb / 0.034) + 0.40 * np.sin(2 * np.pi * f0 * fm * 2.34 * tb) * np.exp(-tb / 0.022)
        bounces += m * gb * (steel_tap + brass_ring)
    mono = _norm((0.44 if shower_mode else 0.78) * eject + bounces)
    ang = (np.clip(pan_start + (pan_end - pan_start) * ((t / dur) ** 0.85), -1.0, 1.0) + 1.0) * (np.pi / 4.0)
    return np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])


def _mix_full_auto_1200rpm_burst(
    buf: np.ndarray, rng: np.random.Generator, pd_bank: list[np.ndarray], braam: np.ndarray | None,
) -> None:
    """EXPLOSIVE 1,200 RPM (20 rds/s, 50ms spacing) full-auto Glock burst (12.40–15.60s) + stereo brass shower."""
    t_start, t_end, dt = 12.40, 15.60, 0.050  # Exact 1,200 RPM = 20.00 rounds/sec
    n_rounds = int(round((t_end - t_start) / dt)) + 1
    ev_bursts = tuple(C.EV[k] / float(C.FPS) for k in ("burst_1", "burst_2", "burst_3", "burst_4"))
    if braam is not None:
        _mix(buf, braam, t_start - 0.01, gain=0.22)
        _mix(buf, braam, ev_bursts[0], gain=0.14)

    burst_shots = [
        _pistol_9mm_crack(rng, pd_bank, sample_idx=i % max(1, len(pd_bank)), tail_s=0.16, pitch_shift=0.94 + 0.026 * i, burst=True)
        for i in range(6)
    ]
    slide_clacks = [_steel_slide_cycle(rng, dur_s=0.048, fast=True) for _ in range(3)]
    tail_shot = _pistol_9mm_crack(rng, pd_bank, sample_idx=2, tail_s=0.40, pitch_shift=0.97, burst=False)

    for k in range(n_rounds):
        jitter = 0.0 if k in (0, n_rounds - 1) else float(rng.uniform(-0.0014, 0.0014))
        t_shot = t_start + k * dt + jitter
        near_ev = any(abs(t_shot - tb) <= 0.030 for tb in ev_bursts)
        g_shot = (0.72 if near_ev else 0.60) * (0.94 + 0.06 * (k % 3 == 0))
        if k == n_rounds - 1:
            _mix(buf, tail_shot, t_shot, gain=0.80, pan=0.0)
        else:
            _mix(buf, burst_shots[(k + int(rng.integers(0, 2))) % len(burst_shots)], t_shot, gain=g_shot, pan=float(rng.uniform(-0.14, 0.14)))
            _mix(buf, slide_clacks[k % len(slide_clacks)], t_shot + 0.022, gain=0.24, pan=-0.08)

        # Frantic wide-stereo shower of tumbling brass casings hitting the steel workbench
        t_cas = t_shot + float(rng.uniform(0.22, 0.28))
        if t_cas < C.DURATION_S - 0.14:
            side = -1.0 if (k % 2 == 0) else 1.0
            p0 = float(np.clip(side * rng.uniform(0.18, 0.58), -0.92, 0.92))
            p1 = float(np.clip(p0 + side * rng.uniform(0.18, 0.40), -0.95, 0.95))
            casing = _brass_casing_bench_bounce(rng, pitch_mul=float(rng.uniform(0.84, 1.22)), pan_start=p0, pan_end=p1, shower_mode=True)
            _mix(buf, casing, t_cas, gain=float(rng.uniform(0.32, 0.46)))

    for dt_end, p0, p1, pm in ((15.58, -0.45, -0.88, 0.92), (15.66, 0.40, 0.86, 1.12), (15.74, -0.25, 0.55, 1.02)):
        _mix(buf, _brass_casing_bench_bounce(rng, pitch_mul=pm, pan_start=p0, pan_end=p1, shower_mode=True), dt_end, gain=0.38)


def build_sfx_stem(out_wav: Path) -> Path:
    rng = np.random.default_rng(202610)
    buf = _machine_shop_room_tone(rng)
    ev_s = lambda k: C.EV[k] / float(C.FPS)
    pd_bank = [s for name in ("pd_gunshot_a.wav", "pd_gunshot_b.wav", "pd_gunshot_c.wav") if (s := _load_sample(name)) is not None]
    braam = _load_sample("cc0_sub_braam.wav")

    # Beat 1: Crisp single semi-auto 9mm crack + steel slide cycle + brass ping + metallic disconnector click
    _mix(buf, _safe_action_trigger_pull(rng), 16.0 / C.FPS, gain=0.30, pan=-0.10)
    _mix(buf, _pistol_9mm_crack(rng, pd_bank, sample_idx=0, tail_s=0.90, pitch_shift=1.00, burst=False), ev_s("semi_shot_fire"), gain=0.96)
    _mix(buf, _steel_slide_cycle(rng, dur_s=0.42, fast=False), ev_s("semi_slide_back"), gain=0.58, pan=-0.06)
    _mix(buf, _brass_casing_bench_bounce(rng, pitch_mul=1.00, pan_start=-0.30, pan_end=0.48), 54.0 / C.FPS, gain=0.48)
    _mix(buf, _disconnector_sear_click(rng), ev_s("semi_sear_catch"), gain=0.86, pan=-0.04)

    # Beat 2: CNC anodized aluminum dovetail slide -> authoritative Glock switch SNAP-LOCK onto slide backplate
    _mix(buf, _aluminum_dovetail_slide(rng), 248.0 / C.FPS, gain=0.60, pan=-0.08)
    _mix(buf, _glock_switch_snap_lock(rng), ev_s("switch_click_on"), gain=0.96, pan=0.0)
    if braam is not None:
        _mix(buf, braam, ev_s("switch_click_on") + 0.008, gain=0.18)

    # Beat 3: Auto shot 1 -> slow-mo slide cycle -> sharp slow-mo slide slam + steel sear-trip click -> auto shot 2
    _mix(buf, _safe_action_trigger_pull(rng), 482.0 / C.FPS, gain=0.26, pan=-0.08)
    _mix(buf, _pistol_9mm_crack(rng, pd_bank, sample_idx=1, tail_s=0.82, pitch_shift=1.02, burst=False), ev_s("auto_shot_1"), gain=0.92)
    _mix(buf, _steel_slide_cycle(rng, dur_s=0.40, fast=False), ev_s("auto_slide_cycle_1"), gain=0.58, pan=-0.05)
    _mix(buf, _brass_casing_bench_bounce(rng, pitch_mul=1.05, pan_start=-0.25, pan_end=0.55), 528.0 / C.FPS, gain=0.46)
    _mix(buf, _slowmo_slide_slam_sear_trip(rng), ev_s("auto_sear_trip") - 0.038, gain=0.94, pan=0.02)
    _mix(buf, _pistol_9mm_crack(rng, pd_bank, sample_idx=2, tail_s=0.72, pitch_shift=0.98, burst=False), 640.0 / C.FPS, gain=0.88)
    _mix(buf, _steel_slide_cycle(rng, dur_s=0.28, fast=True), 652.0 / C.FPS, gain=0.50, pan=-0.04)
    _mix(buf, _brass_casing_bench_bounce(rng, pitch_mul=0.95, pan_start=-0.20, pan_end=0.60), 662.0 / C.FPS, gain=0.46)

    # Beat 4: EXPLOSIVE 1,200 RPM (20 rds/s) FULL-AUTO GLOCK BURST (12.40–15.60s) + stereo brass shower
    _mix_full_auto_1200rpm_burst(buf, rng, pd_bank, braam)

    buf = _soft_clip(buf, drive=1.12)
    peak = float(np.max(np.abs(buf)))
    if peak > 0.94:
        buf *= 0.94 / peak
        peak = 0.94
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(out_wav), SR, (np.clip(buf, -1.0, 1.0) * 32767.0).astype(np.int16))
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, {len(pd_bank)} PD gunshots, 1200 RPM burst, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
