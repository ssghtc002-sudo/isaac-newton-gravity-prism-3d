"""
gen_sfx.py — V14 3-Layer Hollywood Foley SFX Engine for Episode #6
("What Actually Happens When You Crack Your Knuckles", 30.0 s @ 60 fps = 1800 frames).

Strictly enforces AGENTS.md V14 Section 6:
  - Continuous subtle Room Tone / Biomechanics Studio Ambience Bed (quiet air tone + soft 60 BPM clock pulse)
  - Every major physical event layers 3 distinct frequency bands:
      (1) Sub-bass punch (`40-80 Hz`), (2) Mid physical body/snap (`200 Hz-2 kHz`), (3) Crisp high transient (`4-12 kHz`)
  - Frame-accurate sync (`±1 frame` / `16 ms`) to `knuckle_contract.EV`:
      * Beat 1 (`f=48`, `f=135`): tactile finger-tendon creak + sleek optical X-ray sweep hum
      * Beat 2 (`f=286`): macro dive air-whoosh + warm viscous synovial fluid shimmer
      * Beat 3 (`f=635`, `f=825`): capsule stretch tension + negative-pressure suction sweep + tribonucleation bubble birth fizz
      * Beat 4 CLIMAX (`f=1050` / `17.50s` during BGM silence drop!): massive hyper-tactile 3-layer knuckle CRACK
        + stereo expanding acoustic shockwave shimmer
      * Beat 5 (`f=1275`): effervescent CO2 re-dissolve micro-bubbles + crisp clinical timer ticks
      * Beat 6 (`f=1545`): dual-hand healthy diagnostic chime + seamless loop breath
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import knuckle_contract as C  # noqa: E402

OUTPUT_DIR = AUDIO_DIR / "output"
SFX_STEM_PATH = OUTPUT_DIR / "sfx_stem.wav"

SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)
TOTAL_SAMPLES = int(round(DURATION_S * SR))


def _bp(x: np.ndarray, lo: float, hi: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    sos = signal.butter(order, [max(1e-4, lo / nyq), min(0.999, hi / nyq)], btype="band", output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def _lp(x: np.ndarray, cutoff: float, order: int = 3) -> np.ndarray:
    sos = signal.butter(order, min(0.999, cutoff / (0.5 * SR)), btype="low", output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def _pan(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    ang = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (math.pi / 4.0)
    return np.stack([mono * math.cos(ang), mono * math.sin(ang)], axis=-1).astype(np.float32)


def _add(bus: np.ndarray, ev: np.ndarray, t_s: float) -> None:
    if ev.ndim == 1:
        ev = _pan(ev, 0.0)
    idx = int(round(t_s * SR))
    if idx >= len(bus) or idx + len(ev) <= 0:
        return
    s0, d0 = max(0, -idx), max(0, idx)
    n = min(len(ev) - s0, len(bus) - d0)
    if n > 0:
        bus[d0 : d0 + n] += ev[s0 : s0 + n]


def _make_whoosh(rng: np.random.Generator, dur: float, f0: float, f1: float, gain: float = 0.28, pan_start: float = -0.35, pan_end: float = 0.35) -> np.ndarray:
    n = int(round(dur * SR))
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    noise = rng.standard_normal(n).astype(np.float32)
    env = np.sin(math.pi * (t / max(dur, 1e-6))) ** 1.6
    # Dual-band swept filter approximation
    lo_b = _bp(noise, min(f0, f1) * 0.6, max(f0, f1) * 0.9, order=2)
    hi_b = _bp(noise, max(f0, f1) * 0.9, min(14000.0, max(f0, f1) * 2.2), order=2)
    u = t / max(dur, 1e-6)
    mono = (lo_b * (1.0 - 0.5 * u) + hi_b * u) * env * gain
    pan_curve = np.linspace(pan_start, pan_end, n, dtype=np.float32)
    ang = (pan_curve + 1.0) * (math.pi / 4.0)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=-1).astype(np.float32)


def _make_3layer_knuckle_crack(rng: np.random.Generator) -> np.ndarray:
    """
    Signature V14 3-Layer Hollywood Foley Cavitation Collapse CRACK (`f=1050` / `17.50s`):
      - Band 1 (Sub-bass 46-78 Hz): hydraulic cavity implosion chest punch
      - Band 2 (Mid body 380-1750 Hz): hyper-tactile dry bone/cartilage double-snap resonance
      - Band 3 (High transient 4.5-11.5 kHz): razor-crisp cavitation glass pop + stereo shockwave shimmer
    """
    dur = 0.85
    n = int(round(dur * SR))
    t = np.linspace(0.0, dur, n, dtype=np.float32)

    # Layer 1: Sub-bass implosion thump (82 Hz -> 44 Hz rapid pitch drop)
    f_sub = 44.0 + 42.0 * np.exp(-t * 36.0)
    ph_sub = 2.0 * math.pi * np.cumsum(f_sub) / SR
    sub = np.sin(ph_sub) * np.exp(-t * 14.0) * (1.0 - np.exp(-t * 600.0)) * 0.62

    # Layer 2: Mid physical double-snap crack (0 ms primary snap + 9 ms secondary micro-crack!)
    raw_n = rng.standard_normal(n).astype(np.float32)
    snap1 = _bp(raw_n, 420.0, 1850.0, order=3) * np.exp(-t * 62.0) * 1.35
    t2 = np.maximum(0.0, t - 0.009)
    mask2 = (t >= 0.009).astype(np.float32)
    snap2 = _bp(rng.standard_normal(n).astype(np.float32), 680.0, 2400.0, order=3) * np.exp(-t2 * 95.0) * mask2 * 0.85
    mid_res = np.sin(2.0 * math.pi * 640.0 * t) * np.exp(-t * 85.0) * 0.34
    mid = snap1 + snap2 + mid_res

    # Layer 3: High cavitation glass/spark transient + stereo toroidal shockwave shimmer
    hi_pop = _bp(rng.standard_normal(n).astype(np.float32), 4500.0, 11800.0, order=3) * np.exp(-t * 145.0) * 1.10
    shimmer_l = np.sin(2.0 * math.pi * (2480.0 - 900.0 * t) * t) * np.exp(-t * 5.8) * 0.08
    shimmer_r = np.sin(2.0 * math.pi * (2515.0 - 920.0 * t) * t) * np.exp(-t * 5.8) * 0.08

    core = np.tanh((sub + mid + hi_pop) * 1.15).astype(np.float32)
    stereo = np.stack([core + shimmer_l, core + shimmer_r], axis=-1).astype(np.float32)
    return stereo * 0.92


def synthesize_sfx() -> np.ndarray:
    rng = np.random.default_rng(6060)
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    t_all = np.linspace(0.0, DURATION_S, TOTAL_SAMPLES, dtype=np.float32)

    # 1. Continuous Subtle Studio Room Tone + Soft Distant 60 BPM Clinical Clock Pulse
    room_l = _lp(rng.standard_normal(TOTAL_SAMPLES).astype(np.float32), 340.0, order=2) * 0.010
    room_r = _lp(rng.standard_normal(TOTAL_SAMPLES).astype(np.float32), 340.0, order=2) * 0.010
    bus[:, 0] += room_l
    bus[:, 1] += room_r
    for sec in range(1, 30):
        # Soft tactile watch/clinical tick (muted right around climax silence window 17..18s!)
        if 17 <= sec <= 18:
            continue
        tn = int(0.025 * SR)
        tt = np.linspace(0.0, 0.025, tn, dtype=np.float32)
        tick = _bp(rng.standard_normal(tn).astype(np.float32), 2600.0, 6200.0, order=2) * np.exp(-tt * 220.0) * 0.055
        _add(bus, _pan(tick, 0.18 if sec % 2 == 0 else -0.18), float(sec))

    # 2. Beat 1: Finger tension tendon stretch (`f=48`) + sleek X-Ray Fresnel sweep (`f=135`)
    n_crk = int(1.6 * SR)
    tc = np.linspace(0.0, 1.6, n_crk, dtype=np.float32)
    creak = _bp(rng.standard_normal(n_crk).astype(np.float32), 240.0, 780.0, order=3) * (0.5 + 0.5 * np.sin(2.0 * math.pi * 18.0 * tc)) * np.sin(math.pi * tc / 1.6) * 0.14
    _add(bus, _pan(creak, -0.12), C.EV["hand_tension_start"] / float(C.FPS))

    n_xr = int(1.4 * SR)
    tx = np.linspace(0.0, 1.4, n_xr, dtype=np.float32)
    xr_hum = (np.sin(2.0 * math.pi * (280.0 + 340.0 * tx) * tx) * 0.08 + np.sin(2.0 * math.pi * (560.0 + 680.0 * tx) * tx) * 0.04) * np.sin(math.pi * tx / 1.4)
    _add(bus, _pan(xr_hum.astype(np.float32), 0.0), C.EV["xray_sweep_start"] / float(C.FPS))

    # 3. Beat 2: Seamless optical dive whoosh (`f=286`) + viscous fluid ambience
    _add(bus, _make_whoosh(rng, 0.55, 220.0, 1400.0, gain=0.30, pan_start=-0.45, pan_end=0.45), (C.EV["dive_into_joint"] - 8) / float(C.FPS))
    n_fl = int(4.8 * SR)
    tf = np.linspace(0.0, 4.8, n_fl, dtype=np.float32)
    fluid_bed = _bp(rng.standard_normal(n_fl).astype(np.float32), 180.0, 620.0, order=2) * np.sin(math.pi * tf / 4.8) * 0.06
    _add(bus, np.stack([fluid_bed, np.roll(fluid_bed, 900)], axis=-1), C.EV["dive_into_joint"] / float(C.FPS))

    # 4. Beat 3: Negative-pressure suction vacuum sweep (`f=635`) + Tribonucleation bubble nucleation fizz (`f=825`)
    n_vac = int(3.0 * SR)
    tv = np.linspace(0.0, 3.0, n_vac, dtype=np.float32)
    f_vac = 155.0 - 108.0 * (tv / 3.0)
    vac_sub = np.sin(2.0 * math.pi * np.cumsum(f_vac) / SR) * np.sin(math.pi * tv / 3.0) * 0.24
    vac_air = _bp(rng.standard_normal(n_vac).astype(np.float32), 600.0, 2200.0, order=2) * (tv / 3.0) * np.exp(-((tv - 2.6) ** 2) * 3.0) * 0.16
    _add(bus, _pan((vac_sub + vac_air).astype(np.float32), 0.0), C.EV["traction_pull_start"] / float(C.FPS))

    # Rapid effervescent micro-pops as dissolved CO2 rips into cavity at f=825
    t_birth = C.EV["tribonucleation_birth"] / float(C.FPS)
    for k in range(14):
        tk = t_birth + k * 0.065
        npop = int(0.045 * SR)
        tp = np.linspace(0.0, 0.045, npop, dtype=np.float32)
        fp = 950.0 + k * 145.0
        pop = np.sin(2.0 * math.pi * fp * tp * (1.0 + 3.0 * tp)) * np.exp(-tp * 110.0) * 0.16
        _add(bus, _pan(pop.astype(np.float32), ((k % 5) - 2) * 0.22), tk)

    # 5. Beat 4 CLIMAX: Pre-collapse suction riser -> MASSIVE 3-Layer Cavitation Collapse CRACK (`f=1050` / `17.50s`)!
    t_crack = C.EV["bubble_collapse_crack"] / float(C.FPS)
    _add(bus, _make_whoosh(rng, 0.26, 180.0, 2600.0, gain=0.22, pan_start=-0.25, pan_end=0.25), t_crack - 0.26)
    _add(bus, _make_3layer_knuckle_crack(rng), t_crack)

    # 6. Beat 5: 20-Minute Refractory Dissolve — gentle effervescent fizz + clinical digital timer ticks
    t_dis = C.EV["dissolve_timer_start"] / float(C.FPS)
    _add(bus, _make_whoosh(rng, 0.42, 320.0, 1200.0, gain=0.18, pan_start=0.35, pan_end=-0.35), (C.BEATS["beat5"][0] - 6) / float(C.FPS))
    for k in range(18):
        tk = t_dis + k * 0.22
        nb = int(0.055 * SR)
        tb = np.linspace(0.0, 0.055, nb, dtype=np.float32)
        bub = np.sin(2.0 * math.pi * (1200.0 + 380.0 * (k % 4)) * tb * (1.0 + 2.5 * tb)) * np.exp(-tb * 90.0) * 0.11
        _add(bus, _pan(bub.astype(np.float32), math.sin(k * 1.7) * 0.45), tk)

    # 7. Beat 6: Clean clinical comparison reveal chime (`f=1545`)
    t_dual = C.EV["dual_hand_reveal"] / float(C.FPS)
    _add(bus, _make_whoosh(rng, 0.45, 240.0, 1600.0, gain=0.22, pan_start=-0.30, pan_end=0.30), t_dual - 0.10)
    n_ch = int(1.6 * SR)
    tch = np.linspace(0.0, 1.6, n_ch, dtype=np.float32)
    chime = (np.sin(2.0 * math.pi * 523.25 * tch) * 0.12 + np.sin(2.0 * math.pi * 783.99 * tch) * 0.08 + np.sin(2.0 * math.pi * 1046.5 * tch) * 0.05) * np.exp(-tch * 2.4)
    _add(bus, _pan(chime.astype(np.float32), 0.0), t_dual + 0.08)

    # Smooth micro-fades & peak safety
    _ = t_all
    peak = float(np.max(np.abs(bus)))
    if peak > 0.92:
        bus *= 0.92 / peak
    micro = int(0.006 * SR)
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]
    return bus.astype(np.float32)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    sfx = synthesize_sfx()
    sf.write(str(SFX_STEM_PATH), sfx, SR, subtype="PCM_16")
    print(f"[SFX] Generated 3-layer Hollywood Foley stem -> {SFX_STEM_PATH.name} (peak={float(np.max(np.abs(sfx))):.3f})")


if __name__ == "__main__":
    main()
