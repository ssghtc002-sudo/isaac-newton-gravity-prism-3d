"""
gen_bgm.py — V14 Bespoke 3-Act Dynamic Score Engine for Episode #7
("How a Painkiller 'Knows' Where Your Pain Is", 30.0 s @ 60 fps).

Unique Episode #7 Musical DNA (zero recycled grooves — D minor -> D major9 @ 108 BPM):
  - Act I  (0.00s..9.80s):   Intimate plucked warm marimba + organic sub-bass pulse (curiosity & evening warmth).
  - Act II (9.80s..17.53s):  Rising biological pulse percussion + tense syncopated analog cello ostinato + riser.
  - CLIMAX SILENCE DROP (17.53s..17.85s, 320 ms, f=1052..1071):
                             100% total BGM mute so the f=1068 4-part vault-lock slam hits 10x harder!
  - Act III (17.85s..30.0s): Immediate radiant D major9 string & glass-pad resolution gliding cleanly back to 0.0s loop!
  - Vocal-Pocket EQ Carve:   -4.2 dB @ 1.45 kHz (Q=0.85) so BrianNeural stays broadcast-clear.
"""
from __future__ import annotations

import json
import math
import sys
import wave
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import painkiller_contract as C  # noqa: E402

TIMELINE_PATH = EPISODE_ROOT / "config" / "timeline.json"
OUTPUT_DIR = AUDIO_DIR / "output"
BGM_STEM_PATH = OUTPUT_DIR / "bgm_stem.wav"

SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)
TOTAL_SAMPLES = int(round(DURATION_S * SR))

BPM = 108.0
BEAT_S = 60.0 / BPM          # 0.5556 s
STEP_S = BEAT_S * 0.5        # 8th-note = 0.2778 s


def _midi_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def _peaking_eq(st: np.ndarray, freq: float, q: float, gain_db: float) -> np.ndarray:
    a_lin = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq / SR
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    norm = 1.0 + alpha / a_lin
    b = np.array([1.0 + alpha * a_lin, -2.0 * cw, 1.0 - alpha * a_lin], dtype=np.float64) / norm
    a = np.array([1.0, (-2.0 * cw) / norm, (1.0 - alpha / a_lin) / norm], dtype=np.float64)
    return signal.lfilter(b, a, st.astype(np.float64), axis=0).astype(np.float32)


def _butter(st: np.ndarray, btype: str, cutoff: float, order: int = 2) -> np.ndarray:
    sos = signal.butter(order, float(np.clip(cutoff / (0.5 * SR), 1e-4, 0.99)), btype=btype, output="sos")
    return signal.sosfilt(sos, st.astype(np.float64), axis=0).astype(np.float32)


def _add_note(bus: np.ndarray, ev: np.ndarray, start_s: float, pan: float = 0.0, gain: float = 1.0) -> None:
    if ev.ndim == 1:
        ang = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (math.pi / 4.0)
        ev = np.stack([ev * math.cos(ang), ev * math.sin(ang)], axis=-1).astype(np.float32)
    idx = int(round(start_s * SR))
    if idx >= len(bus) or idx + len(ev) <= 0:
        return
    s0 = max(0, -idx)
    d0 = max(0, idx)
    n = min(len(ev) - s0, len(bus) - d0)
    if n > 0:
        bus[d0 : d0 + n] += ev[s0 : s0 + n] * float(gain)


def _synth_marimba(midi: float, dur_s: float = 0.42) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)
    att = np.clip(t / 0.004, 0.0, 1.0)
    y = (
        np.sin(2.0 * math.pi * f0 * t) * np.exp(-7.5 * t) * 0.72
        + np.sin(2.0 * math.pi * (4.0 * f0) * t) * np.exp(-26.0 * t) * 0.22
        + np.sin(2.0 * math.pi * (2.0 * f0) * t) * np.exp(-15.0 * t) * 0.14
    )
    return (y * att).astype(np.float32)


def _synth_cello_staccato(midi: float, dur_s: float = 0.26) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)
    env = np.clip(t / 0.014, 0.0, 1.0) * np.exp(-6.5 * t)
    # Warm rich bowed saw-ish harmonic blend
    y = (
        np.sin(2.0 * math.pi * f0 * t) * 0.56
        + np.sin(2.0 * math.pi * (2.0 * f0) * t) * 0.28
        + np.sin(2.0 * math.pi * (3.0 * f0) * t) * 0.14
        + np.sin(2.0 * math.pi * (4.0 * f0) * t) * 0.07
    )
    return (y * env).astype(np.float32)


def _synth_sub_pulse(midi: float, dur_s: float = 0.50) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)
    env = np.clip(t / 0.012, 0.0, 1.0) * np.exp(-4.2 * t)
    y = np.sin(2.0 * math.pi * f0 * t) * 0.78 + np.sin(2.0 * math.pi * (2.0 * f0) * t) * 0.18
    return (y * env).astype(np.float32)


def _synth_muted_perc(accent: bool = False) -> np.ndarray:
    n = int(round(0.14 * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = 115.0 if accent else 165.0
    thump = np.sin(2.0 * math.pi * (f0 * np.exp(-26.0 * t) + 52.0) * t) * np.exp(-24.0 * t)
    return (thump * (0.48 if accent else 0.26)).astype(np.float32)


def _synth_warm_pad_chord(midis: list[float], dur_s: float, attack_s: float = 0.45) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    att = np.clip(t / max(0.05, attack_s), 0.0, 1.0)
    rel = np.clip((dur_s - t) / min(0.85, dur_s * 0.32), 0.0, 1.0)
    env = (att * rel) ** 1.15
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)
    for i, m in enumerate(midis):
        f0 = _midi_hz(m)
        det = 1.0 + (0.0024 if i % 2 == 0 else -0.0024)
        vib = 1.0 + 0.0018 * np.sin(2.0 * math.pi * (4.3 + 0.25 * i) * t)
        phL = np.cumsum(2.0 * math.pi * f0 * vib / SR)
        phR = np.cumsum(2.0 * math.pi * (f0 * det) * vib / SR)
        L += (np.sin(phL) * 0.65 + np.sin(2.0 * phL) * 0.20 + np.sin(3.0 * phL) * 0.06).astype(np.float32)
        R += (np.sin(phR + 0.4) * 0.65 + np.sin(2.0 * phR + 0.2) * 0.20 + np.sin(3.0 * phR) * 0.06).astype(np.float32)
    norm = 1.0 / max(1.0, len(midis) * 0.72)
    return np.stack([L * env * norm, R * env * norm], axis=-1).astype(np.float32)


def build_bgm_stem(silence_window: tuple[float, float]) -> np.ndarray:
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    sil_start, sil_end = float(silence_window[0]), float(silence_window[1])

    # ── Act I (0.00s..9.80s): Curious Warm Marimba Arpeggio + Organic Sub-Pulse (D minor) ──
    # Progression: Dm9 -> Bbmaj7 -> Gm9 -> Asus4
    act1_chords = [
        (38, [62, 65, 69, 72, 76]),  # Dm9
        (34, [58, 62, 65, 69, 74]),  # Bbmaj7
        (43, [62, 67, 70, 74, 77]),  # Gm9
        (33, [62, 64, 69, 74, 76]),  # Asus4
    ]
    step_idx = 0
    t_cur = 0.0
    while t_cur < 9.75:
        bar = (step_idx // 8) % len(act1_chords)
        sub_m, notes = act1_chords[bar]
        note_m = notes[step_idx % len(notes)]
        pan = -0.32 if (step_idx % 2 == 0) else +0.32
        _add_note(bus, _synth_marimba(note_m, 0.38), t_cur, pan=pan, gain=0.28)
        if step_idx % 4 == 0:
            _add_note(bus, _synth_sub_pulse(sub_m, 0.62), t_cur, pan=0.0, gain=0.40)
        if step_idx % 8 == 0:
            _add_note(bus, _synth_warm_pad_chord([n - 12 for n in notes[:3]], BEAT_S * 4.2, 0.35), t_cur, gain=0.16)
        step_idx += 1
        t_cur = step_idx * STEP_S

    # ── Act II (9.80s..sil_start): Escalating Biological Tension Cello Ostinato & Percussion ──
    act2_ostinato = [50, 50, 53, 50, 55, 53, 52, 50]  # D3-D3-F3-D3-G3-F3-E3-D3 driving pulse!
    t_cur = 9.80
    k = 0
    while t_cur < sil_start - 0.04:
        prog = float(np.clip((t_cur - 9.80) / max(0.5, sil_start - 9.80), 0.0, 1.0))
        m_cell = act2_ostinato[k % len(act2_ostinato)]
        # Shift up a minor 3rd in the final push for urgency
        if prog > 0.62:
            m_cell += 3
        _add_note(bus, _synth_cello_staccato(m_cell, 0.24), t_cur, pan=-0.26 if k % 2 == 0 else +0.26, gain=0.24 + 0.16 * prog)
        _add_note(bus, _synth_muted_perc(accent=(k % 4 == 0)), t_cur, pan=0.0, gain=0.26 + 0.18 * prog)
        if k % 4 == 0:
            _add_note(bus, _synth_sub_pulse(38 if prog <= 0.62 else 41, 0.45), t_cur, pan=0.0, gain=0.44 + 0.14 * prog)
        # Sparkling high marimba counter-pulse on off-beats
        if k % 2 == 1:
            _add_note(bus, _synth_marimba(m_cell + 24, 0.24), t_cur, pan=+0.40 if k % 4 == 1 else -0.40, gain=0.14 + 0.10 * prog)
        k += 1
        t_cur += STEP_S * 0.78  # Tighter accelerating pulse toward climax!

    # ── Act III (sil_end..30.00s): Radiant D Major9 Relief Resolution Gliding Back to Loop ──
    # Immediate triumphant bloom right after the f=1068 vault-lock slam!
    _add_note(bus, _synth_warm_pad_chord([50, 57, 61, 64, 66], 4.8, attack_s=0.14), sil_end + 0.01, gain=0.38)  # Dmaj9
    _add_note(bus, _synth_warm_pad_chord([47, 54, 59, 62, 66], 4.2, attack_s=0.35), sil_end + 4.40, gain=0.34)  # Bm9
    _add_note(bus, _synth_warm_pad_chord([50, 57, 62, 64, 69], 3.9, attack_s=0.30), sil_end + 8.30, gain=0.30)  # Dsus2 -> loops back cleanly into Dm9!

    # Warm gentle marimba & sub-bass relief pulse in Act III
    act3_notes = [62, 66, 69, 73, 76, 73, 69, 66]  # Radiant Dmaj9 shimmer
    t_cur = sil_end + 0.05
    j = 0
    while t_cur < DURATION_S - 0.12:
        fade_end = float(np.clip((DURATION_S - t_cur) / 1.8, 0.35, 1.0))
        _add_note(bus, _synth_marimba(act3_notes[j % len(act3_notes)], 0.44), t_cur, pan=-0.35 if j % 2 == 0 else +0.35, gain=0.22 * fade_end)
        if j % 4 == 0:
            _add_note(bus, _synth_sub_pulse(38, 0.70), t_cur, pan=0.0, gain=0.34 * fade_end)
        j += 1
        t_cur += STEP_S

    # ── Vocal-Pocket EQ Carve (`250-3500 Hz`) & Clean Sub-Rumble HPF ──
    bus = _butter(bus, "high", 34.0, order=2)
    bus = _peaking_eq(bus, 1450.0, 0.85, -4.2)
    bus = _peaking_eq(bus, 420.0, 1.10, -2.0)

    # ── MANDATORY 320 ms TOTAL BGM SILENCE DROP (`17.53s..17.85s`, `f=1052..1071`) ──
    t_all = np.arange(TOTAL_SAMPLES, dtype=np.float32) / float(SR)
    mute_mask = np.ones(TOTAL_SAMPLES, dtype=np.float32)
    fade_s = 0.018
    in_drop = (t_all >= sil_start) & (t_all <= sil_end)
    mute_mask[in_drop] = 0.0
    # Crisp 18 ms cosine fade-out before sil_start & fade-in after sil_end (zero clicks!)
    pre_m = (t_all >= sil_start - fade_s) & (t_all < sil_start)
    if np.any(pre_m):
        u = (t_all[pre_m] - (sil_start - fade_s)) / fade_s
        mute_mask[pre_m] = 0.5 * (1.0 + np.cos(math.pi * u))
    post_m = (t_all > sil_end) & (t_all <= sil_end + fade_s)
    if np.any(post_m):
        u = (t_all[post_m] - sil_end) / fade_s
        mute_mask[post_m] = 0.5 * (1.0 - np.cos(math.pi * u))
    bus *= mute_mask[:, None]

    # Normalize cleanly for master_mix headroom
    rms = float(np.sqrt(np.mean(bus.astype(np.float64) ** 2) + 1e-12))
    bus *= 0.18 / max(1e-5, rms)
    peak = float(np.max(np.abs(bus)))
    if peak > 0.86:
        bus *= 0.86 / peak

    micro = int(round(0.012 * SR))
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]
    return bus.astype(np.float32)


def main() -> None:
    tl = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    sil_win = tuple(tl.get("audio", {}).get("bgmSilenceDropWindow", [17.53, 17.85]))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stem = build_bgm_stem((float(sil_win[0]), float(sil_win[1])))
    sf.write(str(BGM_STEM_PATH), stem, SR, subtype="PCM_16")
    # Verify absolute silence inside the climax drop window
    s0 = int(round((float(sil_win[0]) + 0.01) * SR))
    s1 = int(round((float(sil_win[1]) - 0.01) * SR))
    drop_peak = float(np.max(np.abs(stem[s0:s1])))
    assert drop_peak < 1e-5, f"BGM silence drop not silent: peak={drop_peak}"
    with wave.open(str(BGM_STEM_PATH), "rb") as wf:
        assert wf.getframerate() == SR and wf.getnchannels() == CHANNELS and wf.getnframes() == TOTAL_SAMPLES
    print(f"[BGM] Verified {BGM_STEM_PATH.name}: {SR} Hz 2ch PCM_16, 3-act score + {sil_win[0]:.2f}s..{sil_win[1]:.2f}s silence drop (peak={drop_peak:.6f})")


if __name__ == "__main__":
    main()
