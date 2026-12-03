"""
gen_bgm.py — 3-Act Curious Engineering Synth-Marimba & Sub-Pulse Score (`impossible-ai-chip`).
48000 Hz stereo float32 -> `audio/output/bgm_stem.wav`, exact 30.0s, with strict 320 ms
total BGM silence drop across `C.EV["bgm_silence_start"]..C.EV["bgm_resume"]`.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_DIR = AUDIO_DIR.parent
SRC_DIR = EP_DIR / "src"
for _p in (str(AUDIO_DIR), str(SRC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chip_contract as C  # noqa: E402

SR = 48000
N_SAMPLES = int(round(C.DURATION_S * SR))
BPM = 120.0
STEP_S = 60.0 / BPM / 2.0  # 0.25s 8th-note grid


def _m2f(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def _marimba_note(freq: float, dur: float = 0.28) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    attack = np.minimum(t / 0.004, 1.0)
    body = np.sin(2.0 * np.pi * freq * t) * np.exp(-11.5 * t)
    over = 0.26 * np.sin(2.0 * np.pi * (4.0 * freq) * t) * np.exp(-26.0 * t)
    wood = 0.12 * np.sin(2.0 * np.pi * (2.0 * freq) * t) * np.exp(-19.0 * t)
    return ((body + over + wood) * attack).astype(np.float32)


def _sub_pulse(freq: float, dur: float = 0.42) -> np.ndarray:
    t = np.linspace(0.0, dur, int(dur * SR), dtype=np.float32)
    env = np.minimum(t / 0.012, 1.0) * np.exp(-5.8 * t)
    sig = 0.78 * np.sin(2.0 * np.pi * freq * t) + 0.22 * np.sin(2.0 * np.pi * (2.0 * freq) * t)
    return (sig * env).astype(np.float32)


def _pad_chord(midis: tuple[int, ...], dur: float) -> np.ndarray:
    n = int(round(dur * SR))
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.minimum(t / 0.25, 1.0) * np.minimum((dur - t) / 0.30, 1.0)
    out = np.zeros((n, 2), dtype=np.float32)
    for idx, m in enumerate(midis):
        f = _m2f(m)
        det = 1.0022 if idx % 2 == 0 else 0.9978
        out[:, 0] += np.sin(2.0 * np.pi * f * t) + 0.25 * np.sin(2.0 * np.pi * 2.0 * f * t)
        out[:, 1] += np.sin(2.0 * np.pi * f * det * t) + 0.25 * np.sin(2.0 * np.pi * 2.0 * f * det * t)
    return (out * (0.12 * env[:, None])).astype(np.float32)


def _add_stereo(buf: np.ndarray, t_s: float, mono: np.ndarray, gain: float, pan: float = 0.0) -> None:
    i0 = int(round(t_s * SR))
    if i0 < 0 or i0 >= N_SAMPLES:
        return
    n = min(len(mono), N_SAMPLES - i0)
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * 0.25 * np.pi
    buf[i0 : i0 + n, 0] += mono[:n] * (gain * float(np.cos(ang)))
    buf[i0 : i0 + n, 1] += mono[:n] * (gain * float(np.sin(ang)))


def generate_bgm(out_wav: Path | None = None) -> Path:
    out_dir = EP_DIR / "audio" / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_wav or (out_dir / "bgm_stem.wav")
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)

    # D-Dorian curious engineering motifs across 3 acts
    act1_arp = (62, 65, 69, 72, 69, 65, 64, 69)  # 0.0 - 10.5s: workbench curiosity
    act2_arp = (62, 69, 74, 72, 69, 74, 76, 72)  # 10.5 - 27.5s: EUV tension + precision
    act3_arp = (62, 65, 69, 74, 72, 69, 65, 64)  # 27.5 - 30.0s: loop resolution

    n_steps = int(C.DURATION_S / STEP_S)
    for s in range(n_steps):
        t_s = s * STEP_S
        if t_s < 10.5:
            midi, bass, vel = act1_arp[s % 8], (38 if (s // 8) % 2 == 0 else 43), 0.36
        elif t_s < 27.5:
            midi, bass, vel = act2_arp[s % 8], (38 if (s // 4) % 2 == 0 else 41), 0.44
        else:
            midi, bass, vel = act3_arp[s % 8], 38, 0.38

        pan = -0.26 if s % 2 == 0 else 0.26
        _add_stereo(buf, t_s, _marimba_note(_m2f(midi), 0.27), gain=vel, pan=pan)
        if s % 2 == 0:
            _add_stereo(buf, t_s, _sub_pulse(_m2f(bass), 0.44), gain=0.46 if t_s >= 10.5 else 0.34, pan=0.0)
        if 10.5 <= t_s < 27.5 and s % 4 == 2:
            _add_stereo(buf, t_s, _marimba_note(_m2f(midi + 12), 0.18), gain=0.16, pan=-pan)

    # Warm supportive synth pads per act
    chords = [
        (0.0, 5.2, (50, 57, 62)),
        (5.2, 5.3, (48, 55, 60)),
        (10.5, 4.0, (50, 57, 65)),
        (14.8, 7.7, (53, 60, 69)),
        (22.5, 5.0, (55, 62, 69)),
        (27.5, 2.5, (50, 57, 62)),
    ]
    for start_s, dur_s, chord in chords:
        pad = _pad_chord(chord, dur_s)
        i0 = int(round(start_s * SR))
        n = min(len(pad), N_SAMPLES - i0)
        buf[i0 : i0 + n] += pad[:n]

    # Gentle vocal-pocket sculpting (carve 1.4-3.2 kHz slightly, warm low-pass at 9.5 kHz)
    sos_lp = butter(2, 9500.0, btype="low", fs=SR, output="sos")
    buf = np.stack([sosfilt(sos_lp, buf[:, ch]) for ch in range(2)], axis=1).astype(np.float32)

    # Strict 320 ms total BGM silence drop across bgm_silence_start..bgm_resume
    s0 = int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))
    s1 = int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))
    fade = int(round(0.008 * SR))
    buf[s0:s1] = 0.0
    buf[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    buf[s1 : s1 + fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]

    # Seamless loop micro-fades
    edge = int(round(0.015 * SR))
    buf[:edge] *= np.linspace(0.0, 1.0, edge, dtype=np.float32)[:, None]
    buf[-edge:] *= np.linspace(1.0, 0.0, edge, dtype=np.float32)[:, None]

    peak = float(np.max(np.abs(buf)))
    if peak > 0.90:
        buf *= 0.90 / peak
    sf.write(str(target), buf.astype(np.float32), SR, subtype="FLOAT")
    drop_ms = (s1 - s0) * 1000.0 / SR
    print(f"[BGM] Wrote {target.name} ({C.DURATION_S:.1f}s @ {SR} Hz, silence_drop={drop_ms:.0f}ms)")
    return target


if __name__ == "__main__":
    generate_bgm()
