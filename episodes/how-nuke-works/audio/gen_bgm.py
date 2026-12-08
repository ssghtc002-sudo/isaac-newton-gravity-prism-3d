"""gen_bgm.py — Oppenheimer / Hans Zimmer 3-Act Cinema Score with Exact 350ms Climax Silence (<= 190 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, filtfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import nuke_contract as C  # noqa: E402
from studio_audio_dsp import safe_pow  # noqa: E402

SR = 48000
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"


def _lp(x: np.ndarray, cut: float, order: int = 3) -> np.ndarray:
    b, a = butter(order, cut / (SR * 0.5), btype="low")
    return filtfilt(b, a, x).astype(np.float32)


def _bp(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    b, a = butter(order, [lo / (SR * 0.5), hi / (SR * 0.5)], btype="band")
    return filtfilt(b, a, x).astype(np.float32)


def _carve_vocal_pocket(x: np.ndarray, depth: float = 0.62) -> np.ndarray:
    """Attenuate 1.0–3.5 kHz vocal clarity band gently so narrator stays 100% intelligible."""
    band = _bp(x, 1000.0, 3500.0, order=2)
    return (x - band * depth).astype(np.float32)


def _saw_rich(phase: np.ndarray, n_harm: int = 7) -> np.ndarray:
    out = np.zeros_like(phase, dtype=np.float32)
    for k in range(1, n_harm + 1):
        out += (np.sin(k * phase) / float(k)).astype(np.float32)
    return out * 0.62


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    u = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return (u * u * (3.0 - 2.0 * u)).astype(np.float32)


def generate_bgm() -> Path:
    BGM_WAV.parent.mkdir(parents=True, exist_ok=True)
    n_tot = int(round(C.DURATION_S * SR))
    t = np.linspace(0.0, C.DURATION_S, n_tot, endpoint=False, dtype=np.float32)

    t_sil0 = C.EV["bgm_silence_start"] / C.FPS  # 24.25s
    t_sil1 = C.EV["bgm_resume"] / C.FPS         # 24.60s (exact 350ms mute)

    # ── ACT 1 (0–12s): Deep analog D1/D2 sub-drone + 16th-note clock percussion + muted string fifths ──
    act12_env = (1.0 - _smoothstep(t_sil0 - 0.18, t_sil0, t)).astype(np.float32)
    drift = 1.0 + 0.0018 * np.sin(2.0 * np.pi * 0.21 * t)
    ph_d1 = np.cumsum(2.0 * np.pi * (36.708 * drift) / SR)
    ph_d2 = np.cumsum(2.0 * np.pi * (73.416 * (2.0 - drift)) / SR)
    drone = np.tanh((np.sin(ph_d1) * 0.55 + np.sin(ph_d2) * 0.34 + np.sin(2.0 * ph_d2) * 0.10) * 1.15)
    drone *= (0.72 + 0.28 * np.sin(2.0 * np.pi * 0.125 * t)) * act12_env

    # Crisp 16th-note ticking sub-microsecond clock (120 BPM => 8 ticks/sec = 0.125s period)
    tick_rate = 8.0
    step_idx = np.floor(t * tick_rate).astype(np.int64)
    tick_t = (t * tick_rate - step_idx) / tick_rate
    accents = np.array([1.00, 0.38, 0.62, 0.35, 0.82, 0.40, 0.66, 0.46], dtype=np.float32)
    tick_acc = accents[step_idx % 8]
    tick_env = np.exp(-tick_t * 320.0) * tick_acc * np.where(t < t_sil0 - 0.05, 1.0, 0.0)
    tick_env *= (0.75 + 0.25 * _smoothstep(6.0, 18.0, t)) * (1.0 - 0.45 * _smoothstep(19.5, 24.0, t))
    tick_sig = (np.sin(2.0 * np.pi * 4100.0 * tick_t) * 0.55 + np.sin(2.0 * np.pi * 6450.0 * tick_t) * 0.38) * tick_env
    tick_pan = np.where((step_idx % 2) == 0, -0.35, 0.35).astype(np.float32)
    tick_l = tick_sig * np.cos((tick_pan + 1.0) * 0.25 * np.pi) * 0.19
    tick_r = tick_sig * np.sin((tick_pan + 1.0) * 0.25 * np.pi) * 0.19

    # Muted string-like fifths (Act 1: D2+A2 -> Bb1+F2 -> C2+G2 -> D2+A2)
    f_str_root = np.where(t < 6.0, 73.42, np.where(t < 12.0, 58.27, np.where(t < 19.0, 65.41, 73.42))).astype(np.float32)
    vib = 1.0 + 0.0028 * np.sin(2.0 * np.pi * 4.6 * t)
    ph_sr = np.cumsum(2.0 * np.pi * f_str_root * vib / SR)
    ph_s5 = np.cumsum(2.0 * np.pi * (f_str_root * 1.4983) * (2.0 - vib) / SR)
    bow_pulse = 0.62 + 0.38 * np.exp(-((t * 2.0) % 1.0) * 3.8)
    str_l = _lp((_saw_rich(ph_sr, 5) * 0.52 + _saw_rich(ph_s5 * 1.002, 5) * 0.42) * bow_pulse, 720.0) * 0.28 * act12_env
    str_r = _lp((_saw_rich(ph_sr * 1.003, 5) * 0.52 + _saw_rich(ph_s5 * 0.998, 5) * 0.42) * bow_pulse, 720.0) * 0.28 * act12_env

    # ── ACT 2 (12.0–24.25s): Rising Shepard-Risset tension swell + carved 1–3.5 kHz vocal pocket ──
    shep_env = _smoothstep(11.5, 13.8, t) * (1.0 - _smoothstep(t_sil0 - 0.12, t_sil0, t))
    shep_grow = 0.26 + 0.74 * safe_pow(np.clip((t - 12.0) / max(1e-5, t_sil0 - 12.0), 0.0, 1.0), 1.35)
    n_oct = 6
    base_oct = 1.85 * np.clip((t - 11.5) / (t_sil0 - 11.5), 0.0, 1.0)
    shep_l = np.zeros(n_tot, dtype=np.float32)
    shep_r = np.zeros(n_tot, dtype=np.float32)
    for k in range(n_oct):
        oct_pos = (base_oct + k) % float(n_oct)
        freq_k = 55.0 * np.power(2.0, oct_pos, dtype=np.float32)
        bell = safe_pow(np.sin(np.pi * oct_pos / float(n_oct)), 2.2)
        ph_k = np.cumsum(2.0 * np.pi * freq_k / SR)
        voice = (np.sin(ph_k) + 0.18 * np.sin(2.0 * ph_k)) * bell
        w_pan = 0.5 + 0.35 * np.sin(k * 1.3 + 0.4)
        shep_l += voice * float(1.0 - w_pan * 0.4)
        shep_r += voice * float(0.6 + w_pan * 0.4)
    shep_l = _carve_vocal_pocket(_lp(shep_l, 1950.0), depth=0.68) * shep_env * shep_grow * 0.18
    shep_r = _carve_vocal_pocket(_lp(shep_r, 1950.0), depth=0.68) * shep_env * shep_grow * 0.18

    # Rising Act-2 tension sub-pulse accelerating gently under atomic cascade
    u_a2 = np.clip((t - 12.0) / (t_sil0 - 12.0), 0.0, 1.0)
    hb_ph = np.cumsum((2.0 + 1.0 * u_a2) / SR) % 1.0
    hb = np.sin(ph_d2) * np.exp(-hb_ph * 7.5) * shep_env * (0.14 + 0.16 * u_a2)

    # ── ACT 3 (24.6–35.0s): Towering cinema brass-synth + warm choir harmonic fifths swell ──
    act3_in = _smoothstep(t_sil1, t_sil1 + 0.55, t)
    act3_out = 1.0 - _smoothstep(32.9, 34.85, t)
    act3_env = act3_in * act3_out
    star_bloom = 0.55 + 0.45 * _smoothstep(27.6, 29.4, t)

    # Cinema brass stack (D1 + D2 + A2 + D3 with warm detune & analog saturation)
    br_l = (
        _saw_rich(2.0 * np.pi * 36.708 * t, 6) * 0.42
        + _saw_rich(2.0 * np.pi * 73.416 * t, 7) * 0.44
        + _saw_rich(2.0 * np.pi * 110.00 * t + 0.3, 6) * 0.34
        + _saw_rich(2.0 * np.pi * 146.83 * t + 0.8, 5) * 0.26
    )
    br_r = (
        _saw_rich(2.0 * np.pi * 36.708 * 1.002 * t + 0.5, 6) * 0.42
        + _saw_rich(2.0 * np.pi * 73.416 * 0.9965 * t + 0.2, 7) * 0.44
        + _saw_rich(2.0 * np.pi * 110.00 * 1.004 * t + 0.9, 6) * 0.34
        + _saw_rich(2.0 * np.pi * 146.83 * 0.997 * t + 1.2, 5) * 0.26
    )
    br_l = _carve_vocal_pocket(np.tanh(_lp(br_l, 1150.0) * 1.35), depth=0.60) * act3_env * star_bloom * 0.44
    br_r = _carve_vocal_pocket(np.tanh(_lp(br_r, 1150.0) * 1.35), depth=0.60) * act3_env * star_bloom * 0.44

    # Warm choir-like harmonic fifths swell (D3 + A3 + D4 + F#4 luminous star resolution)
    choir_env = _smoothstep(25.2, 28.6, t) * (1.0 - _smoothstep(32.8, 34.85, t))
    vib_c = 1.0 + 0.0032 * np.sin(2.0 * np.pi * 5.1 * t)
    ch_notes = ((146.83, 0.34), (220.00, 0.30), (293.66, 0.24), (369.99, 0.16), (440.00, 0.11))
    ch_l = sum(w * np.sin(np.cumsum(2.0 * np.pi * f * vib_c / SR)) for f, w in ch_notes)
    ch_r = sum(w * np.sin(np.cumsum(2.0 * np.pi * f * 1.004 * (2.0 - vib_c) / SR) + 0.7) for f, w in ch_notes)
    ch_l = _carve_vocal_pocket(_lp(ch_l.astype(np.float32), 1450.0), depth=0.58) * choir_env * 0.36
    ch_r = _carve_vocal_pocket(_lp(ch_r.astype(np.float32), 1450.0), depth=0.58) * choir_env * 0.36

    L = (drone * 0.42 + tick_l + str_l + shep_l + hb + br_l + ch_l).astype(np.float32)
    R = (drone * 0.42 + tick_r + str_r + shep_r + hb + br_r + ch_r).astype(np.float32)

    # ── Exact 350ms Climax Vacuum Silence (s0..s1 = pure 0.0) + Seamless Loop Head/Tail Taper ──
    s0 = int(round(t_sil0 * SR))
    s1 = int(round(t_sil1 * SR))
    fade = int(0.016 * SR)
    mute = np.ones(n_tot, dtype=np.float32)
    mute[max(0, s0 - fade) : s0] = np.linspace(1.0, 0.0, s0 - max(0, s0 - fade), dtype=np.float32)
    mute[s0:s1] = 0.0
    mute[s1 : min(n_tot, s1 + fade)] = np.linspace(0.0, 1.0, min(n_tot, s1 + fade) - s1, dtype=np.float32)
    mute[: int(0.18 * SR)] *= np.linspace(0.0, 1.0, int(0.18 * SR), dtype=np.float32)
    mute[-int(0.35 * SR) :] *= np.linspace(1.0, 0.0, int(0.35 * SR), dtype=np.float32)

    stereo = np.stack([L * mute, R * mute], axis=1)
    pk = float(np.max(np.abs(stereo))) or 1.0
    stereo *= 0.68 / pk
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(BGM_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"[BGM] Wrote Oppenheimer 3-act score with exact {(s1 - s0) / SR * 1000:.0f}ms silence ({s0 / SR:.2f}s..{s1 / SR:.2f}s) -> {BGM_WAV.name}", flush=True)
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm()
