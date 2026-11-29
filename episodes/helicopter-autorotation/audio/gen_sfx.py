"""
gen_sfx.py — Cinema-Grade Physical Acoustic Foley & Helicopter Sound Designer (V3 Pro)
for Episode #5: "Why a Helicopter With a Dead Engine DOESN'T Fall Like a Rock" (30.0 s @ 60 fps).

V3 Cinema Foley Overhaul (48 kHz Stereo PCM_16, ZERO hollow synth beeps / ZERO harsh raw white noise):
  1. Real Asymmetric BVI Helicopter Rotor Pressure Impulses (`WHOP-WHOP-WHOP`) + Stereo Doppler Blade Whip
     with real-time Exterior -> Muffled Cockpit (`<= 380 Hz`) acoustic low-pass morph during Beats 1B & 5A!
  2. 5-Layer Physical Turbine Compressor-Stall Explosion (`t=0.30s`): Double compressor-stall surge
     (`CHUG-CHUG`), 26-130 Hz chest shockwave, modal steel shrapnel pings, brown-noise fireball roar,
     and dying twin-shaft turbine spool-down whine!
  3. Authentic Airbus H145 Master Warning two-tone gong + piezo Low-RPM horn with 3-tap metallic cockpit reverb!
  4. Doppler Camera Fly-Through Whooshes (`1.60s` windshield, `3.98s` roof X-ray, `21.48s` cockpit, `24.18s` flare)!
  5. Hyper-Tactile ASMR Hardened-Steel 12-Sprag Ratchet + Seized-Gear Mechanical Lock Clunk (`5.75s -> 6.75s`)!
  6. Organic Upward Airflow Wind Rush + Delicate Papery Botanical Maple Seed Flutter (`10.0..21.3s`)!
  7. 0.40s Pre-Flare Acoustic Vacuum (`23.97..24.37s`) -> Subwoofer-Rattling 30-ft Flare Bite -> Pneumatic
     Steel-Skid Rooftop Touchdown + Dust Scatter + Coasting Freewheel Blade Fade (`28.08..30.00s`)!
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy import signal

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import heli_contract as C  # noqa: E402

TIMELINE_PATH = EPISODE_ROOT / "config" / "timeline.json"
SFX_STEM_PATH = AUDIO_DIR / "output" / "sfx_stem.wav"

SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)
TOTAL_SAMPLES = int(round(DURATION_S * SR))


def _pan_stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    pan = float(np.clip(pan, -1.0, 1.0))
    ang = (pan + 1.0) * (math.pi / 4.0)
    return np.stack([mono * math.cos(ang), mono * math.sin(ang)], axis=-1).astype(np.float64)


def _add(bus: np.ndarray, ev: np.ndarray, t0: float, pan: float = 0.0) -> None:
    st = _pan_stereo(ev, pan) if ev.ndim == 1 else ev.astype(np.float64)
    i0 = int(round(t0 * SR))
    if i0 >= len(bus) or i0 + len(st) <= 0:
        return
    s0 = max(0, -i0)
    d0 = max(0, i0)
    n = min(len(st) - s0, len(bus) - d0)
    if n > 0:
        bus[d0 : d0 + n] += st[s0 : s0 + n]


def _butter(x: np.ndarray, btype: str, cutoff: float | tuple[float, float], order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    wn: Any = [float(np.clip(c / nyq, 1e-4, 0.995)) for c in cutoff] if isinstance(cutoff, tuple) else float(np.clip(cutoff / nyq, 1e-4, 0.995))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def _brown_noise(rng: np.random.Generator, n: int) -> np.ndarray:
    """Rich 1/f^2 cinema brown noise (warm explosions, air rush, jet rumble — zero harsh hiss!)."""
    w = rng.standard_normal(n)
    b = _butter(w, "low", 260.0, order=1)
    b = _butter(b, "high", 26.0, order=2)
    return b / max(1e-6, float(np.std(b)))


def _pink_noise(rng: np.random.Generator, n: int) -> np.ndarray:
    """Smooth 1/f wind & airflow noise."""
    w = rng.standard_normal(n)
    p = _butter(w, "low", 1800.0, order=1) * 0.65 + _butter(w, "band", (180.0, 950.0), order=2) * 0.55
    return p / max(1e-6, float(np.std(p)))


def _metallic_cockpit_reverb(mono: np.ndarray) -> np.ndarray:
    """3-tap short metallic aluminum-cabin early reflections (6ms, 13ms, 22ms) for real cockpit acoustics!"""
    out = mono.copy()
    for ms, g in ((6.2, 0.34), (13.4, 0.22), (22.1, 0.14)):
        d = int(round(ms * 0.001 * SR))
        if d < len(out):
            out[d:] += mono[:-d] * g
    return out


def _modal_metal_ping(n: int, freqs_hz: tuple[float, ...], decays: tuple[float, ...], amp: float = 1.0) -> np.ndarray:
    """Physical damped inharmonic modal metal resonator (steel sprags, shrapnel, latches, skids)."""
    t = np.arange(n, dtype=np.float64) / SR
    y = np.zeros(n, dtype=np.float64)
    for k, (f0, dec) in enumerate(zip(freqs_hz, decays)):
        wt = 1.0 / (1.0 + 0.35 * k)
        y += wt * np.sin(2.0 * np.pi * f0 * t) * np.exp(-dec * t)
    att = np.minimum(1.0, t / 0.0012)
    return y * att * amp


def _doppler_whoosh(rng: np.random.Generator, dur: float, pan0: float, pan1: float, gain: float = 0.55) -> np.ndarray:
    """Cinematic stereo Doppler camera fly-through air whoosh (windshield / X-ray / cockpit transitions!)."""
    n = int(round(dur * SR))
    t = np.linspace(0.0, dur, n, dtype=np.float64)
    env = np.sin(np.pi * (t / dur)) ** 1.7
    lo_air = _butter(_brown_noise(rng, n), "band", (75.0, 420.0), order=2)
    hi_air = _butter(_pink_noise(rng, n), "band", (420.0, 1950.0), order=2) * (0.4 + 0.6 * np.sin(np.pi * t / dur))
    # Subtle Doppler tonal sweep down as camera passes glass/hull
    f_sw = 340.0 * (0.42 ** (t / dur))
    tone = np.sin(2.0 * np.pi * np.cumsum(f_sw) / SR) * 0.18
    mono = (lo_air * 0.65 + hi_air * 0.42 + tone) * env * gain
    pan_v = np.linspace(pan0, pan1, n)
    ang = (np.clip(pan_v, -1.0, 1.0) + 1.0) * (math.pi / 4.0)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=-1)


def _build_bvi_rotor_bed(rng: np.random.Generator) -> np.ndarray:
    """
    Continuous Asymmetric BVI Helicopter Rotor Impulse Bed (`WHOP-WHOP-WHOP`) across 0..30s:
      - Generates real individual blade-pass pressure impulses (`4 blades`, `16..20 Hz` slowing to `4 Hz` on coast).
      - Automatically morphs into warm muffled cabin acoustics (`<= 380 Hz`) during interior cockpit windows
        (`1.90..4.15s` and `21.50..24.18s`) and drops cleanly during the 0.40s pre-flare vacuum (`23.97..24.37s`)!
    """
    ext_l = np.zeros(TOTAL_SAMPLES, dtype=np.float64)
    ext_r = np.zeros(TOTAL_SAMPLES, dtype=np.float64)

    # Pre-synthesize one sharp BVI pressure impulse kernel (68 ms): low punch + air whip!
    k_n = int(0.068 * SR)
    kt = np.arange(k_n, dtype=np.float64) / SR
    thump_k = np.sin(2.0 * np.pi * (68.0 * np.exp(-16.0 * kt) + 34.0) * kt) * np.minimum(1.0, kt / 0.005) * np.exp(-42.0 * kt)
    whip_noise = _butter(_pink_noise(rng, k_n), "band", (220.0, 1350.0), order=2) * np.minimum(1.0, kt / 0.008) * np.exp(-52.0 * kt)

    t_cur = 0.02
    blade_idx = 0
    while t_cur < DURATION_S - 0.08:
        # Blade pass rate (Hz) tracks rotor RPM across the entire 30s story!
        if t_cur < 2.0:
            bpf = 17.5
            amp = 0.42
        elif t_cur < 9.5:
            bpf = 16.2
            amp = 0.28
        elif t_cur < 16.0:
            bpf = 18.8  # Autorotation windmill speed surge!
            amp = 0.46
        elif t_cur < 21.5:
            bpf = 17.6
            amp = 0.36
        elif t_cur < 24.37:
            bpf = 17.2
            amp = 0.32
        elif t_cur < 26.5:
            bpf = 18.4  # Heavy high-pitch 30-ft flare blade bite!
            amp = 0.62
        elif t_cur < 28.08:
            bpf = 14.5 - 3.5 * ((t_cur - 26.5) / 1.58)
            amp = 0.48
        else:
            # Smooth coasting rotor freewheel fade after touchdown (`28.08..30.0s`)
            u_c = (t_cur - 28.08) / 1.92
            bpf = max(3.6, 11.0 * math.exp(-1.15 * u_c))
            amp = 0.40 * (1.0 - 0.72 * u_c)

        i0 = int(round(t_cur * SR))
        n = min(k_n, TOTAL_SAMPLES - i0)
        if n > 0:
            # Subtle stereo blade-sweep Doppler alternation per blade pass
            pan = 0.28 * math.sin(blade_idx * 1.15)
            ang = (pan + 1.0) * (math.pi / 4.0)
            whip_mod = 0.45 if t_cur > 24.37 else 0.30
            imp = (thump_k[:n] * 0.85 + whip_noise[:n] * whip_mod) * amp
            ext_l[i0 : i0 + n] += imp * math.cos(ang)
            ext_r[i0 : i0 + n] += imp * math.sin(ang)
        t_cur += 1.0 / bpf
        blade_idx += 1

    # Add warm continuous twin-turbine exterior air rumble (fades out once engine dies @ t=1.6s!)
    t_arr = np.linspace(0.0, DURATION_S, TOTAL_SAMPLES, dtype=np.float64)
    turb_bed = _butter(_brown_noise(rng, TOTAL_SAMPLES), "band", (45.0, 260.0), order=2)
    turb_env = np.where(t_arr < 0.30, 0.22, np.where(t_arr < 2.2, 0.22 * np.exp(-2.2 * (t_arr - 0.30)), 0.04))
    ext = np.stack([ext_l + turb_bed * turb_env, ext_r + turb_bed * turb_env], axis=-1)

    # Interior-cockpit acoustic low-pass morph (`1.90..4.15s` Beat 1B & `21.50..24.18s` Beat 5A!)
    muffled = _butter(ext, "low", 360.0, order=3) * 0.62
    in_cab = np.zeros(TOTAL_SAMPLES, dtype=np.float64)
    for w0, w1 in ((1.88, 4.12), (21.50, 24.18)):
        a, b = int(w0 * SR), int(w1 * SR)
        r = int(0.14 * SR)
        in_cab[a:b] = 1.0
        if b - a > 2 * r:
            in_cab[a : a + r] = np.linspace(0.0, 1.0, r)
            in_cab[b - r : b] = np.linspace(1.0, 0.0, r)

    bed = ext * (1.0 - in_cab)[:, None] + muffled * in_cab[:, None]
    return bed


def _build_5layer_turbine_explosion(rng: np.random.Generator) -> np.ndarray:
    """
    5-Layer Physical Compressor-Stall Explosion (`t=0.20..2.10s`, peak detonation at `t=0.30s`):
      1. Double compressor-stall surge coughs (`CHUG-CHUG`) just before main rupture
      2. Massive sub-bass pressure shockwave (`130 Hz -> 26 Hz` + warm tube saturation)
      3. Inharmonic sheared titanium turbine blade shrapnel pings
      4. Billowing brown-noise fireball roar (sweeping warm low-pass)
      5. Dying twin-shaft turbine whine (`4100 Hz -> 190 Hz`)
    """
    dur = 2.05
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    out = np.zeros((n, 2), dtype=np.float64)

    # Layer 1: Pre-detonation compressor-stall coughs at local t=0.02s & t=0.065s (detonation at local t=0.10s!)
    for c_t, c_g in ((0.015, 0.55), (0.058, 0.72)):
        cn = int(0.055 * SR)
        ct = np.arange(cn, dtype=np.float64) / SR
        cough = (np.sin(2.0 * np.pi * (95.0 * np.exp(-22.0 * ct) + 42.0) * ct) * 0.7 + _butter(_brown_noise(rng, cn), "band", (80.0, 460.0), order=2) * 0.5) * np.exp(-42.0 * ct) * c_g
        _add(out, cough, c_t, pan=0.15)

    # Layer 2: Main Sub-Bass Pressure Shockwave (local t = 0.10s == global t = 0.30s!)
    bn = int(1.35 * SR)
    bt = np.arange(bn, dtype=np.float64) / SR
    f_sub = 135.0 * np.exp(-14.0 * bt) + 28.0
    sub = np.tanh(np.sin(2.0 * np.pi * np.cumsum(f_sub) / SR) * 1.8) * np.minimum(1.0, bt / 0.004) * np.exp(-3.4 * bt)
    _add(out, sub * 1.15, 0.10, pan=0.0)

    # Layer 3: Sheared Turbine Blade Metallic Fracture & Shrapnel Pings
    shrap1 = _modal_metal_ping(int(0.55 * SR), (1840.0, 2710.0, 4120.0, 5880.0), (14.0, 18.0, 24.0, 32.0), amp=0.52)
    shrap2 = _modal_metal_ping(int(0.45 * SR), (1220.0, 2380.0, 3690.0), (11.0, 16.0, 22.0), amp=0.40)
    _add(out, shrap1, 0.102, pan=0.28)
    _add(out, shrap2, 0.145, pan=-0.22)

    # Layer 4: Billowing Brown-Noise Fireball Roar (layered warm low + crackling mid flame)
    fn = int(1.55 * SR)
    ft = np.arange(fn, dtype=np.float64) / SR
    fire_lo = _butter(_brown_noise(rng, fn), "band", (55.0, 380.0), order=2) * np.minimum(1.0, ft / 0.015) * np.exp(-2.1 * ft)
    fire_mid = _butter(_pink_noise(rng, fn), "band", (320.0, 1600.0), order=2) * np.minimum(1.0, ft / 0.010) * np.exp(-3.6 * ft)
    _add(out, np.stack([fire_lo * 0.95 + fire_mid * 0.42, fire_lo * 0.92 + fire_mid * 0.48], axis=-1), 0.10)

    # Layer 5: Dying Twin-Shaft Turbine Spool-Down Whine (`4100 Hz -> 185 Hz`)
    wn = int(1.85 * SR)
    wt = np.arange(wn, dtype=np.float64) / SR
    f_w = 3950.0 * np.exp(-1.75 * wt) + 175.0
    ph = 2.0 * np.pi * np.cumsum(f_w) / SR
    whine = (np.sin(ph) * 0.55 + np.sin(0.5 * ph) * 0.45) * np.minimum(1.0, wt / 0.03) * np.exp(-1.45 * wt) * 0.34
    _add(out, whine, 0.11, pan=0.18)

    return out


def _build_h145_cockpit_alarms() -> np.ndarray:
    """Authentic Airbus H145 Master Warning 2-Tone Gong + Piezo Low-RPM Horn with 3-Tap Cabin Reflections!"""
    dur = 1.95
    n = int(round(dur * SR))
    mono = np.zeros(n, dtype=np.float64)

    # 1. Master Warning Attention Gong (`784 Hz -> 587 Hz` clean harmonic chime @ local 0.0s & 0.85s)
    for gt0 in (0.0, 0.85):
        for step_i, freq in enumerate((784.0, 587.3)):
            gn = int(0.16 * SR)
            gt = np.arange(gn, dtype=np.float64) / SR
            gong = (np.sin(2.0 * np.pi * freq * gt) + 0.32 * np.sin(4.0 * np.pi * freq * gt)) * np.minimum(1.0, gt / 0.004) * np.exp(-12.5 * gt) * 0.48
            i0 = int(round((gt0 + step_i * 0.13) * SR))
            if i0 + gn <= n:
                mono[i0 : i0 + gn] += gong

    # 2. Urgent Piezo `LOW ROTOR RPM` Pulsing Horn (soft-clipped 1620 Hz + 810 Hz sub-harmonic!)
    for p_i in range(5):
        pt0 = 0.24 + p_i * 0.24
        pn = int(0.115 * SR)
        pt = np.arange(pn, dtype=np.float64) / SR
        horn = np.tanh((np.sin(2.0 * np.pi * 1620.0 * pt) + 0.45 * np.sin(2.0 * np.pi * 810.0 * pt)) * 1.45)
        env = np.minimum(1.0, pt / 0.004) * np.minimum(1.0, (0.115 - pt) / 0.008)
        i0 = int(round(pt0 * SR))
        if i0 + pn <= n:
            mono[i0 : i0 + pn] += horn * env * 0.30

    return _metallic_cockpit_reverb(mono)


def _build_sprag_ratchet_asmr(rng: np.random.Generator) -> np.ndarray:
    """Hyper-Tactile ASMR Hardened-Steel 12-Sprag Bicycle-Style Freewheeling Clutch Ratchet (`6.75..9.30s`)!"""
    dur = 2.55
    n = int(round(dur * SR))
    out = np.zeros((n, 2), dtype=np.float64)
    # 38 ultra-crisp hardened-steel cam pawl clicks accelerating into smooth metallic glide!
    t_c = 0.0
    idx = 0
    while t_c < dur - 0.04:
        rate = 11.0 + 14.0 * min(1.0, t_c / 1.45)
        cn = int(0.024 * SR)
        pitch_j = 1.0 + 0.04 * math.sin(idx * 2.3)
        click = _modal_metal_ping(
            cn,
            (3150.0 * pitch_j, 5420.0 * pitch_j, 7880.0 * pitch_j, 10600.0 * pitch_j),
            (180.0, 220.0, 260.0, 310.0),
            amp=0.58 * (1.0 - 0.35 * (t_c / dur)),
        )
        # Subtle micro-transient snap
        click[:120] += rng.standard_normal(120) * np.exp(-np.arange(120) / 28.0) * 0.16
        pan = 0.18 * math.sin(idx * 0.85)
        _add(out, click, t_c, pan=pan)
        t_c += 1.0 / rate
        idx += 1
    return out


def _build_flare_and_touchdown(bus: np.ndarray, rng: np.random.Generator) -> None:
    """Massive Post-Vacuum 30-Foot Flare Bite (`24.37s`), Downwash Cushion (`25.37s`) & Steel-Skid Touchdown (`28.08s`)!"""
    # 1. Massive Aerodynamic 30-Foot Flare Blade-Bite (`t=24.37s`): chest-rattling air bite + rising blade chop!
    fn = int(1.45 * SR)
    ft = np.arange(fn, dtype=np.float64) / SR
    bite_sub = np.tanh(np.sin(2.0 * np.pi * np.cumsum(105.0 * np.exp(-9.0 * ft) + 32.0) / SR) * 1.65) * np.minimum(1.0, ft / 0.006) * np.exp(-2.8 * ft)
    bite_air = _butter(_brown_noise(rng, fn), "band", (90.0, 680.0), order=2) * (0.55 + 0.45 * np.sin(2.0 * np.pi * 18.5 * ft)) * np.exp(-1.9 * ft)
    _add(bus, bite_sub * 1.10 + bite_air * 0.65, 24.3667, pan=0.0)

    # 2. Compressed Rooftop Ground-Effect Air Cushion Boom (`t=25.37s`)
    cn = int(1.60 * SR)
    ct = np.arange(cn, dtype=np.float64) / SR
    cush = _butter(_brown_noise(rng, cn), "band", (42.0, 240.0), order=2) * np.sin(np.pi * ct / 1.60) ** 1.3 * 0.72
    _add(bus, cush, 25.3667, pan=0.0)

    # 3. Pneumatic Tubular-Steel Skid-on-Concrete Rooftop Touchdown (`t=28.0833s`) + Rooftop Dust Scatter!
    tn = int(0.85 * SR)
    tt = np.arange(tn, dtype=np.float64) / SR
    skid_sub = np.sin(2.0 * np.pi * np.cumsum(72.0 * np.exp(-18.0 * tt) + 34.0) / SR) * np.minimum(1.0, tt / 0.004) * np.exp(-7.5 * tt)
    skid_ring = _modal_metal_ping(int(0.42 * SR), (285.0, 620.0, 1180.0), (14.0, 22.0, 32.0), amp=0.42)
    gravel = _butter(_pink_noise(rng, tn), "band", (420.0, 3200.0), order=2) * np.minimum(1.0, tt / 0.025) * np.exp(-3.4 * tt) * 0.34
    _add(bus, skid_sub * 0.98 + gravel, 28.0833, pan=0.0)
    _add(bus, skid_ring, 28.085, pan=-0.12)
    # Secondary aft skid settle click 75 ms later for authentic 2-point landing feel!
    _add(bus, skid_sub[: int(0.35 * SR)] * 0.55, 28.160, pan=0.14)


def main() -> None:
    _ = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    rng = np.random.default_rng(20265)
    bus = _build_bvi_rotor_bed(rng)

    # 1. Beat 1A: 5-Layer Physical Turbine Compressor-Stall Explosion (local t=0.10 == global t=0.30s!)
    _add(bus, _build_5layer_turbine_explosion(rng), 0.20)

    # 2. Seamless Camera Fly-Through Doppler Whooshes (windshield -> roof X-ray -> Beat 5A -> Beat 5B flare!)
    _add(bus, _doppler_whoosh(rng, 0.58, -0.35, 0.35, gain=0.62), 1.56)   # Exterior -> through windshield!
    _add(bus, _doppler_whoosh(rng, 0.72, 0.25, -0.25, gain=0.58), 3.92)   # Cockpit -> up through roof X-ray!
    _add(bus, _doppler_whoosh(rng, 0.42, -0.20, 0.20, gain=0.45), 21.38)  # Beat 4 -> Beat 5A cockpit!
    _add(bus, _doppler_whoosh(rng, 0.36, 0.30, -0.30, gain=0.55), 24.16)  # Beat 5A -> Beat 5B exterior flare!

    # 3. Beat 1B: Authentic Airbus H145 Master Warning Gong + Piezo Low-RPM Horn (`t=2.03s`) & Collective Slam (`t=2.53s`)
    _add(bus, _build_h145_cockpit_alarms(), 2.0333, pan=-0.12)
    slam_n = int(0.45 * SR)
    st = np.arange(slam_n, dtype=np.float64) / SR
    slam = (
        np.sin(2.0 * np.pi * (120.0 * np.exp(-26.0 * st) + 46.0) * st) * np.exp(-16.0 * st) * 0.92
        + _modal_metal_ping(slam_n, (480.0, 1280.0, 2640.0), (26.0, 38.0, 52.0), amp=0.55)
    )
    _add(bus, _metallic_cockpit_reverb(slam), 2.5333, pan=0.24)

    # 4. Beat 2: X-Ray Scan Harmonic Pulse (`t=4.42s`), Heavy Seized-Gear Lock Clunk (`t=5.75s`) & ASMR 12-Sprag Ratchet (`t=6.75s`)!
    xn = int(0.85 * SR)
    xt = np.arange(xn, dtype=np.float64) / SR
    xf = 220.0 * (2.6 ** (xt / 0.85))
    xray = np.sin(2.0 * np.pi * np.cumsum(xf) / SR) * np.sin(np.pi * xt / 0.85) ** 1.4 * 0.28
    _add(bus, xray, 4.4167, pan=0.0)

    # Heavy seized-gear lock clunk (`t=5.75s`): low anvil impact + grinding metal arrest
    kn = int(0.55 * SR)
    kt = np.arange(kn, dtype=np.float64) / SR
    seize = (
        np.sin(2.0 * np.pi * (110.0 * np.exp(-24.0 * kt) + 38.0) * kt) * np.exp(-12.0 * kt) * 0.95
        + _modal_metal_ping(kn, (380.0, 940.0, 1980.0, 3420.0), (14.0, 20.0, 28.0, 40.0), amp=0.68)
    )
    _add(bus, seize, 5.75, pan=-0.16)
    _add(bus, _build_sprag_ratchet_asmr(rng), 6.75)

    # 5. Beat 3: Organic Upward Airflow Wind Rush (`10.0..15.8s`) & Flywheel Kinetic Harmonic Surge (`14.33s`)
    an = int(5.60 * SR)
    at = np.arange(an, dtype=np.float64) / SR
    air_rush = _butter(_pink_noise(rng, an), "band", (140.0, 1150.0), order=2) * np.sin(np.pi * at / 5.60) ** 0.85 * 0.42
    _add(bus, air_rush, 10.00, pan=0.0)

    fn3 = int(1.65 * SR)
    ft3 = np.arange(fn3, dtype=np.float64) / SR
    fly_f = 110.0 * (2.2 ** (ft3 / 1.65))
    fly_h = (np.sin(2.0 * np.pi * np.cumsum(fly_f) / SR) + 0.35 * np.sin(4.0 * np.pi * np.cumsum(fly_f) / SR)) * np.sin(np.pi * ft3 / 1.65) * 0.26
    _add(bus, fly_h, 14.3333, pan=0.0)

    # 6. Beat 4: Delicate Papery Botanical Maple Seed Flutter (Left) vs Helicopter Vortex Pulse (Right)
    mn = int(4.40 * SR)
    mt = np.arange(mn, dtype=np.float64) / SR
    flutter_mod = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(2.0 * np.pi * 13.5 * mt)) ** 2.0
    maple_f = _butter(_pink_noise(rng, mn), "band", (480.0, 2800.0), order=2) * flutter_mod * np.sin(np.pi * mt / 4.40) * 0.36
    _add(bus, maple_f, 16.5833, pan=-0.38)

    # 7. Beat 5A: Crisp Metallic Collective Lever Ratchet Pull UP (`t=22.42s`)
    pn = int(0.85 * SR)
    for k in range(7):
        click = _modal_metal_ping(int(0.032 * SR), (2100.0 + k * 140.0, 4200.0 + k * 210.0), (130.0, 190.0), amp=0.48)
        _add(bus, _metallic_cockpit_reverb(click), 22.4167 + k * 0.085, pan=0.22)
    pt = np.arange(pn, dtype=np.float64) / SR
    servo = _butter(_brown_noise(rng, pn), "band", (120.0, 520.0), order=2) * np.sin(np.pi * pt / 0.85) * 0.35
    _add(bus, servo, 22.4167, pan=0.20)

    # 8. Dramatic 0.40s Pre-Flare Acoustic Vacuum (`23.97..24.37s`) BEFORE Massive 30-Foot Flare!
    v_a, v_b, v_c, v_d = int(23.95 * SR), int(24.00 * SR), int(24.34 * SR), int(24.37 * SR)
    vac = np.ones(TOTAL_SAMPLES, dtype=np.float64)
    vac[v_a:v_b] = np.linspace(1.0, 0.08, v_b - v_a)
    vac[v_b:v_c] = 0.08
    vac[v_c:v_d] = np.linspace(0.08, 1.0, v_d - v_c)
    bus *= vac[:, None]

    # 9. Beat 5B / Beat 6: Massive Post-Vacuum Flare Bite + Ground-Effect Cushion + Skid Touchdown!
    _build_flare_and_touchdown(bus, rng)

    # Clean cinema mastering on SFX bus (high-pass 26 Hz + warm tanh ceiling + micro fades)
    bus = _butter(bus, "high", 26.0, order=2)
    bus = np.tanh(bus * 0.92).astype(np.float32)
    peak = float(np.max(np.abs(bus)))
    if peak > 0.88:
        bus *= 0.88 / peak

    fi, fo = int(0.015 * SR), int(0.28 * SR)
    bus[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    bus[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]

    SFX_STEM_PATH.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(SFX_STEM_PATH), bus, SR, subtype="PCM_16")
    print(f"[SFX] Generated V3 Cinema Foley {SFX_STEM_PATH.name} ({SR} Hz 2ch, peak={float(np.max(np.abs(bus))):.3f})")


if __name__ == "__main__":
    main()
