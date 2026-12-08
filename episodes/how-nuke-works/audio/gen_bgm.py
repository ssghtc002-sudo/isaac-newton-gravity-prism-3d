"""gen_bgm.py — 3-Act Cinematic Science-Thriller BGM with Exact 350ms Climax Silence (<= 140 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, filtfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
if str(EP_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(EP_ROOT / "src"))

import nuke_contract as C  # noqa: E402

SR = 48000
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"


def _lp(x: np.ndarray, cut: float) -> np.ndarray:
    b, a = butter(3, cut / (SR * 0.5), btype="low")
    return filtfilt(b, a, x).astype(np.float32)


def generate_bgm() -> Path:
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    n_tot = int(round(C.DURATION_S * SR))
    t = np.linspace(0.0, C.DURATION_S, n_tot, endpoint=False, dtype=np.float32)

    # Root progression (D minor -> Bb -> C -> D minor cinematic pulse, 120 BPM = 0.5s beat)
    beat_phase = (t * 2.0) % 1.0
    pulse_env = np.exp(-beat_phase * 5.2).astype(np.float32)

    # Sub-bass drone + rhythmic 8th-note scientific synth pulse
    f_root = np.where(t < 12.0, 73.42, np.where(t < 24.0, 58.27, np.where(t < 31.0, 65.41, 73.42))).astype(np.float32)
    ph_root = np.cumsum(2.0 * np.pi * f_root / SR)
    sub_bass = np.sin(ph_root) * 0.42 + np.sin(ph_root * 2.0) * 0.16 * pulse_env

    # Mid-register arpeggiated tension pad (carved away from vocal 1-3kHz pocket)
    arp_notes = np.array([146.83, 220.00, 174.61, 220.00, 146.83, 261.63, 220.00, 174.61], dtype=np.float32)
    idx = (np.floor(t * 4.0).astype(np.int64)) % arp_notes.size
    arp_f = arp_notes[idx]
    arp_env = np.exp(-((t * 4.0) % 1.0) * 7.5).astype(np.float32)
    ph_arp = np.cumsum(2.0 * np.pi * arp_f / SR)
    arp_l = _lp(np.sin(ph_arp) * arp_env, 950.0) * 0.24
    arp_r = _lp(np.sin(ph_arp * 1.003) * arp_env, 950.0) * 0.24

    # Act-3 harmonic fusion swell (24.5s..34.0s)
    swell_env = np.clip((t - 24.6) / 3.2, 0.0, 1.0) * np.clip((34.6 - t) / 1.2, 0.0, 1.0)
    swell = (
        np.sin(2.0 * np.pi * 146.83 * t) * 0.24
        + np.sin(2.0 * np.pi * 220.00 * t) * 0.18
        + np.sin(2.0 * np.pi * 293.66 * t) * 0.14
    ) * swell_env

    L = (sub_bass + arp_l + swell).astype(np.float32)
    R = (sub_bass + arp_r + swell * 0.96).astype(np.float32)

    # Exact 350ms BGM climax mute right at Beat-5 light-speed X-ray flash!
    s0 = int(round((C.EV["bgm_silence_start"] / C.FPS) * SR))
    s1 = int(round((C.EV["bgm_resume"] / C.FPS) * SR))
    fade = int(0.020 * SR)
    mute = np.ones(n_tot, dtype=np.float32)
    mute[s0 : s0 + fade] = np.linspace(1.0, 0.0, fade)
    mute[s0 + fade : s1 - fade] = 0.0
    mute[s1 - fade : s1] = np.linspace(0.0, 1.0, fade)
    # Clean head/tail fade for seamless loop
    mute[: int(0.15 * SR)] *= np.linspace(0.0, 1.0, int(0.15 * SR))
    mute[-int(0.35 * SR) :] *= np.linspace(1.0, 0.0, int(0.35 * SR))

    stereo = np.stack([L * mute, R * mute], axis=1)
    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo *= 0.65 / pk
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"[BGM] Wrote 3-act BGM with 350ms X-ray climax mute ({s0/SR:.2f}s..{s1/SR:.2f}s) -> {BGM_WAV.name}", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
