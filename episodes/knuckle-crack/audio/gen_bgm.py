"""
gen_bgm.py — Bespoke V14 3-Act Clinical Minimalist Pulse & Climax Silence-Drop Score
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (30.0 s @ 60 fps).

100% unique sonic DNA (crystal glass marimba/kalimba plucks + warm sub-cello drone in D minor):
  - Act 1 (Beats 1-2, 0.00-10.17s): Intimate minimalist glass pulse + subtle warm sub-drone (curiosity)
  - Act 2 (Beats 3-4, 10.18-17.32s): Escalating syncopated plucked tension + rising sub-bass heartbeat
  - CLIMAX HARD SILENCE DROP (`17.32-17.64s`, 320 ms TOTAL BGM MUTE!): Complete stinger silence window
    framing the `17.50s` cavitation crack so the 3-layer Foley pop hits 10x harder!
  - Act 3 (Beats 4B-6, 17.64-30.00s): Crystalline harmonic shimmer + warm major-lift resolution swell
    looping cleanly back into 0.00s!
  - Broadcast vocal-pocket EQ carve (`250-3500 Hz`) so narration stays crystal clear.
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
BGM_STEM_PATH = OUTPUT_DIR / "bgm_stem.wav"

SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)
TOTAL_SAMPLES = int(round(DURATION_S * SR))

SILENCE_DROP_T0 = 17.32
SILENCE_DROP_T1 = 17.64


def _peaking_eq(audio: np.ndarray, freq: float, q: float, gain_db: float) -> np.ndarray:
    a_lin = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq / SR
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    norm = 1.0 + alpha / a_lin
    b = np.array([1.0 + alpha * a_lin, -2.0 * cw, 1.0 - alpha * a_lin], dtype=np.float64) / norm
    a = np.array([1.0, (-2.0 * cw) / norm, (1.0 - alpha / a_lin) / norm], dtype=np.float64)
    return signal.lfilter(b, a, audio.astype(np.float64), axis=0).astype(np.float32)


def _add_pluck(bus: np.ndarray, t0: float, freq: float, dur: float, gain: float, pan: float) -> None:
    n = int(round(dur * SR))
    idx = int(round(t0 * SR))
    if idx >= len(bus) or n <= 0:
        return
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = (1.0 - np.exp(-t * 320.0)) * np.exp(-t * (6.2 / max(0.2, dur)))
    # Glass marimba / kalimba timbre: pure fundamental + delicate 2.76x harmonic bell overtone
    sig = (np.sin(2.0 * math.pi * freq * t) + 0.18 * np.sin(2.0 * math.pi * (freq * 2.0) * t) + 0.08 * np.sin(2.0 * math.pi * (freq * 3.0) * t) * np.exp(-t * 18.0)) * env * gain
    ang = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (math.pi / 4.0)
    c_len = min(n, len(bus) - idx)
    bus[idx : idx + c_len, 0] += sig[:c_len] * math.cos(ang)
    bus[idx : idx + c_len, 1] += sig[:c_len] * math.sin(ang)


def synthesize_bgm() -> np.ndarray:
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    t = np.linspace(0.0, DURATION_S, TOTAL_SAMPLES, dtype=np.float32)

    # 1. Warm Cello Sub-Drone Pad (D2=73.42 Hz -> Bb1=58.27 Hz -> C2=65.41 Hz -> D2 resolution)
    # Smooth harmonic progression across the 3 acts
    f_root = np.where(t < 10.2, 73.42, np.where(t < 17.5, 58.27, np.where(t < 25.5, 65.41, 73.42))).astype(np.float64)
    # Smooth frequency transitions (avoid clicks)
    sos_s = signal.butter(2, 1.5 / (0.5 * SR), btype="low", output="sos")
    f_smooth = signal.sosfilt(sos_s, f_root)
    ph = 2.0 * math.pi * np.cumsum(f_smooth) / SR
    pad_l = (np.sin(ph) * 0.28 + np.sin(ph * 2.0 + 0.2) * 0.11 + np.sin(ph * 3.0) * 0.04) * (0.75 + 0.25 * np.sin(2.0 * math.pi * 0.22 * t))
    pad_r = (np.sin(ph + 0.12) * 0.28 + np.sin(ph * 2.0 - 0.15) * 0.11 + np.sin(ph * 3.0 + 0.3) * 0.04) * (0.75 + 0.25 * np.cos(2.0 * math.pi * 0.22 * t))
    bus[:, 0] += pad_l.astype(np.float32)
    bus[:, 1] += pad_r.astype(np.float32)

    # 2. Minimalist Clinical Glass-Marimba Pulse (116 BPM -> 0.2586s 8th-note grid)
    step = 0.25862
    arp_dm = [293.66, 349.23, 440.00, 523.25, 440.00, 349.23]   # D4 F4 A4 C5
    arp_bb = [233.08, 293.66, 349.23, 466.16, 440.00, 349.23]   # Bb3 D4 F4 Bb4 (rising tension!)
    arp_res = [293.66, 369.99, 440.00, 587.33, 440.00, 369.99]  # D major warm resolution lift in Beat 6!

    n_steps = int(DURATION_S / step)
    for k in range(n_steps):
        ts = k * step
        if ts < 10.2:
            if k % 2 == 0 or (ts > 4.8 and k % 4 == 3):
                _add_pluck(bus, ts, arp_dm[k % len(arp_dm)], 0.55, 0.16, -0.35 if k % 2 == 0 else 0.35)
        elif ts < SILENCE_DROP_T0:
            # Act 2 escalating 8th-note pulse + deep heartbeat sub-thump on downbeats
            _add_pluck(bus, ts, arp_bb[k % len(arp_bb)], 0.38, 0.21, math.sin(k * 0.9) * 0.48)
            if k % 4 == 0:
                _add_pluck(bus, ts, 58.27, 0.24, 0.32, 0.0)
        elif ts >= SILENCE_DROP_T1:
            notes = arp_res if ts >= 25.5 else arp_dm
            if k % 2 == 0 or ts >= 25.5:
                _add_pluck(bus, ts, notes[k % len(notes)], 0.65, 0.18 if ts >= 25.5 else 0.15, math.cos(k * 0.7) * 0.42)

    # 3. V14 CLIMAX 320ms HARD SILENCE DROP (`17.32s .. 17.64s`) so cavitation crack hits 10x harder!
    gate = np.ones(TOTAL_SAMPLES, dtype=np.float32)
    i0 = int(round(SILENCE_DROP_T0 * SR))
    i1 = int(round(SILENCE_DROP_T1 * SR))
    fade = int(round(0.014 * SR))
    gate[i0:i1] = 0.0
    if i0 >= fade:
        gate[i0 - fade : i0] = np.linspace(1.0, 0.0, fade, dtype=np.float32)
    if i1 + fade <= TOTAL_SAMPLES:
        gate[i1 : i1 + fade] = np.linspace(0.0, 1.0, fade, dtype=np.float32)
    bus *= gate[:, None]

    # 4. Vocal-Pocket EQ Carve (`250-3500 Hz`) so BrianNeural voice cuts cleanly through phone speakers
    bus = _peaking_eq(bus, 1200.0, 0.65, -4.2)
    bus = _peaking_eq(bus, 2800.0, 0.90, -3.5)

    peak = float(np.max(np.abs(bus)))
    if peak > 0.85:
        bus *= 0.85 / peak
    micro = int(0.025 * SR)
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]
    return bus.astype(np.float32)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    bgm = synthesize_bgm()
    sf.write(str(BGM_STEM_PATH), bgm, SR, subtype="PCM_16")
    # Verify hard silence drop window is genuinely silent (< -60 dBFS)!
    s0, s1 = int((SILENCE_DROP_T0 + 0.02) * SR), int((SILENCE_DROP_T1 - 0.02) * SR)
    drop_pk = float(np.max(np.abs(bgm[s0:s1])))
    assert drop_pk < 1e-4, f"BGM climax silence drop not muted! peak={drop_pk}"
    print(f"[BGM] Generated 3-Act Clinical Pulse + 320ms Silence Drop -> {BGM_STEM_PATH.name} (drop_peak={drop_pk:.6f})")


if __name__ == "__main__":
    main()
