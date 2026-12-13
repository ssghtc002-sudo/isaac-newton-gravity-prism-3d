"""gen_sfx.py — Ultra-Crisp Swiss-Watch Steel Clockwork & .357 Magnum Canyon Cannon SFX (<= 345 lines)."""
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
import revolver_contract as C  # noqa: E402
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

def _modal_steel(t: np.ndarray, modes: tuple[tuple[float, float, float], ...], rng: np.random.Generator) -> np.ndarray:
    """Physical-modeling inharmonic quenched-steel resonator bank: (freq_hz, decay_s, amp)."""
    out = np.zeros_like(t)
    for f_hz, tau_s, amp in modes:
        ph = float(rng.uniform(0.0, 2.0 * np.pi))
        out += amp * np.sin(2.0 * np.pi * f_hz * t + ph) * np.exp(-t / tau_s)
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

def _desert_canyon_bed(rng: np.random.Generator) -> np.ndarray:
    """Dry sun-baked desert quarry canyon wind bed (CC0 wind loop + subtle sandstone air)."""
    bed = np.zeros((N_SAMPLES, 2), dtype=np.float64)
    wind = _load_sample("cc0_howling_wind.wav")
    if wind is not None and len(wind) > SR:
        tiled = np.tile(wind, (int(np.ceil(N_SAMPLES / len(wind))) + 1, 1))[:N_SAMPLES]
        for c in range(2):
            bed[:, c] += _bp(tiled[:, c], 95.0, 920.0) * 0.015
    for c in range(2):
        bed[:, c] += _bp(_pinkish(rng, N_SAMPLES), 160.0, 1150.0) * 0.0022
        bed[:, c] += _bp(_pinkish(rng, N_SAMPLES), 2400.0, 5800.0) * 0.0010
    return bed

def _trigger_tension_creak(rng: np.random.Generator) -> np.ndarray:
    """Heavy machined-steel double-action trigger tension creak & coiled mainspring draw (f=180)."""
    n = int(1.22 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    env = (1.0 - np.exp(-t / 0.022)) * np.exp(-t / 0.62)
    grains = np.zeros(n, dtype=np.float64)
    for k in range(36):
        dt = 0.015 + (k / 36.0) ** 1.15 * 0.98 + float(rng.uniform(-0.005, 0.005))
        ts = np.maximum(0.0, t - max(0.0, dt))
        mask = (t >= dt).astype(np.float64)
        f_g = 2400.0 + float(rng.uniform(0.0, 2600.0))
        grains += mask * (0.65 * np.sin(2.0 * np.pi * f_g * ts) * np.exp(-ts / 0.0032) + 0.45 * wn * np.exp(-ts / 0.0016))
    creak_hi = _norm(_bp(grains, 2100.0, 6800.0)) * env * 0.72
    creak_body = _norm(_bp(grains, 620.0, 1950.0)) * env * 0.56
    spring_f = 340.0 + 260.0 * (t / 1.22) + 28.0 * np.sin(2.0 * np.pi * 19.0 * t)
    spring = (0.55 * np.sin(2.0 * np.pi * np.cumsum(spring_f) / SR) + 0.30 * np.sin(4.0 * np.pi * np.cumsum(spring_f) / SR)) * env * 0.22
    atk0 = 1.0 - np.exp(-t / 0.00025)
    tick0 = _norm(_bp(wn, 2600.0, 8800.0)) * atk0 * np.exp(-t / 0.0032) + _modal_steel(t, ((2880.0, 0.010, 0.55), (4960.0, 0.006, 0.42)), rng) * atk0
    return _soft_clip(_norm(creak_hi + creak_body + spring + 0.85 * _norm(tick0)), 1.22)

def _stop_bolt_drop_click(rng: np.random.Generator) -> np.ndarray:
    """Hardened steel cylinder-stop bolt snapping clear of bottom notch (f=250)."""
    n = int(0.16 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00022)
    snap = _norm(_bp(wn, 2600.0, 9200.0)) * atk * np.exp(-t / 0.0026)
    steel = _modal_steel(t, ((1480.0, 0.022, 0.45), (2790.0, 0.015, 0.75), (4420.0, 0.010, 0.62), (6180.0, 0.006, 0.40)), rng) * atk
    t2 = np.maximum(0.0, t - 0.014)
    tuck = (t >= 0.014) * (np.sin(2.0 * np.pi * 210.0 * t2) * np.exp(-t2 / 0.014) * 0.52 + _norm(_bp(wn, 1400.0, 4800.0)) * np.exp(-t2 / 0.0035) * 0.46)
    return _soft_clip(_norm(0.92 * snap + 0.78 * _norm(steel) + tuck), 1.24)

def _pawl_star_engage(rng: np.random.Generator) -> np.ndarray:
    """Rising hardened-steel hand/pawl biting the 6-tooth star ratchet gear (f=285)."""
    n = int(0.18 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00020)
    bite = _norm(_bp(wn, 3000.0, 10200.0)) * atk * np.exp(-t / 0.0024)
    tooth = _modal_steel(t, ((1840.0, 0.026, 0.48), (3360.0, 0.018, 0.80), (5680.0, 0.011, 0.64), (7920.0, 0.006, 0.35)), rng) * atk
    t2 = np.maximum(0.0, t - 0.008)
    spring_tick = (t >= 0.008) * (_norm(_bp(wn, 3400.0, 9000.0)) * np.exp(-t2 / 0.0020) * 0.48)
    return _soft_clip(_norm(0.95 * bite + 0.82 * _norm(tooth) + spring_tick), 1.25)

def _cylinder_ratchet_spin(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Swiss-watch multi-tooth steel cylinder ratchet spin: crisp TICK-TICK-TICK-TICK-TICK-CLACK!"""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / max(dur_s, 1e-6)
    vel = 6.0 * u * (1.0 - u)  # Exact S-curve velocity profile of cylinder_angle_deg(f)
    glide = _norm(_bp(wn, 1450.0, 5600.0)) * (0.18 + 0.82 * vel) * 0.24
    mass_whir = _norm(_bp(_pinkish(rng, n), 240.0, 760.0)) * vel * 0.16
    ticks = np.zeros(n, dtype=np.float64)
    tooth_fracs = (0.03, 0.21, 0.39, 0.57, 0.75, 0.94)
    for k, frac in enumerate(tooth_fracs):
        dt = frac * dur_s
        ts = np.maximum(0.0, t - dt)
        m = (t >= dt).astype(np.float64)
        is_clack = k == len(tooth_fracs) - 1
        atk = 1.0 - np.exp(-ts / (0.00018 if is_clack else 0.00024))
        w_loc = rng.standard_normal(n)
        shift = 1.0 + k * 0.055
        tr = _norm(_bp(w_loc, 2700.0, 9800.0)) * atk * np.exp(-ts / (0.0040 if is_clack else 0.0024))
        body = _modal_steel(
            ts,
            ((1240.0 * shift, 0.024 if is_clack else 0.014, 0.52),
             (2420.0 * shift, 0.018 if is_clack else 0.011, 0.80),
             (3980.0 * shift, 0.012 if is_clack else 0.007, 0.68),
             (5740.0 * shift, 0.007 if is_clack else 0.004, 0.44)),
            rng,
        ) * atk
        tb = np.maximum(0.0, ts - 0.0038)
        bounce = (ts >= 0.0038) * (_norm(_bp(w_loc, 3200.0, 9200.0)) * np.exp(-tb / 0.0018) * 0.42)
        thump = (np.sin(2.0 * np.pi * np.cumsum(145.0 * np.exp(-ts / 0.018) + 65.0) / SR) * np.exp(-ts / 0.026) * 0.65) if is_clack else 0.0
        gain_k = 1.28 if is_clack else (0.82 + 0.07 * k)
        ticks += m * gain_k * (0.96 * tr + 0.78 * _norm(body) + bounce + thump)
    env = (1.0 - np.exp(-t / 0.010)) * np.clip((dur_s - t) / 0.020, 0.0, 1.0)
    mono = _soft_clip(_norm((glide + mass_whir + 1.15 * _norm(ticks)) * env), 1.26)
    pan = -0.32 + 0.40 * u
    ang = (pan + 1.0) * (np.pi / 4.0)
    st = np.column_stack([mono * np.cos(ang), mono * np.sin(ang)])
    return st + 0.12 * np.column_stack([_delay(st[:, 1], 8.5), _delay(st[:, 0], 11.5)])

def _stop_leadin_scrape(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Authentic steel cylinder-stop riding the milled lead-in ramp into the locking notch (f=475..555)."""
    n = int(round(dur_s * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    u = t / max(dur_s, 1e-6)
    env = (1.0 - np.exp(-t / 0.04)) * (0.35 + 0.65 * (u ** 1.4)) * np.clip((dur_s - t) / 0.018, 0.0, 1.0)
    scrape = _norm(_bp(wn, 2200.0, 7200.0)) * (0.75 + 0.25 * np.sin(2.0 * np.pi * 54.0 * t))
    ring = _norm(_bp(wn, 950.0, 2400.0)) * 0.45
    return _norm((scrape + ring) * env)

def _bolt_snap_lock_moneyshot(rng: np.random.Generator) -> np.ndarray:
    """Authoritative razor-sharp steel cylinder-stop lock SNAP (2.5-6 kHz transient + solid steel body resonance)."""
    n = int(0.56 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00018)
    snap_core = _norm(_bp(wn, 2500.0, 6200.0, order=3)) * atk * np.exp(-t / 0.0046)
    snap_air = _norm(_bp(wn, 6200.0, 11200.0, order=2)) * atk * np.exp(-t / 0.0024)
    snap_mid = _norm(_bp(wn, 900.0, 2600.0, order=2)) * atk * np.exp(-t / 0.0095)
    steel_body = _modal_steel(
        t,
        ((245.0, 0.036, 0.64), (785.0, 0.048, 0.56), (1490.0, 0.056, 0.78),
         (2640.0, 0.042, 0.88), (3980.0, 0.028, 0.72), (5520.0, 0.017, 0.48)),
        rng,
    ) * atk
    thud = np.sin(2.0 * np.pi * np.cumsum(48.0 + 110.0 * np.exp(-t / 0.009)) / SR) * atk * np.exp(-t / 0.044)
    t2 = np.maximum(0.0, t - 0.0105)
    seat = (t >= 0.0105) * (
        _norm(_bp(wn, 2700.0, 7800.0)) * np.exp(-t2 / 0.0032) * 0.74
        + _modal_steel(t2, ((3220.0, 0.016, 0.54), (4890.0, 0.010, 0.40)), rng)
    )
    dry = _soft_clip(
        _norm(1.22 * snap_core + 0.62 * snap_air + 0.78 * snap_mid + 0.92 * _norm(steel_body) + 0.86 * thud + seat),
        1.32,
    )
    l_ch = dry + 0.18 * _delay(_bp(dry, 400.0, 5200.0), 6.5) + 0.13 * _delay(_lp(dry, 2600.0), 15.5)
    r_ch = dry + 0.18 * _delay(_bp(dry, 400.0, 5200.0), 9.2) + 0.13 * _delay(_lp(dry, 2600.0), 20.0)
    return _soft_clip(_norm(np.column_stack([l_ch, r_ch])), 1.18)

def _hammer_fall_clack(rng: np.random.Generator, fall_s: float) -> np.ndarray:
    """Heavy double-action sear release SNAP + accelerating spur-hammer mainspring whip (f=685..756)."""
    n = int(round(max(0.25, fall_s) * SR))
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00022)
    sear_snap = _norm(_bp(wn, 2600.0, 8800.0)) * atk * np.exp(-t / 0.0030)
    sear_ring = _modal_steel(t, ((2240.0, 0.018, 0.68), (3860.0, 0.012, 0.72), (5720.0, 0.007, 0.45)), rng) * atk
    u = t / max(fall_s, 1e-6)
    whip_env = (u ** 1.8) * np.clip((fall_s - t) / 0.012, 0.0, 1.0)
    whip = _norm(_bp(wn, 580.0, 3200.0)) * whip_env * 0.48
    uncoil = np.sin(2.0 * np.pi * np.cumsum(380.0 + 480.0 * (u ** 2)) / SR) * whip_env * 0.16
    return _soft_clip(_norm(0.95 * sear_snap + 0.76 * _norm(sear_ring) + whip + uncoil), 1.24)

def _primer_anvil_clack(rng: np.random.Generator) -> np.ndarray:
    """Violent heavy hammer fall CLACK onto transfer-bar anvil + sharp brass primer ignition pop (f=756)."""
    n = int(0.32 * SR)
    t, wn = np.arange(n) / SR, rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00018)
    clack_hi = _norm(_bp(wn, 2200.0, 8800.0, order=3)) * atk * np.exp(-t / 0.0040)
    anvil = _modal_steel(
        t,
        ((1680.0, 0.032, 0.68), (2940.0, 0.024, 0.85), (4620.0, 0.015, 0.64), (6740.0, 0.008, 0.36)),
        rng,
    ) * atk
    frame_shock = np.sin(2.0 * np.pi * np.cumsum(62.0 + 148.0 * np.exp(-t / 0.007)) / SR) * atk * np.exp(-t / 0.032)
    tp = np.maximum(0.0, t - 0.006)
    pop = (t >= 0.006) * (
        _norm(_bp(wn, 1300.0, 7800.0)) * np.exp(-tp / 0.0068) * 1.02
        + np.sin(2.0 * np.pi * 2450.0 * tp) * np.exp(-tp / 0.012) * 0.42
    )
    dry = _soft_clip(_norm(1.12 * clack_hi + 0.88 * _norm(anvil) + 0.82 * frame_shock + pop), 1.32)
    return np.column_stack([dry + 0.14 * _delay(dry, 7.5), dry + 0.14 * _delay(dry, 10.5)])

def _cylinder_gap_jet(rng: np.random.Generator) -> np.ndarray:
    """Blistering 35,000 PSI 0.15 mm cylinder-gap radial plasma/gas jet crack-hiss (f=782)."""
    n = int(0.78 * SR)
    t, p1, p2 = np.arange(n) / SR, _pinkish(rng, n), _pinkish(rng, n)
    atk = 1.0 - np.exp(-t / 0.00035)
    crack = _norm(_bp(rng.standard_normal(n), 3000.0, 10800.0)) * atk * np.exp(-t / 0.011)
    jet_hi = _norm(_bp(p1, 2300.0, 8600.0)) * (1.0 - np.exp(-t / 0.0035)) * np.exp(-t / 0.145)
    jet_mid = _norm(_bp(p2, 820.0, 3100.0)) * (1.0 - np.exp(-t / 0.008)) * np.exp(-t / 0.22)
    cone_ring = _modal_steel(t, ((2180.0, 0.025, 0.34), (4120.0, 0.014, 0.24)), rng) * atk
    l_ch = _soft_clip(_norm(1.05 * crack + 0.82 * jet_hi + 0.64 * jet_mid + cone_ring), 1.28)
    r_ch = _soft_clip(_norm(1.05 * crack + 0.70 * jet_hi + 0.76 * jet_mid + 0.9 * cone_ring), 1.28)
    return np.column_stack([l_ch, r_ch])

def _magnum_357_canyon_cannon(rng: np.random.Generator) -> np.ndarray:
    """Deafening .357 Magnum hand-cannon CRACK + 50 Hz chest punch + real PD gunshots + desert canyon thunder echo."""
    n = int(1.96 * SR)
    t = np.arange(n) / SR
    pink, wn = _pinkish(rng, n), rng.standard_normal(n)
    atk = 1.0 - np.exp(-t / 0.00022)
    n_wave = (1.0 - t / 0.0020) * atk * np.exp(-t / 0.0018)
    bore = _modal_steel(t, ((840.0, 0.0075, 0.56), (1790.0, 0.0046, 0.48), (3240.0, 0.0026, 0.36)), rng) * atk
    crack_hi = _norm(_bp(wn, 2000.0, 9600.0, order=3)) * atk * np.exp(-t / 0.011)
    crack_mid = _norm(_bp(pink, 480.0, 3200.0, order=2)) * atk * np.exp(-t / 0.022)
    layer_crack = _soft_clip(_norm(0.88 * n_wave + 0.56 * _norm(bore) + 1.04 * crack_hi + 0.92 * crack_mid), 1.48)
    phi = 2.0 * np.pi * np.cumsum(48.0 + 127.0 * np.exp(-t / 0.017)) / SR
    sub_env = (1.0 - np.exp(-t / 0.0003)) * np.exp(-t / 0.165)
    punch_50 = np.sin(2.0 * np.pi * 50.0 * t) * (1.0 - np.exp(-t / 0.0015)) * np.exp(-t / 0.135)
    sub_sig = (np.sin(phi) + 0.58 * punch_50 + 0.42 * np.sin(2.0 * phi) * np.exp(-t / 0.042) + 0.18 * np.sin(3.0 * phi) * np.exp(-t / 0.022)) * sub_env
    layer_sub = _norm(_hp(sub_sig, 28.0))
    bark = _soft_clip(
        _norm(0.84 * _norm(_bp(pink, 170.0, 1450.0, order=3)) * np.exp(-t / 0.060)
              + 0.62 * _norm(_bp(pink, 95.0, 440.0)) * np.exp(-t / 0.105)),
        1.36,
    )
    dry_mono = 1.32 * layer_crack + 1.28 * layer_sub + 1.14 * bark
    st = np.column_stack([dry_mono, dry_mono])
    for name, g, d_ms in (("pd_gunshot_a.wav", 0.98, 0.0), ("pd_gunshot_b.wav", 0.72, 3.2)):
        smp = _load_sample(name)
        if smp is not None:
            m = min(n, len(smp))
            aligned = np.column_stack([_delay(smp[:m, 0], d_ms), _delay(smp[:m, 1], d_ms * 1.4)])
            st[:m] += aligned * g
    echo_src = _norm(0.64 * bark + 0.36 * _lp(st[:, 0], 2900.0))
    b1, b2, b3, b4 = _bp(echo_src, 160.0, 2600.0), _bp(echo_src, 120.0, 1500.0), _bp(echo_src, 85.0, 860.0), _bp(echo_src, 65.0, 460.0)
    refl_l = (0.46 * _delay(b1, 48.0) + 0.36 * _delay(b2, 118.0) + 0.28 * _delay(b2, 225.0)
              + 0.22 * _delay(b3, 375.0) + 0.16 * _delay(b4, 580.0) + 0.11 * _delay(b4, 840.0))
    refl_r = (0.44 * _delay(b1, 62.0) + 0.34 * _delay(b2, 142.0) + 0.26 * _delay(b2, 265.0)
              + 0.21 * _delay(b3, 432.0) + 0.15 * _delay(b4, 655.0) + 0.10 * _delay(b4, 935.0))
    tail_env = (1.0 - np.exp(-t / 0.032)) * np.exp(-t / 0.56) * np.clip((1.96 - t) / 0.04, 0.0, 1.0)
    tail_l = _bp(_pinkish(rng, n), 70.0, 680.0) * tail_env * 0.34
    tail_r = _bp(_pinkish(rng, n), 70.0, 680.0) * tail_env * 0.34
    st[:, 0] += refl_l + tail_l
    st[:, 1] += refl_r + tail_r
    return _soft_clip(st / (float(np.max(np.abs(st))) + 1e-9), 1.24)

def build_sfx_stem(out_wav: Path) -> Path:
    rng = np.random.default_rng(2026357)
    buf = _desert_canyon_bed(rng)
    ev_s = lambda k: C.EV[k] / float(C.FPS)
    _mix(buf, _trigger_tension_creak(rng), ev_s("trigger_start"), gain=0.60, pan=-0.10)
    _mix(buf, _stop_bolt_drop_click(rng), ev_s("stop_drop"), gain=0.78, pan=-0.06)
    _mix(buf, _pawl_star_engage(rng), ev_s("hand_engage"), gain=0.84, pan=-0.14)
    rot_dur = max(0.50, ev_s("cyl_rotate_end") - ev_s("cyl_rotate_start"))
    _mix(buf, _cylinder_ratchet_spin(rng, dur_s=rot_dur), ev_s("cyl_rotate_start"), gain=0.90)
    leadin_dur = max(0.20, ev_s("bolt_snap_lock") - ev_s("cyl_rotate_end"))
    _mix(buf, _stop_leadin_scrape(rng, dur_s=leadin_dur), ev_s("cyl_rotate_end"), gain=0.34, pan=0.05)
    _mix(buf, _bolt_snap_lock_moneyshot(rng), ev_s("bolt_snap_lock"), gain=1.06)
    fall_dur = max(0.20, ev_s("primer_strike") - ev_s("hammer_release"))
    _mix(buf, _hammer_fall_clack(rng, fall_s=fall_dur), ev_s("hammer_release"), gain=0.84, pan=-0.14)
    _mix(buf, _primer_anvil_clack(rng), ev_s("primer_strike"), gain=0.98, pan=-0.08)
    _mix(buf, _cylinder_gap_jet(rng), ev_s("gap_flash"), gain=0.86)
    _mix(buf, _magnum_357_canyon_cannon(rng), ev_s("muzzle_exit"), gain=1.10)
    import gen_sfx_impact as SIMP  # noqa: E402
    _mix(buf, SIMP.comedic_head_bonk_ricochet(rng), ev_s("head_impact"), gain=1.08)
    _mix(buf, SIMP.cap_glasses_pop_whizz(rng), ev_s("cap_launch"), gain=0.72)
    _mix(buf, SIMP.ragdoll_collapse_thud(rng), ev_s("ragdoll_thud"), gain=0.96)
    braam = _load_sample("cc0_sub_braam.wav")
    if braam is not None:
        braam_lo = np.column_stack([_lp(braam[:, 0], 115.0), _lp(braam[:, 1], 115.0)])
        _mix(buf, braam_lo, ev_s("bolt_snap_lock"), gain=0.16)
        _mix(buf, braam_lo, ev_s("muzzle_exit"), gain=0.28)
    fade_n = int(0.015 * SR)
    buf[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]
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
