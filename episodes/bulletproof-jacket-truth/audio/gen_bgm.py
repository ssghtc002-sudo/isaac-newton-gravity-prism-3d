"""
gen_bgm.py — V16 Bespoke 3-Act Tactical Forensic Thriller Score for
`episodes/bulletproof-jacket-truth/` ("How a Bulletproof Jacket Actually Works",
60 fps, 1800 frames, 30.000 s).

100% Zero-Clone Tactical Dark-Electronic / Hybrid-Percussion DNA:
  - Key & Tempo: D Phrygian / D minor @ 116 BPM (exact 58 beats / 232 16th-notes in 30.000 s)
  - Act 1 (0.00–10.00 s, Beats 1–2):
      Minimalist dark tactical sub-bass pulse (D1 = 36.71 Hz + D2 = 73.42 Hz),
      crisp dry rim/tick micro-percussion (16th-note ballistic clockwork tension),
      and sparse plucked muted-cello / dark synth ostinato (D3 - Eb3 - A2 - F3),
      punctuating `gun_fire` (0.97 s), `vest_hit_9mm` (3.30 s), and `kevlar_catch_start` (5.75 s).
  - Act 2 (10.00–21.25 s, Beats 3–5A):
      Eerie clinical low harmonic pad enters at 10.00 s (Beat 3 44 mm BFD reveal),
      with subtle clinical heartbeat sub accents at `bfd_slam_start` (11.58 s) &
      `rib_crack_peak` (12.58 s); escalates sharply at 15.00 s (Beat 4 $5 knife twist)
      with cold metallic off-beat percussion + pulsing dark sawtooth + rising filtered
      saw/string riser building relentless urgency toward 21.25 s.
  - MANDATORY CLIMAX TOTAL SILENCE DROP (21.25–21.62 s, exact 370 ms):
      Locked strictly to `C.EV["bgm_silence_start"]` (f=1275 -> 21.25 s) through
      `C.EV["bgm_resume"]` (f=1297 -> 21.62 s). Clean 12 ms raised-cosine fade to
      exact 0.000 digital silence applied POST-reverb and POST-EQ so zero tail leaks
      before the SiC ceramic Voronoi shatter Foley.
  - Act 3 (21.62–30.00 s, Beats 5B–6):
      Massive cinematic hybrid low-brass/bass resolution hit right on 21.62 s
      (wide stereo D1 + A1 + D2 chord + sub drop), authoritative hybrid groove through
      `uhmwpe_catch_peak` (23.17 s), transitioning cleanly at 25.50 s (`lab_finale_cut`)
      into a sleek resolved minimal pulse that crossfades cleanly across 29.60–30.00 s
      for a click-free, harmonically seamless loop back into 0.00 s.
  - Vocal-Pocket EQ Carve:
      -3.5 dB wide bell across 280–3400 Hz carved directly into the BGM stem before
      master sidechain ducking.
"""
from __future__ import annotations

import json
import math
import sys
import wave
from pathlib import Path

import numpy as np

try:
    from scipy import signal as _scipy_signal
except ImportError:
    _scipy_signal = None

try:
    import soundfile as _sf
except ImportError:
    _sf = None

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import jacket_contract as C  # noqa: E402

SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)
TOTAL_SAMPLES = int(round(DURATION_S * SR))  # Exact 1,440,000 samples (30.000 s)

# 116 BPM => 58.000 exact beats / 116 exact 8th-notes / 232 exact 16th-notes in 30.000 s!
BPM = 116.0
BEAT_S = 60.0 / BPM           # 0.517241379 s
EIGHTH_S = BEAT_S * 0.5       # 0.258620690 s
SIXTEENTH_S = BEAT_S * 0.25   # 0.129310345 s

# Exact fundamental frequencies for D Phrygian tactical bass anchor
D1_HZ = 36.708096   # MIDI 26 (D1)
A1_HZ = 55.000000   # MIDI 33 (A1)
D2_HZ = 73.416192   # MIDI 38 (D2)
EB2_HZ = 77.781746  # MIDI 39 (Eb2 — Phrygian b2)


# ── Core DSP & I/O Utilities (SciPy/SoundFile + Pure-NumPy Exact Fallbacks) ──

def _midi_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((float(midi) - 69.0) / 12.0))


def _ev_s(key: str) -> float:
    """Convert a `jacket_contract.EV` frame index into exact seconds."""
    return float(C.EV[key]) / float(C.FPS)


def _next_pow2(n: int) -> int:
    return 1 << (max(1, n - 1).bit_length())


def _butter_filter(
    sig: np.ndarray,
    btype: str,
    cutoff: float | tuple[float, float],
    order: int = 2,
) -> np.ndarray:
    """Zero-artifact Butterworth filter using SciPy SOS or exact FFT Butterworth fallback."""
    if _scipy_signal is not None:
        nyq = 0.5 * SR
        if isinstance(cutoff, (tuple, list)):
            wn: float | list[float] = [float(np.clip(c / nyq, 1e-4, 0.99)) for c in cutoff]
        else:
            wn = float(np.clip(cutoff / nyq, 1e-4, 0.99))
        sos = _scipy_signal.butter(order, wn, btype=btype, output="sos")
        return _scipy_signal.sosfilt(sos, sig.astype(np.float64), axis=0).astype(np.float32)

    # Pure-NumPy FFT Butterworth magnitude filter with linear zero-padding
    arr = sig.astype(np.float64, copy=False)
    n = arr.shape[0]
    pad = min(n, 4096)
    n_fft = _next_pow2(n + pad)
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / float(SR))
    eps = 1e-9
    p2 = 2.0 * float(order)

    if btype == "low":
        fc = float(cutoff)
        mag = 1.0 / np.sqrt(1.0 + (freqs / max(eps, fc)) ** p2)
    elif btype == "high":
        fc = float(cutoff)
        mag = np.where(freqs > 0.0, 1.0 / np.sqrt(1.0 + (fc / np.maximum(freqs, eps)) ** p2), 0.0)
    elif btype == "band":
        f_lo, f_hi = float(cutoff[0]), float(cutoff[1])
        h_hp = np.where(freqs > 0.0, 1.0 / np.sqrt(1.0 + (f_lo / np.maximum(freqs, eps)) ** p2), 0.0)
        h_lp = 1.0 / np.sqrt(1.0 + (freqs / max(eps, f_hi)) ** p2)
        mag = h_hp * h_lp
    else:
        raise ValueError(f"Unsupported btype: {btype}")

    spec = np.fft.rfft(arr, n=n_fft, axis=0)
    if arr.ndim == 2:
        spec *= mag[:, None]
    else:
        spec *= mag
    out = np.fft.irfft(spec, n=n_fft, axis=0)[:n]
    return out.astype(np.float32)


def _peaking_eq(st: np.ndarray, freq: float, q: float, gain_db: float) -> np.ndarray:
    """Exact RBJ Audio EQ Cookbook peaking bell filter (SciPy lfilter or exact FFT H(e^jw))."""
    a_lin = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq / float(SR)
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    norm = 1.0 + alpha / a_lin
    b = np.array([1.0 + alpha * a_lin, -2.0 * cw, 1.0 - alpha * a_lin], dtype=np.float64) / norm
    a = np.array([1.0, (-2.0 * cw) / norm, (1.0 - alpha / a_lin) / norm], dtype=np.float64)

    if _scipy_signal is not None:
        return _scipy_signal.lfilter(b, a, st.astype(np.float64), axis=0).astype(np.float32)

    # Exact complex transfer function evaluation in padded FFT domain (identical to lfilter)
    arr = st.astype(np.float64, copy=False)
    n = arr.shape[0]
    pad = min(n, 4096)
    n_fft = _next_pow2(n + pad)
    w = 2.0 * math.pi * np.fft.rfftfreq(n_fft, d=1.0)
    z1 = np.exp(-1j * w)
    z2 = z1 * z1
    h = (b[0] + b[1] * z1 + b[2] * z2) / (a[0] + a[1] * z1 + a[2] * z2)
    spec = np.fft.rfft(arr, n=n_fft, axis=0)
    if arr.ndim == 2:
        spec *= h[:, None]
    else:
        spec *= h
    return np.fft.irfft(spec, n=n_fft, axis=0)[:n].astype(np.float32)


def _add_stereo(
    bus: np.ndarray,
    ev: np.ndarray,
    start_s: float,
    pan: float = 0.0,
    gain: float = 1.0,
) -> None:
    """Mix a mono or stereo event into `bus` at exact sample offset."""
    if ev.ndim == 1:
        ang = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (math.pi / 4.0)
        ev_st = np.stack([ev * math.cos(ang), ev * math.sin(ang)], axis=-1).astype(np.float32)
    else:
        ev_st = ev.astype(np.float32, copy=False)

    idx = int(round(start_s * SR))
    if idx >= len(bus) or idx + len(ev_st) <= 0:
        return
    s0 = max(0, -idx)
    d0 = max(0, idx)
    n = min(len(ev_st) - s0, len(bus) - d0)
    if n > 0:
        bus[d0 : d0 + n] += ev_st[s0 : s0 + n] * float(gain)


def _tactical_room_reverb(st: np.ndarray, wet: float = 0.14, tight: bool = False) -> np.ndarray:
    """Cold, sleek concrete-lab / forensic scoring-room stereo diffusion reverb."""
    n = len(st)
    if tight:
        taps_l = [(11, 0.34), (23, 0.24), (41, 0.16), (67, 0.10)]
        taps_r = [(13, 0.33), (29, 0.23), (47, 0.15), (73, 0.09)]
        band = (260.0, 5600.0)
    else:
        taps_l = [(19, 0.34), (37, 0.26), (61, 0.20), (97, 0.14), (139, 0.10), (199, 0.06)]
        taps_r = [(23, 0.33), (43, 0.25), (71, 0.19), (107, 0.13), (151, 0.09), (211, 0.06)]
        band = (170.0, 4200.0)

    rev = np.zeros_like(st, dtype=np.float32)
    cross = 0.5 * (st[:, 0] + st[:, 1])
    for ms, g in taps_l:
        d = int(round(ms * 0.001 * SR))
        if d < n:
            rev[d:, 0] += (st[:-d, 0] * 0.68 + cross[:-d] * 0.32) * g
    for ms, g in taps_r:
        d = int(round(ms * 0.001 * SR))
        if d < n:
            rev[d:, 1] += (st[:-d, 1] * 0.68 + cross[:-d] * 0.32) * g

    rev = _butter_filter(rev, "band", band, order=2)
    return (st + rev * float(wet)).astype(np.float32)


def _write_wav_pcm16(path: Path, stereo: np.ndarray) -> None:
    if _sf is not None:
        _sf.write(str(path), stereo, SR, subtype="PCM_16")
        return
    pcm = np.clip(np.round(stereo.astype(np.float64) * 32767.0), -32768.0, 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def _read_wav_pcm16(path: Path) -> tuple[np.ndarray, int]:
    if _sf is not None:
        data, sr_rb = _sf.read(str(path), dtype="float32")
        return data, int(sr_rb)
    with wave.open(str(path), "rb") as wf:
        sr_rb = wf.getframerate()
        n_ch = wf.getnchannels()
        n_fr = wf.getnframes()
        raw = wf.readframes(n_fr)
    arr = np.frombuffer(raw, dtype="<i2").reshape(n_fr, n_ch).astype(np.float32) / 32768.0
    return arr, int(sr_rb)


# ── Bespoke Tactical Forensic Thriller Synthesizers ──────────────────────────

def _synth_rim_tick(rng: np.random.Generator, kind: str, accent: float) -> np.ndarray:
    """Dry ballistic-chronograph micro-percussion: tactical rim, high tick, or ghost click."""
    if kind == "rim":
        dur = 0.044
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        f1 = 1580.0 + float(rng.uniform(-22.0, 22.0))
        f2 = 2890.0 + float(rng.uniform(-35.0, 35.0))
        env = np.clip(t / 0.0007, 0.0, 1.0) * np.exp(-118.0 * t)
        tone = np.sin(2.0 * math.pi * f1 * t) * 0.62 + np.sin(2.0 * math.pi * f2 * t) * 0.38
        snap = rng.standard_normal(n).astype(np.float32) * np.exp(-320.0 * t)
        snap = _butter_filter(snap, "band", (2600.0, 7200.0), order=2) * 0.42
        y = (tone * env + snap) * float(accent)
    elif kind == "tick":
        dur = 0.032
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        nz = rng.standard_normal(n).astype(np.float32)
        env = np.clip(t / 0.0005, 0.0, 1.0) * np.exp(-175.0 * t)
        hi = _butter_filter(nz * env, "band", (6200.0, 11800.0), order=2)
        ping = np.sin(2.0 * math.pi * (4180.0 + float(rng.uniform(-40.0, 40.0))) * t) * np.exp(-210.0 * t) * 0.22
        y = (hi * 0.88 + ping) * float(accent)
    else:  # "ghost"
        dur = 0.026
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        nz = rng.standard_normal(n).astype(np.float32) * np.exp(-210.0 * t)
        y = _butter_filter(nz, "band", (1100.0, 3200.0), order=2) * (float(accent) * 0.55)
    return y.astype(np.float32)


def _synth_muted_ostinato_pluck(
    midi: float,
    dur_s: float,
    intensity: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Sparse plucked muted-cello / dark analog synth ostinato (D3 - Eb3 - A2 - F3)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)

    # Realistic plucked-string initial pitch snap (+16 cents decaying in 14 ms)
    pitch_mult = 1.0 + 0.0093 * np.exp(-75.0 * t)
    att = np.clip(t / 0.0045, 0.0, 1.0)
    rel = np.clip((dur_s - t) / 0.035, 0.0, 1.0)
    env_lo = att * rel * np.exp(-4.6 * t)
    env_mid = att * rel * np.exp(-9.5 * t)
    env_hi = att * rel * np.exp(-19.0 * t)

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    for det_c, pl, pr, ph0 in ((-5.5, 0.86, 0.24, 0.0), (0.0, 0.56, 0.56, 1.3), (+6.0, 0.24, 0.86, 2.7)):
        f = f0 * (2.0 ** (det_c / 1200.0)) * pitch_mult
        ph = ph0 + 2.0 * math.pi * np.cumsum(f, dtype=np.float64) / float(SR)
        voice = (
            np.sin(ph).astype(np.float32) * 0.56 * env_lo
            + np.sin(2.0 * ph).astype(np.float32) * (0.31 + 0.08 * intensity) * env_mid
            + np.sin(3.0 * ph).astype(np.float32) * (0.16 + 0.10 * intensity) * env_mid
            + np.sin(4.0 * ph).astype(np.float32) * (0.08 * (0.4 + intensity)) * env_hi
            + np.sin(5.0 * ph).astype(np.float32) * (0.04 * intensity) * env_hi
        )
        out_l += voice * pl
        out_r += voice * pr

    # Subtle damped wooden pluck transient (stereo decorrelated)
    click_l = rng.standard_normal(n).astype(np.float32) * np.exp(-260.0 * t)
    click_r = rng.standard_normal(n).astype(np.float32) * np.exp(-260.0 * t)
    click_st = _butter_filter(np.stack([click_l, click_r], axis=-1), "band", (1300.0, 3600.0), order=2)
    st = np.stack([out_l * 0.42, out_r * 0.42], axis=-1) + click_st * (0.09 + 0.06 * intensity)
    cutoff = 850.0 + 1450.0 * float(np.clip(intensity, 0.0, 1.0))
    st = _butter_filter(st, "low", cutoff, order=2)
    return st.astype(np.float32)


def _synth_sub_accent(freq_hz: float, dur_s: float = 0.42, punch: float = 0.8) -> np.ndarray:
    """Tight forensic sub-bass impact pulse with controlled harmonic weight."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f_inst = freq_hz * (1.0 + 0.85 * punch * np.exp(-32.0 * t))
    ph = 2.0 * math.pi * np.cumsum(f_inst, dtype=np.float64) / float(SR)
    env = np.clip(t / 0.004, 0.0, 1.0) * np.exp(-5.4 * t)
    y = (np.sin(ph).astype(np.float32) * 0.78 + np.sin(2.0 * ph).astype(np.float32) * 0.24) * env
    return np.tanh(y * 1.15).astype(np.float32)


def _synth_clinical_harmonic_pad(
    midis: list[float],
    dur_s: float,
    attack_s: float = 0.65,
    release_s: float = 0.65,
    eerie_shimmer: float = 0.35,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Eerie clinical low harmonic pad (cold hollow bowed-glass + forensic OR tension)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    att = np.clip(t / max(0.02, attack_s), 0.0, 1.0) ** 1.4
    rel = np.clip((dur_s - t) / max(0.02, release_s), 0.0, 1.0) ** 1.2
    breath_l = 0.85 + 0.15 * np.sin(2.0 * math.pi * 0.42 * t)
    breath_r = 0.85 + 0.15 * np.sin(2.0 * math.pi * 0.42 * t + 1.15)
    env_l = att * rel * breath_l
    env_r = att * rel * breath_r

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    inv_cnt = 1.0 / max(1.0, math.sqrt(len(midis)))

    for idx, m in enumerate(midis):
        f0 = _midi_hz(m)
        spread = 0.24 if m < 48 else 0.68
        pan_base = -spread if (idx % 2 == 0) else spread
        for v_i, (det_c, pan_off) in enumerate(((-8.0, -0.24), (0.0, 0.0), (+8.2, +0.24))):
            f = f0 * (2.0 ** (det_c / 1200.0))
            ph0 = 1.73 * (idx * 3 + v_i)
            ph = ph0 + 2.0 * math.pi * f * t + 0.0022 * (f / 4.2) * np.sin(2.0 * math.pi * 4.2 * t + v_i)
            # Hollow clinical odd-harmonic emphasis (1f + 3f + glassy 5f)
            voice = (
                np.sin(ph) * 0.60
                + np.sin(2.0 * ph) * 0.14
                + np.sin(3.0 * ph) * (0.20 + 0.12 * eerie_shimmer)
                + np.sin(5.0 * ph) * (0.08 * eerie_shimmer)
            ) * (0.36 * inv_cnt)
            ang = (float(np.clip(pan_base + pan_off, -0.92, 0.92)) + 1.0) * (math.pi / 4.0)
            out_l += voice * math.cos(ang)
            out_r += voice * math.sin(ang)

    st = np.stack([out_l * env_l, out_r * env_r], axis=-1)

    # Whisper-quiet decorrelated clinical air halo
    if rng is not None and eerie_shimmer > 0.05:
        air = rng.standard_normal((n, 2)).astype(np.float32)
        air = _butter_filter(air, "band", (2200.0, 4800.0), order=2)
        st += air * (np.stack([env_l, env_r], axis=-1) * 0.022 * eerie_shimmer)

    st = _butter_filter(st, "low", 3600.0, order=2)
    return st.astype(np.float32)


def _synth_metallic_perc(rng: np.random.Generator, variant: str, accent: float) -> np.ndarray:
    """Sharp metallic off-beat percussion for Beat 4 ($5 knife twist) & Beat 5A escalation."""
    if variant == "blade_clank":
        dur = 0.22
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        f0 = 760.0 + float(rng.uniform(-45.0, 55.0))
        # Inharmonic cold steel modal partials
        modes = (
            (1.00, 0.42, 24.0),
            (2.74, 0.34, 34.0),
            (4.19, 0.24, 48.0),
            (5.88, 0.16, 66.0),
            (8.31, 0.10, 92.0),
        )
        y = np.zeros(n, dtype=np.float32)
        for ratio, amp, dec in modes:
            y += np.sin(2.0 * math.pi * (f0 * ratio) * t) * np.exp(-dec * t) * amp
        strike = rng.standard_normal(n).astype(np.float32) * np.exp(-240.0 * t)
        strike = _butter_filter(strike, "band", (3400.0, 10500.0), order=2) * 0.38
        att = np.clip(t / 0.0012, 0.0, 1.0)
        return ((y + strike) * att * float(accent)).astype(np.float32)

    if variant == "industrial_snap":
        dur = 0.14
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        body = np.sin(2.0 * math.pi * 240.0 * t * (1.0 + 0.6 * np.exp(-65.0 * t))) * np.exp(-38.0 * t) * 0.48
        ring = np.sin(2.0 * math.pi * 1940.0 * t) * np.exp(-44.0 * t) * 0.22
        nz = rng.standard_normal(n).astype(np.float32) * np.exp(-54.0 * t)
        nz = _butter_filter(nz, "band", (2200.0, 8800.0), order=2) * 0.65
        att = np.clip(t / 0.0008, 0.0, 1.0)
        return (np.tanh((body + ring + nz) * 1.25) * att * float(accent)).astype(np.float32)

    # "tactical_kick"
    dur = 0.26
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f_inst = 42.0 * (1.0 + 2.4 * np.exp(-46.0 * t))
    ph = 2.0 * math.pi * np.cumsum(f_inst, dtype=np.float64) / float(SR)
    body = np.sin(ph).astype(np.float32) * np.exp(-10.5 * t)
    click = rng.standard_normal(n).astype(np.float32) * np.exp(-220.0 * t)
    click = _butter_filter(click, "band", (800.0, 3800.0), order=2) * 0.25
    att = np.clip(t / 0.0015, 0.0, 1.0)
    return (np.tanh((body * 0.95 + click) * 1.25) * att * float(accent)).astype(np.float32)


def _synth_pulsing_saw_bed(dur_s: float, start_s: float) -> np.ndarray:
    """Escalating Beat 4–5A dark filtered Phrygian sawtooth pulse (15.00 s -> 21.24 s)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = np.clip(t / max(0.05, dur_s), 0.0, 1.0)

    # 16th-note dark sidechain pump synced to global 116 BPM phase
    phase_16 = ((t + start_s) / SIXTEENTH_S) % 1.0
    gate = (0.35 + 0.65 * np.clip(phase_16 / 0.16, 0.0, 1.0) * np.exp(-1.8 * phase_16)).astype(np.float32)

    # Wide-stereo Phrygian tension voices: D2 (38), D3 (50), Eb3 (51) with distinct initial phases
    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    voices = [
        (38.0, -9.0, 0.80, 0.34, 0.42, 0.3),
        (38.0, +9.0, 0.34, 0.80, 0.42, 2.1),
        (50.0, -12.5, 0.92, 0.16, 0.32, 1.2),
        (50.0, +12.5, 0.16, 0.92, 0.32, 3.8),
        (51.0, -7.5, 0.88, 0.20, 0.24, 2.6),  # Eb3 Phrygian tension!
        (51.0, +7.5, 0.20, 0.88, 0.24, 5.0),
    ]
    for midi, det_c, pl, pr, wt, ph0 in voices:
        f = _midi_hz(midi) * (2.0 ** (det_c / 1200.0))
        ph = ph0 + 2.0 * math.pi * f * t
        saw = np.zeros(n, dtype=np.float32)
        for k in range(1, 9):
            saw += ((-1.0) ** (k + 1)) * np.sin(k * ph) * (1.0 / float(k))
        saw *= 0.56 * wt
        out_l += saw * pl
        out_r += saw * pr

    raw = np.stack([out_l, out_r], axis=-1) * gate[:, None]

    # Smooth 3-band progressive filter opening across 15.0 s -> 21.24 s
    lo = _butter_filter(raw, "low", 520.0, order=2)
    mid = _butter_filter(raw, "band", (450.0, 1900.0), order=2)
    hi = _butter_filter(raw, "band", (1600.0, 5200.0), order=2)
    w_lo = 0.85 - 0.25 * u
    w_mid = 0.25 + 0.75 * (u ** 1.15)
    w_hi = 0.08 + 0.85 * (u ** 1.85)
    st = lo * w_lo[:, None] + mid * w_mid[:, None] + hi * w_hi[:, None]

    env = np.clip(t / 0.35, 0.0, 1.0) * (0.42 + 0.58 * (u ** 1.3)) * np.clip((dur_s - t) / 0.015, 0.0, 1.0)
    return (np.tanh(st * 1.15) * env[:, None]).astype(np.float32)


def _synth_saw_string_riser(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """Relentless filtered saw + bowed string tension riser peaking into 21.25 s drop."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = np.clip(t / max(0.05, dur_s), 0.0, 1.0)
    ramp = (u ** 2.10) * np.clip((dur_s - t) / 0.010, 0.0, 1.0)

    # Gliding wide-stereo detuned saw + tense Phrygian string cluster (D2->D4, A2->A4, Eb3->D5)
    f_saw1 = _midi_hz(38.0) * (2.0 ** (2.0 * (u ** 1.45)))
    f_saw2 = _midi_hz(45.0) * (2.0 ** (2.0 * (u ** 1.45)))
    f_str = _midi_hz(51.0) * (2.0 ** (1.92 * (u ** 1.35)))  # Eb3 gliding up to razor D5!

    ph1 = 2.0 * math.pi * np.cumsum(f_saw1, dtype=np.float64) / float(SR)
    ph2 = 2.0 * math.pi * np.cumsum(f_saw2, dtype=np.float64) / float(SR)
    ph3 = 2.0 * math.pi * np.cumsum(f_str, dtype=np.float64) / float(SR)

    def _saw_harm(ph: np.ndarray, scale_det: float = 1.0, ph0: float = 0.0) -> np.ndarray:
        p = ph0 + ph * scale_det
        return (
            np.sin(p) * 0.50
            - np.sin(2.0 * p) * 0.26
            + np.sin(3.0 * p) * 0.16
            - np.sin(4.0 * p) * 0.10
            + np.sin(5.0 * p) * 0.06
        ).astype(np.float32)

    s_l = _saw_harm(ph1, 0.994, 0.0) * 0.36 + _saw_harm(ph2, 1.006, 1.1) * 0.32 + _saw_harm(ph3, 0.996, 2.3) * 0.32
    s_r = _saw_harm(ph1, 1.006, 2.4) * 0.36 + _saw_harm(ph2, 0.994, 3.9) * 0.32 + _saw_harm(ph3, 1.004, 0.7) * 0.32
    tone_st = np.stack([s_l, s_r], axis=-1)

    # Progressive bandpass sweep on both saw/strings and decorrelated metallic air wash
    t_lo = _butter_filter(tone_st, "low", 900.0, order=2)
    t_hi = _butter_filter(tone_st, "band", (800.0, 6800.0), order=2)
    tone_swept = t_lo * (1.0 - 0.45 * u)[:, None] + t_hi * (0.20 + 0.95 * (u ** 1.6))[:, None]

    nz = rng.standard_normal((n, 2)).astype(np.float32)
    nz_mid = _butter_filter(nz, "band", (650.0, 2600.0), order=2)
    nz_hi = _butter_filter(nz, "band", (2400.0, 8600.0), order=2)
    nz_sweep = nz_mid * (np.sin(math.pi * u) * 0.36)[:, None] + nz_hi * ((u ** 2.0) * 0.54)[:, None]

    # Rising sub tension sweep (D1 -> D2)
    f_sub = D1_HZ * (1.0 + 1.0 * (u ** 2.1))
    ph_sub = 2.0 * math.pi * np.cumsum(f_sub, dtype=np.float64) / float(SR)
    sub = np.sin(ph_sub).astype(np.float32) * 0.40

    st = tone_swept * 0.60 + nz_sweep * 0.48 + np.stack([sub, sub], axis=-1)
    return (np.tanh(st * 1.15) * ramp[:, None]).astype(np.float32)


def _synth_hybrid_brass_hit(rng: np.random.Generator, dur_s: float = 2.85) -> np.ndarray:
    """Massive cinematic hybrid low-brass / bass resolution hit on 21.62 s (wide D1 + A1 + D2)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)

    # 1) Seismic center-locked sub-drop boom settling onto D1 (36.71 Hz) + A1 (55.0 Hz) + D2 (73.42 Hz)
    f_drop = D1_HZ * (1.0 + 1.70 * np.exp(-20.0 * t))
    ph_drop = 2.0 * math.pi * np.cumsum(f_drop, dtype=np.float64) / float(SR)
    sub_att = np.clip(t / 0.008, 0.0, 1.0)
    sub_core = (
        np.sin(ph_drop).astype(np.float32) * 0.58 * np.exp(-0.95 * t)
        + np.sin(2.0 * math.pi * A1_HZ * t) * 0.34 * np.exp(-1.05 * t)
        + np.sin(2.0 * math.pi * D2_HZ * t) * 0.36 * np.exp(-1.00 * t)
    ) * sub_att

    # 2) Wide stereo hybrid low-brass braam chord (D1, A1, D2, A2, D3, A3) with decorrelated ensemble phases
    brass_env = np.clip(t / 0.018, 0.0, 1.0) * np.exp(-0.76 * t) * np.clip((dur_s - t) / 0.42, 0.0, 1.0)
    bright_env = np.clip(t / 0.024, 0.0, 1.0) * np.exp(-1.55 * t)

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    chord_notes = [
        (26.0, 0.14, 0.46),  # D1
        (33.0, 0.34, 0.46),  # A1
        (38.0, 0.52, 0.50),  # D2
        (45.0, 0.68, 0.40),  # A2
        (50.0, 0.80, 0.36),  # D3
        (57.0, 0.88, 0.24),  # A3
    ]
    for idx, (midi, spread, weight) in enumerate(chord_notes):
        f0 = _midi_hz(midi)
        p_sign = -1.0 if (idx % 2 == 0) else 1.0
        for v_i, (det_c, p_off) in enumerate(((-12.5, -0.26), (-5.0, -0.10), (0.0, 0.0), (+5.0, +0.10), (+12.5, +0.26))):
            f = f0 * (2.0 ** (det_c / 1200.0))
            ph0 = 0.0 if (midi <= 26.0 and v_i == 2) else 1.47 * (idx * 5 + v_i)
            ph = ph0 + 2.0 * math.pi * f * t
            voice = (
                np.sin(ph) * 0.46
                + np.sin(2.0 * ph) * 0.28
                + np.sin(3.0 * ph) * (0.18 + 0.14 * bright_env)
                + np.sin(4.0 * ph) * (0.10 + 0.12 * bright_env)
                + np.sin(5.0 * ph) * (0.06 * bright_env)
                + np.sin(6.0 * ph) * (0.04 * bright_env)
            ) * (0.20 * weight)
            pan = float(np.clip(p_sign * spread + p_off, -0.94, 0.94))
            ang = (pan + 1.0) * (math.pi / 4.0)
            out_l += voice * math.cos(ang)
            out_r += voice * math.sin(ang)

    brass_st = np.stack([out_l, out_r], axis=-1) * brass_env[:, None]
    brass_st = _butter_filter(brass_st, "low", 4400.0, order=2)

    # 3) Dark metallic shatter-accent transient wash (delayed 4 ms so it pops cleanly post fade-in)
    cym = rng.standard_normal((n, 2)).astype(np.float32)
    cym = _butter_filter(cym, "band", (2800.0, 9600.0), order=2)
    cym_env = np.clip((t - 0.004) / 0.010, 0.0, 1.0) * np.exp(-2.2 * np.maximum(0.0, t - 0.004))
    cym *= cym_env[:, None] * 0.20

    st = np.stack([sub_core, sub_core], axis=-1) * 0.66 + brass_st * 1.12 + cym
    return np.tanh(st * 1.18).astype(np.float32)


def _synth_hybrid_chord(
    midis: list[float],
    dur_s: float,
    attack_s: float = 0.25,
    release_s: float = 0.45,
    brass_amt: float = 0.55,
    cutoff_hz: float = 2800.0,
) -> np.ndarray:
    """Wide-stereo dark cinematic synth-brass / string sustain for Act 3."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    att = np.clip(t / max(0.015, attack_s), 0.0, 1.0) ** 1.25
    rel = np.clip((dur_s - t) / max(0.02, release_s), 0.0, 1.0) ** 1.15
    env = att * rel

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    inv_cnt = 1.0 / max(1.0, math.sqrt(len(midis)))

    for idx, m in enumerate(midis):
        f0 = _midi_hz(m)
        spread = 0.22 if m < 45 else 0.72
        pan_base = -spread if (idx % 2 == 0) else spread
        for v_i, (det_c, p_off) in enumerate(((-9.0, -0.22), (0.0, 0.0), (+9.0, +0.22))):
            f = f0 * (2.0 ** (det_c / 1200.0))
            ph0 = 1.91 * (idx * 3 + v_i)
            ph = ph0 + 2.0 * math.pi * f * t + 0.0016 * (f / 4.8) * np.sin(2.0 * math.pi * 4.8 * t + v_i)
            v = (
                np.sin(ph) * 0.54
                + np.sin(2.0 * ph) * (0.26 + 0.10 * brass_amt)
                + np.sin(3.0 * ph) * (0.14 + 0.12 * brass_amt)
                + np.sin(4.0 * ph) * (0.07 * brass_amt)
                + np.sin(5.0 * ph) * (0.04 * brass_amt)
            ) * (0.35 * inv_cnt)
            ang = (float(np.clip(pan_base + p_off, -0.92, 0.92)) + 1.0) * (math.pi / 4.0)
            out_l += v * math.cos(ang)
            out_r += v * math.sin(ang)

    st = np.stack([out_l, out_r], axis=-1) * env[:, None]
    return _butter_filter(st, "low", cutoff_hz, order=2).astype(np.float32)


# ── Full 3-Act Tactical Forensic Thriller Composition ────────────────────────

def _build_minimal_sub_pulse(t_arr: np.ndarray, phase_offset_s: float = 0.0) -> np.ndarray:
    """Core D1 (36.71 Hz) + D2 (73.42 Hz) 116 BPM tactical sub-bass pulse waveform."""
    tp = t_arr - phase_offset_s
    # Sleek 8th-note tactical breathing pulse locked to 116 BPM
    beat_phase = (t_arr / BEAT_S) % 1.0
    pulse_lfo = (0.64 + 0.36 * np.exp(-3.4 * beat_phase)).astype(np.float32)
    wave_sub = (
        np.sin(2.0 * math.pi * D1_HZ * tp) * 0.64
        + np.sin(2.0 * math.pi * D2_HZ * tp) * 0.36
    ).astype(np.float32) * pulse_lfo
    return wave_sub


def compose_bgm_array(sil_start: float, sil_end: float) -> np.ndarray:
    """Compose the full 30.000 s (1,440,000 samples) 48 kHz stereo tactical thriller BGM."""
    rng = np.random.default_rng(2026116)  # Deterministic episode seed (116 BPM)

    t_all = np.arange(TOTAL_SAMPLES, dtype=np.float64) / float(SR)
    t_f32 = t_all.astype(np.float32)

    # Separate buses: dry mono sub, wet synth/hybrid stage, tight-room percussion
    sub_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    synth_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    perc_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    # Exact contract event timestamps (seconds)
    t_gun_fire = _ev_s("gun_fire")              # 0.967 s
    t_vest_hit = _ev_s("vest_hit_9mm")          # 3.300 s
    t_kevlar_catch = _ev_s("kevlar_catch_start")  # 5.750 s
    t_mushroom_peak = _ev_s("bullet_mushroom_peak")  # 7.750 s
    t_rehook = _ev_s("rehook_cut")              # 10.017 s
    t_bfd_slam = _ev_s("bfd_slam_start")        # 11.583 s
    t_rib_crack = _ev_s("rib_crack_peak")       # 12.583 s
    t_knife_cut = _ev_s("knife_reveal_cut")     # 15.017 s
    t_knife_touch = _ev_s("knife_touch")        # 16.083 s
    t_fiber_slice = _ev_s("fiber_slice_through")  # 17.333 s
    t_knife_exit = _ev_s("knife_full_exit")     # 18.667 s
    t_rifle_cut = _ev_s("rifle_cut")            # 20.017 s
    t_uhmwpe_peak = _ev_s("uhmwpe_catch_peak")  # 23.167 s
    t_lab_finale = _ev_s("lab_finale_cut")      # 25.517 s
    t_loop_whip = _ev_s("loop_whip_start")      # 29.250 s

    # ── LAYER 1: Tactical Dark Sub-Bass Pulse (D1 = 36.71 Hz + D2 = 73.42 Hz) ─
    # Continuous 116 BPM pulsing D1/D2 sub engine with Act-specific dynamic contour
    base_sub = _build_minimal_sub_pulse(t_all, phase_offset_s=0.0)
    sub_env = np.full(TOTAL_SAMPLES, 0.30, dtype=np.float32)

    m_b2 = (t_all >= 5.0) & (t_all < 10.0)
    sub_env[m_b2] = np.linspace(0.30, 0.38, int(np.sum(m_b2)), dtype=np.float32)
    m_b3 = (t_all >= 10.0) & (t_all < 15.0)
    sub_env[m_b3] = np.linspace(0.38, 0.44, int(np.sum(m_b3)), dtype=np.float32)
    m_b4 = (t_all >= 15.0) & (t_all < sil_start)
    sub_env[m_b4] = np.linspace(0.45, 0.56, int(np.sum(m_b4)), dtype=np.float32)
    m_b5b = (t_all >= sil_end) & (t_all < 25.50)
    sub_env[m_b5b] = np.linspace(0.48, 0.36, int(np.sum(m_b5b)), dtype=np.float32)
    m_b6 = t_all >= 25.50
    sub_env[m_b6] = np.linspace(0.34, 0.30, int(np.sum(m_b6)), dtype=np.float32)

    # Add subtle Phrygian Eb2 bass grit pulse during Beat 4 knife tension (15.0..20.0s)
    eb_grit = np.zeros(TOTAL_SAMPLES, dtype=np.float32)
    m_knife = (t_all >= 15.0) & (t_all < 20.0)
    t_kn = t_all[m_knife]
    # Pulsing off-beat Phrygian grit on 8th-note subdivisions
    eb_gate = ((((t_kn / EIGHTH_S).astype(np.int64)) % 4) == 3).astype(np.float32)
    eb_grit[m_knife] = (
        np.sin(2.0 * math.pi * EB2_HZ * t_kn).astype(np.float32) * 0.16 * eb_gate
    )

    sub_mono = base_sub * sub_env + eb_grit
    sub_bus[:, 0] += sub_mono
    sub_bus[:, 1] += sub_mono

    # Contract-synced sub-bass tactical accents (locked to C.EV ±1f)
    _add_stereo(sub_bus, _synth_sub_accent(D1_HZ, dur_s=0.38, punch=0.75), t_gun_fire, pan=0.0, gain=0.28)
    _add_stereo(sub_bus, _synth_sub_accent(D1_HZ, dur_s=0.46, punch=0.95), t_vest_hit, pan=0.0, gain=0.36)
    _add_stereo(sub_bus, _synth_sub_accent(D2_HZ * 0.5, dur_s=0.45, punch=0.55), t_mushroom_peak, pan=0.0, gain=0.22)
    # Beat 3 clinical heartbeat double-throb around 44mm BFD crater & rib crack
    _add_stereo(sub_bus, _synth_sub_accent(D1_HZ, dur_s=0.38, punch=0.85), t_bfd_slam, pan=0.0, gain=0.32)
    _add_stereo(sub_bus, _synth_sub_accent(D1_HZ, dur_s=0.52, punch=1.00), t_rib_crack, pan=0.0, gain=0.42)

    # ── LAYER 2: Crisp Dry Rim / Tick 16th-Note Clockwork Micro-Percussion ───
    # Exact 232 16th-notes over 30.000 s (step 232 == 30.000 s == step 0!)
    n_sixteenths = int(round(DURATION_S / SIXTEENTH_S))
    for step in range(n_sixteenths):
        t_step = step * SIXTEENTH_S
        if sil_start - 0.04 <= t_step < sil_end:
            continue

        pos = step % 4
        bar_step = step % 16

        # Crisp tactical pattern: dry rim on 0 & syncopated 6/10, razor ticks on 16ths
        if pos == 0:
            kind = "rim"
            accent = 1.00 if (bar_step in (0, 8)) else 0.78
        elif bar_step in (6, 14):
            kind = "rim"
            accent = 0.68
        elif pos == 2:
            kind = "tick"
            accent = 0.72
        else:
            kind = "tick" if (step % 2 == 1 and t_step >= 2.0) else "ghost"
            accent = 0.44

        pan = -0.26 if (step % 2 == 0) else +0.26

        if t_step < 5.0:
            gain = 0.19 * accent
        elif t_step < 10.0:
            gain = 0.23 * accent
        elif t_step < 15.0:
            gain = 0.24 * accent
        elif t_step < sil_start:
            u = (t_step - 15.0) / max(0.1, sil_start - 15.0)
            gain = (0.26 + 0.14 * u) * accent
        elif t_step < 25.50:
            gain = 0.27 * accent
        else:
            # Sleek resolved minimal pulse in Beat 6 returning seamlessly to Act 1 level
            u_b6 = (t_step - 25.50) / 4.50
            gain = (0.14 + 0.05 * u_b6) * accent

        ev_p = _synth_rim_tick(rng, kind=kind, accent=1.0)
        _add_stereo(perc_bus, ev_p, t_step, pan=pan, gain=gain)

    # ── LAYER 3: Sparse Plucked Muted-Cello / Synth Ostinato (D3-Eb3-A2-F3) ──
    # Exact D Phrygian motif requested: D3 (50) - Eb3 (51) - A2 (45) - F3 (53)
    # Act 1 Beat 1: sparse haunting 4-note cell leaving wide vocal air;
    # Act 1 Beat 2 & Act 2 Beat 3: tighter hypnotic pulse with dark octave doubling;
    # Beat 6: brief resolved echo before looping cleanly back into Beat 1!
    motif_phrygian = [50.0, 51.0, 45.0, 53.0]  # D3, Eb3, A2, F3
    n_eighths = int(round(DURATION_S / EIGHTH_S))  # 116 exact 8th notes

    # Sparse rhythmic placements inside each 8-eighth bar (1 = play next motif note)
    b1_slots = {0, 3, 5, 6}               # Sparse, syncopated tactical hook
    b2_slots = {0, 2, 3, 5, 6, 7}         # Tighter Kevlar-web tension
    b3_slots = {0, 2, 4, 6, 7}            # Clinical haunting pulse under BFD pad
    b4_slots = {0, 1, 2, 3, 4, 5, 6, 7}   # Driving Phrygian 8ths under knife twist

    motif_ptr = 0
    for idx in range(n_eighths):
        t_note = idx * EIGHTH_S
        if t_note >= sil_start - 0.08:
            break
        slot = idx % 8

        if t_note < 5.0:
            if t_note < 0.20 or slot not in b1_slots:
                continue
            intensity = 0.34
            gain = 0.30 if slot == 0 else 0.22
            dur_n = BEAT_S * 0.85
        elif t_note < 10.0:
            if slot not in b2_slots:
                continue
            intensity = 0.52 if t_note >= t_kevlar_catch else 0.42
            gain = 0.35 if (slot in (0, 3)) else 0.25
            dur_n = EIGHTH_S * 1.15
        elif t_note < 15.0:
            if slot not in b3_slots:
                continue
            intensity = 0.46
            gain = 0.29 if slot == 0 else 0.21
            dur_n = EIGHTH_S * 1.25
        else:
            if slot not in b4_slots:
                continue
            u4 = float(np.clip((t_note - 15.0) / 6.0, 0.0, 1.0))
            intensity = 0.68 + 0.28 * u4
            gain = (0.34 + 0.10 * u4) if (slot % 2 == 0) else (0.24 + 0.08 * u4)
            dur_n = EIGHTH_S * 0.92

        midi_note = motif_phrygian[motif_ptr % 4]
        motif_ptr += 1

        pluck = _synth_muted_ostinato_pluck(midi_note, dur_s=dur_n, intensity=intensity, rng=rng)
        _add_stereo(synth_bus, pluck, t_note, gain=gain)

        # Dark low-octave reinforcement on bar downbeats (Beat 2–4)
        if t_note >= 5.0 and slot == 0:
            low_p = _synth_muted_ostinato_pluck(midi_note - 12.0, dur_s=BEAT_S * 0.95, intensity=intensity * 0.65, rng=rng)
            _add_stereo(synth_bus, low_p, t_note, gain=gain * 0.52)

    # Sparse sleek minimal pluck echo in Beat 6 (25.50..29.40 s) leading naturally back to D3
    b6_echo_notes = [
        (25.862, 50.0, 0.52, 0.24),  # D3
        (26.379, 45.0, 0.50, 0.20),  # A2
        (27.414, 50.0, 0.50, 0.22),  # D3
        (27.931, 53.0, 0.48, 0.19),  # F3
        (28.448, 45.0, 0.52, 0.20),  # A2
        (28.966, 50.0, 0.58, 0.22),  # D3 -> settles cleanly on tonic before 29.6s crossfade
    ]
    for st_s, m_n, d_n, gn in b6_echo_notes:
        pl_b6 = _synth_muted_ostinato_pluck(m_n, dur_s=d_n, intensity=0.30, rng=rng)
        _add_stereo(synth_bus, pl_b6, st_s, gain=gn)

    # Subtle Act 1 dark forensic room drone whisper (Beats 1–2, low & non-intrusive)
    pad_act1 = _synth_clinical_harmonic_pad(
        [38.0, 45.0, 50.0], dur_s=9.80, attack_s=0.80, release_s=0.70, eerie_shimmer=0.12, rng=rng
    )
    _add_stereo(synth_bus, pad_act1, 0.25, gain=0.14)

    # ── LAYER 4: Act 2 Eerie Clinical Low Harmonic Pad (10.00 s – 21.24 s) ───
    # Enters cleanly at 10.00 s (Beat 3 44mm BFD reveal), shifting darker at 15.00 s!
    t_pad_start = min(10.00, t_rehook)
    pad_b3_a = _synth_clinical_harmonic_pad(
        [38.0, 45.0, 50.0, 51.0], dur_s=3.10, attack_s=0.50, release_s=0.65, eerie_shimmer=0.45, rng=rng
    )  # D2 + A2 + D3 + Eb3 (eerie Phrygian rub!)
    _add_stereo(synth_bus, pad_b3_a, t_pad_start, gain=0.34)

    pad_b3_b = _synth_clinical_harmonic_pad(
        [38.0, 46.0, 51.0, 53.0], dur_s=2.75, attack_s=0.45, release_s=0.60, eerie_shimmer=0.58, rng=rng
    )  # D2 + Bb2 + Eb3 + F3 (rib-crack clinical dread)
    _add_stereo(synth_bus, pad_b3_b, 12.45, gain=0.38)

    pad_b4 = _synth_clinical_harmonic_pad(
        [38.0, 45.0, 51.0, 57.0], dur_s=6.15, attack_s=0.35, release_s=0.20, eerie_shimmer=0.62, rng=rng
    )  # Sustained menacing Phrygian tension across knife twist into rifle cut
    _add_stereo(synth_bus, pad_b4, 15.00, gain=0.32)

    # ── LAYER 5: Act 2 Escalation @ 15.00 s — Metallic Off-Beat Percussion ───
    # Sharp steel off-beat clanks + industrial rim snaps + tactical kicks (15.00 s -> 21.22 s)
    t_esc_start = min(15.00, t_knife_cut)
    beat_start_idx = int(math.ceil(t_esc_start / BEAT_S))
    beat_end_idx = int(math.floor((sil_start - 0.12) / BEAT_S))
    for b_idx in range(beat_start_idx, beat_end_idx + 1):
        t_b = b_idx * BEAT_S
        u_esc = float(np.clip((t_b - 15.0) / max(0.1, sil_start - 15.0), 0.0, 1.0))

        # Grounded tactical kick on downbeats
        if b_idx % 2 == 0:
            _add_stereo(
                perc_bus,
                _synth_metallic_perc(rng, "tactical_kick", accent=0.85 + 0.25 * u_esc),
                t_b,
                pan=0.0,
                gain=0.40,
            )

        # Sharp metallic off-beat blade clank on the `+` (off-beat eighth!)
        t_off = t_b + EIGHTH_S
        if t_off < sil_start - 0.06:
            pan_m = -0.42 if (b_idx % 2 == 0) else +0.42
            _add_stereo(
                perc_bus,
                _synth_metallic_perc(rng, "blade_clank", accent=0.72 + 0.35 * u_esc),
                t_off,
                pan=pan_m,
                gain=0.29 + 0.12 * u_esc,
            )

        # Industrial metallic snap on backbeats (odd beats) + syncopated 16th anticipation
        if b_idx % 2 == 1:
            _add_stereo(
                perc_bus,
                _synth_metallic_perc(rng, "industrial_snap", accent=0.85 + 0.20 * u_esc),
                t_b,
                pan=+0.15 if (b_idx % 4 == 1) else -0.15,
                gain=0.34 + 0.10 * u_esc,
            )
            t_sync = t_b + 3.0 * SIXTEENTH_S
            if t_sync < sil_start - 0.08:
                _add_stereo(
                    perc_bus,
                    _synth_metallic_perc(rng, "blade_clank", accent=0.58 + 0.25 * u_esc),
                    t_sync,
                    pan=-0.34,
                    gain=0.22 + 0.08 * u_esc,
                )

    # Extra contract-synced razor accents right on the knife milestones (`C.EV`)
    _add_stereo(perc_bus, _synth_metallic_perc(rng, "blade_clank", 1.0), t_knife_touch, pan=-0.30, gain=0.32)
    _add_stereo(perc_bus, _synth_metallic_perc(rng, "industrial_snap", 1.05), t_fiber_slice, pan=+0.25, gain=0.38)
    _add_stereo(perc_bus, _synth_metallic_perc(rng, "blade_clank", 1.10), t_knife_exit, pan=+0.38, gain=0.34)

    # Accelerating metallic tactical roll in Beat 5A (`rifle_cut` 20.02 s -> 21.22 s)
    t_roll = t_rifle_cut
    while t_roll < sil_start - 0.025:
        u_r = float(np.clip((t_roll - t_rifle_cut) / max(0.1, (sil_start - 0.025) - t_rifle_cut), 0.0, 1.0))
        variant_r = "industrial_snap" if (u_r > 0.55) else "blade_clank"
        pan_r = -0.32 if (int(round(t_roll * 24.0)) % 2 == 0) else +0.32
        _add_stereo(
            perc_bus,
            _synth_metallic_perc(rng, variant_r, accent=0.55 + 0.55 * (u_r ** 1.4)),
            t_roll,
            pan=pan_r,
            gain=0.24 + 0.24 * (u_r ** 1.5),
        )
        t_roll += max(0.056, SIXTEENTH_S * (1.0 - 0.54 * u_r))

    # ── LAYER 6: Act 2 Escalating Filtered Saw Bed & Relentless Riser ────────
    # Dark pulsing filtered sawtooth drives Beat 4 -> Beat 5A (15.00 s -> 21.24 s)
    saw_dur = max(0.5, (sil_start - 0.01) - 15.00)
    saw_bed = _synth_pulsing_saw_bed(dur_s=saw_dur, start_s=15.00)
    _add_stereo(synth_bus, saw_bed, 15.00, gain=0.34)

    # Massive rising filtered saw + string glissando riser peaking hard into 21.24 s!
    riser_start = 18.45
    riser_dur = max(0.5, (sil_start - 0.01) - riser_start)
    riser = _synth_saw_string_riser(rng, dur_s=riser_dur)
    _add_stereo(synth_bus, riser, riser_start, gain=0.64)

    # ── LAYER 7: Act 3 Massive Hybrid Low-Brass / Bass Resolution Hit (21.62 s) ─
    # Wide stereo D1 + A1 + D2 hybrid low-brass/bass explosion right on `bgm_resume`!
    climax_hit = _synth_hybrid_brass_hit(rng, dur_s=2.95)
    _add_stereo(synth_bus, climax_hit, sil_end, gain=0.64)
    _add_stereo(perc_bus, _synth_metallic_perc(rng, "tactical_kick", accent=1.10), sil_end, pan=0.0, gain=0.48)

    # Authoritative Beat 5B hybrid chord progression (resolving Phrygian Eb into bold D minor)
    act3_chords = [
        # (start_s, dur_s, midis, brass_amt, cutoff_hz, gain)
        (sil_end + 0.05, 1.75, [26.0, 33.0, 38.0, 45.0, 50.0, 53.0, 62.0], 0.80, 3400.0, 0.42),  # Dm (wide power)
        (t_uhmwpe_peak - 0.08, 1.38, [34.0, 38.0, 45.0, 50.0, 53.0, 57.0], 0.68, 3200.0, 0.40),  # Bbmaj7/D (UHMWPE catch!)
        (24.38, 1.32, [36.0, 43.0, 48.0, 50.0, 55.0, 62.0], 0.56, 3000.0, 0.36),                 # Cadd9 -> resolves cleanly into Beat 6
    ]
    for st_s, d_s, midis, b_amt, cut_hz, gn in act3_chords:
        ch = _synth_hybrid_chord(midis, dur_s=d_s, attack_s=0.18, release_s=0.38, brass_amt=b_amt, cutoff_hz=cut_hz)
        _add_stereo(synth_bus, ch, st_s, gain=gn)

    # Authoritative half-time Beat 5B tactical percussion (`21.62 s .. 25.45 s`)
    t_g = sil_end + BEAT_S
    g_idx = 1
    while t_g < 25.40:
        if g_idx % 2 == 0:
            _add_stereo(perc_bus, _synth_metallic_perc(rng, "tactical_kick", 0.95), t_g, pan=0.0, gain=0.40)
        else:
            _add_stereo(perc_bus, _synth_metallic_perc(rng, "industrial_snap", 0.78), t_g, pan=0.18, gain=0.28)
        t_g += BEAT_S
        g_idx += 1

    # ── LAYER 8: Beat 6 Sleek Resolved Minimal Pad (25.50–29.75 s) ───────────
    # Transitions cleanly at `lab_finale_cut` (25.50 s) into a sleek resolved open Dm9/D5 air
    t_b6_start = min(25.50, t_lab_finale)
    pad_b6 = _synth_hybrid_chord(
        [38.0, 45.0, 50.0, 52.0, 57.0],  # D2 + A2 + D3 + E3 + A3 (sleek open Dsus2/D5 resolve)
        dur_s=max(1.5, (t_loop_whip + 0.55) - t_b6_start),
        attack_s=0.30,
        release_s=0.95,
        brass_amt=0.18,
        cutoff_hz=1800.0,
    )
    _add_stereo(synth_bus, pad_b6, t_b6_start, gain=0.28)
    # Soft grounded finale pulse right at 25.50 s
    _add_stereo(sub_bus, _synth_sub_accent(D1_HZ, dur_s=0.48, punch=0.55), t_b6_start, pan=0.0, gain=0.26)

    # ── Bus Cohesion, Stereo Ping-Pong Depth, Room Reverb & Vocal-Pocket EQ ──
    # Subtle 116 BPM tempo-locked stereo micro-echo on high synth layers (>260 Hz) for cinematic width
    synth_hi = _butter_filter(synth_bus, "high", 260.0, order=2)
    d_l = int(round(SIXTEENTH_S * 0.5 * SR))   # 32nd-note L tap (~64.7 ms)
    d_r = int(round(SIXTEENTH_S * 1.0 * SR))   # 16th-note R tap (~129.3 ms)
    echo_st = np.zeros_like(synth_bus, dtype=np.float32)
    echo_st[d_l:, 0] += synth_hi[:-d_l, 1] * 0.22
    echo_st[d_r:, 1] += synth_hi[:-d_r, 0] * 0.22
    synth_wide = synth_bus + echo_st

    # Sub stays 100% dry & centered; synth gets cold scoring room; perc gets ultra-tight reflections
    synth_wet = _tactical_room_reverb(synth_wide, wet=0.16, tight=False)
    perc_wet = _tactical_room_reverb(perc_bus, wet=0.08, tight=True)
    bus = (sub_bus + synth_wet + perc_wet).astype(np.float32)

    # Clean sub-26 Hz rumble while preserving full D1 (36.71 Hz) weight
    bus = _butter_filter(bus, "high", 26.0, order=2)

    # MANDATORY VOCAL-POCKET CARVE: -3.5 dB wide bell across 280–3400 Hz
    # Geometric center sqrt(280 * 3400) = 975.7 Hz; Q=0.45 creates a smooth wide vocal saddle
    bus = _peaking_eq(bus, freq=976.0, q=0.45, gain_db=-3.5)

    # Silky high-end polish above 14.5 kHz
    bus = _butter_filter(bus, "low", 14500.0, order=2)

    # ── SEAMLESS LOOP CROSSFADE (29.60–30.00 s -> 0.00 s) ────────────────────
    # Crossfade the final 400 ms cleanly into a phase-aligned Act-1 minimal D1/D2 pulse +
    # 116 BPM clockwork continuation whose phase & energy at 30.000 s match 0.000 s seamlessly!
    xfade_start = 29.60
    xfade_mask = t_f32 >= xfade_start
    if np.any(xfade_mask):
        t_xf = t_all[xfade_mask]
        u_xf = np.clip((t_xf - xfade_start) / (DURATION_S - xfade_start), 0.0, 1.0).astype(np.float32)
        w_in = 0.5 * (1.0 - np.cos(math.pi * u_xf))
        w_out = 1.0 - w_in

        # Phase-locked D1/D2 loop-in sub (`t - 30.0` reaches exact phase 0.0 at t=30.000 s == t=0.000 s!)
        loop_sub = _build_minimal_sub_pulse(t_xf, phase_offset_s=DURATION_S) * 0.34
        # Match subtle Act-1 room anchor harmonic (D2 + A2 phase-locked to t=30.0)
        tp_xf = t_xf - DURATION_S
        loop_air = (
            np.sin(2.0 * math.pi * D2_HZ * tp_xf) * 0.06
            + np.sin(2.0 * math.pi * (A1_HZ * 2.0) * tp_xf) * 0.04
        ).astype(np.float32)
        loop_target = np.stack([loop_sub + loop_air, loop_sub + loop_air], axis=-1).astype(np.float32)

        # Blend exact 116 BPM ticks inside 29.60..30.00 s matched to Act-1 opening tick gain
        loop_target += perc_wet[xfade_mask] * 1.15
        bus[xfade_mask] = bus[xfade_mask] * w_out[:, None] + loop_target * w_in[:, None]

    # ── MANDATORY 370 ms CLIMAX TOTAL SILENCE DROP (21.25 s -> 21.62 s) ──────
    # Applied POST-reverb and POST-EQ so ZERO reverb/filter tail leaks into silence!
    mute_mask = np.ones(TOTAL_SAMPLES, dtype=np.float32)
    fade_ms = 0.012  # Exact 12 ms clean raised-cosine fade-out & fade-in

    in_drop = (t_f32 >= sil_start) & (t_f32 <= sil_end)
    mute_mask[in_drop] = 0.0

    pre_m = (t_f32 >= sil_start - fade_ms) & (t_f32 < sil_start)
    if np.any(pre_m):
        u = (t_f32[pre_m] - (sil_start - fade_ms)) / fade_ms
        mute_mask[pre_m] = 0.5 * (1.0 + np.cos(math.pi * u))

    post_m = (t_f32 > sil_end) & (t_f32 <= sil_end + fade_ms)
    if np.any(post_m):
        u = (t_f32[post_m] - sil_end) / fade_ms
        mute_mask[post_m] = 0.5 * (1.0 - np.cos(math.pi * u))

    bus *= mute_mask[:, None]

    # ── Broadcast Headroom Normalization, Soft-Knee Glue & Zero-Click Guard ──
    rms = float(np.sqrt(np.mean(bus.astype(np.float64) ** 2) + 1e-12))
    bus *= 0.195 / max(1e-5, rms)

    # Transparent musical soft-knee peak glue (preserves full punch while keeping RMS tight ~ -14.8 dBFS)
    bus = (0.86 * np.tanh(bus / 0.86)).astype(np.float32)

    peak = float(np.max(np.abs(bus)))
    if peak > 0.85:
        bus *= 0.85 / peak

    # Re-enforce exact digital 0.000 across [sil_start, sil_end] after scaling
    bus[in_drop, :] = 0.0

    # Micro 6 ms boundary anti-click taper (zero click on both standalone & loop playback)
    micro = int(round(0.006 * SR))
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]

    return bus.astype(np.float32)


def _resolve_silence_window(ep_path: Path) -> tuple[float, float]:
    """Lock climax silence drop strictly to `jacket_contract.EV` (370 ms: 21.25 s -> 21.62 s)."""
    ev_start = _ev_s("bgm_silence_start")        # 1275 / 60 = 21.2500 s
    ev_end = round(_ev_s("bgm_resume"), 2)       # round(1297 / 60, 2) = 21.62 s (exact 370 ms!)
    tl_path = ep_path / "config" / "timeline.json"
    if tl_path.exists():
        tl = json.loads(tl_path.read_text(encoding="utf-8"))
        win = tl.get("audio", {}).get("bgmSilenceWindowS")
        if isinstance(win, (list, tuple)) and len(win) == 2:
            # Ensure contract silence window is strictly honored
            s0 = min(ev_start, float(win[0]))
            s1 = max(ev_end, float(win[1]))
            return (s0, s1)
    return (ev_start, ev_end)


def build_bgm_stem(ep_dir: Path | str | None = None) -> Path:
    """
    Generate, verify, and write `audio/output/bgm_stem.wav` (48000 Hz, stereo,
    exact 30.000 s = 1,440,000 samples) for `bulletproof-jacket-truth`.
    """
    ep_path = Path(ep_dir).resolve() if ep_dir is not None else EPISODE_ROOT
    out_path = ep_path / "audio" / "output" / "bgm_stem.wav"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    sil_start, sil_end = _resolve_silence_window(ep_path)
    stem = compose_bgm_array(sil_start, sil_end)

    # Strict DSP & contract assertions
    assert stem.shape == (TOTAL_SAMPLES, CHANNELS), f"Unexpected shape: {stem.shape}"
    assert np.all(np.isfinite(stem)), "BGM stem contains NaN or Inf!"

    s0 = int(math.ceil(sil_start * SR))
    s1 = int(math.floor(sil_end * SR))
    drop_peak = float(np.max(np.abs(stem[s0:s1])))
    assert drop_peak == 0.0, f"BGM climax silence drop not exact zero (peak={drop_peak})"

    _write_wav_pcm16(out_path, stem)

    # Verify written WAV header & quantized 16-bit readback
    with wave.open(str(out_path), "rb") as wf:
        assert wf.getframerate() == SR, f"Sample rate mismatch: {wf.getframerate()}"
        assert wf.getnchannels() == CHANNELS, f"Channel mismatch: {wf.getnchannels()}"
        assert wf.getnframes() == TOTAL_SAMPLES, f"Sample count mismatch: {wf.getnframes()}"

    readback, sr_rb = _read_wav_pcm16(out_path)
    assert sr_rb == SR and readback.shape == (TOTAL_SAMPLES, CHANNELS)
    assert np.all(np.isfinite(readback)), "Written WAV contains NaN or Inf!"
    rb_drop_peak = float(np.max(np.abs(readback[s0:s1])))
    assert rb_drop_peak == 0.0, f"Written WAV silence drop failed: peak={rb_drop_peak}"

    rms_db = 20.0 * math.log10(max(1e-9, float(np.sqrt(np.mean(readback.astype(np.float64) ** 2)))))
    peak_db = 20.0 * math.log10(max(1e-9, float(np.max(np.abs(readback)))))
    print(
        f"[BGM] Verified {out_path}: {SR} Hz {CHANNELS}ch PCM_16, "
        f"{TOTAL_SAMPLES:,} samples ({DURATION_S:.3f} s @ {BPM:.0f} BPM D Phrygian), "
        f"RMS={rms_db:.2f} dBFS, Peak={peak_db:.2f} dBFS, "
        f"SilenceDrop({sil_start:.2f}s..{sil_end:.2f}s = {(sil_end - sil_start) * 1000.0:.0f} ms) "
        f"max_abs={rb_drop_peak:.8f}"
    )
    return out_path


def main() -> None:
    build_bgm_stem(EPISODE_ROOT)


if __name__ == "__main__":
    main()
