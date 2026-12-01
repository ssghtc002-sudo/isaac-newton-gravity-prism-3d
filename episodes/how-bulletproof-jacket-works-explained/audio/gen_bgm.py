"""
gen_bgm.py — V16 Bespoke 3-Act Precision-Engineering Dark-Cinematic Score for
`episodes/how-bulletproof-jacket-works-explained/`
("How a Bulletproof Jacket Actually Works (All 7 Layers Explained)",
60 fps, 2700 frames, 45.000 s).

100% Zero-Clone Creative Musical DNA (F minor @ 118 BPM):
  - Key & Tempo: F minor (Aeolian / modern cinematic) @ 118 BPM
      * F1 = 43.65 Hz, C2 = 65.41 Hz, Db2 = 69.30 Hz, Eb2 = 77.78 Hz, F2 = 87.31 Hz
      * 118 BPM -> BEAT_S = 0.508475 s, EIGHTH_S = 0.254237 s, SIXTEENTH_S = 0.127119 s
  - Act 1 (0.00–12.00 s, Beats 1–2):
      Punchy precision F1/F2 sub-bass pulse + crisp syncopated muted FM/analog synth
      plucks (`F3 - C4 - Ab3 - G3`) building engineering curiosity as all 7 armor
      layers explode apart (`explode_start` 5.40 s .. `explode_peak` 7.80 s), accented
      by glassy harmonic layer-sweep chimes synced ±1f to `layer_sweep_*` milestones.
  - Act 2 (12.00–28.00 s, Beats 3–4):
      Beat 3 (12.00–20.50 s): Shimmering 16th-note arpeggiated tension harmonics
      (`F4 - C5 - G5 - Ab5 - Eb5 - C5`) erupting on `stage3_kevlar_touch` (13.00 s)
      and `stress_wave_launch` (13.10 s) to mirror the supersonic 7,500 m/s radial
      Kevlar stress-wave.
      Beat 4 (20.50–28.00 s): Softens cleanly under the clinical NIJ Roma Plastilina #1
      ballistic clay measurement (`34 mm < 44 mm`) with warm restrained F1->Db2->Eb2
      sub motion and damped precision pulses.
  - Act 3A (28.00–36.00 s, Beats 5–6A):
      Driving high-stakes industrial Reese bass + aggressive filtered industrial
      percussion + accelerating filtered percussion & harmonic riser peaking at
      35.98 s as the 5.56mm M855 slices soft Kevlar (29.40 s), sparks AR500 steel
      spall (32.40 s), and hits Level IV SiC ceramic dwell (35.80 s).
  - EXACT CLIMAX SILENCE DROP (36.000 s .. 36.317 s, exact 317 ms):
      Locked strictly to `C.EV["bgm_silence_start"]` (f=2160 -> 36.000 s) through
      `C.EV["bgm_resume"]` (f=2179 -> 36.317 s). Applied POST-reverb, POST-echo,
      and POST-EQ with 8 ms raised-cosine anti-click fades at the outer edges so
      every sample inside [36.000 s, 36.317 s] is exact 0.000000 digital silence
      while the ceramic Voronoi shatter detonates in dead silence!
  - Act 3B (36.317–45.000 s, Beats 6B–7):
      Massive heroic F minor low-brass & wide cinematic string resolution swell
      (`Fm -> Dbmaj7 -> Ebadd9 -> Fm9/F5`) launching immediately on 36.317 s,
      swelling across `uhmwpe_catch_peak` (38.00 s) and `finale_cut` (42.02 s),
      and resolving cleanly into a phase-aligned loop tail at 45.00 s -> 0.00 s!
  - Vocal-Pocket Midrange Carve (250–3500 Hz):
      Broad -3.8 dB saddle centered at 935 Hz (Q=0.45) + -1.5 dB articulation pocket
      at 2600 Hz (Q=1.10) so `en-US-BrianNeural` cuts through effortlessly.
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

import explainer_contract as C  # noqa: E402

SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)             # 45.000 s
TOTAL_SAMPLES = int(round(DURATION_S * SR))  # Exact 2,160,000 samples

# 118 BPM => 88.500 beats / 177 exact 8th-notes / 354 exact 16th-notes in 45.000 s
BPM = 118.0
BEAT_S = 60.0 / BPM           # 0.508474576 s
EIGHTH_S = BEAT_S * 0.5       # 0.254237288 s
SIXTEENTH_S = BEAT_S * 0.25   # 0.127118644 s

# Exact F minor fundamental anchors (Hz)
F1_HZ = 43.653529   # MIDI 29 (F1)
C2_HZ = 65.406391   # MIDI 36 (C2)
DB2_HZ = 69.295658  # MIDI 37 (Db2)
EB2_HZ = 77.781746  # MIDI 39 (Eb2)
F2_HZ = 87.307058   # MIDI 41 (F2)
AB2_HZ = 103.826174 # MIDI 44 (Ab2)


# ── Core DSP & I/O Utilities (SciPy/SoundFile + Exact Pure-NumPy Fallbacks) ──

def _midi_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((float(midi) - 69.0) / 12.0))


def _ev_s(key: str) -> float:
    """Convert an `explainer_contract.EV` frame index into exact seconds."""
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
    return np.fft.irfft(spec, n=n_fft, axis=0)[:n].astype(np.float32)


def _peaking_eq(st: np.ndarray, freq: float, q: float, gain_db: float) -> np.ndarray:
    """Exact RBJ Audio EQ Cookbook peaking bell filter."""
    a_lin = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq / float(SR)
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    norm = 1.0 + alpha / a_lin
    b = np.array([1.0 + alpha * a_lin, -2.0 * cw, 1.0 - alpha * a_lin], dtype=np.float64) / norm
    a = np.array([1.0, (-2.0 * cw) / norm, (1.0 - alpha / a_lin) / norm], dtype=np.float64)

    if _scipy_signal is not None:
        return _scipy_signal.lfilter(b, a, st.astype(np.float64), axis=0).astype(np.float32)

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


def _precision_hall_reverb(st: np.ndarray, wet: float = 0.16, mode: str = "scoring") -> np.ndarray:
    """Sleek modern engineering scoring-stage stereo diffusion reverb."""
    n = len(st)
    if mode == "tight":
        taps_l = [(9, 0.32), (19, 0.24), (37, 0.15), (61, 0.09)]
        taps_r = [(11, 0.31), (23, 0.23), (43, 0.14), (67, 0.08)]
        band = (300.0, 6200.0)
    elif mode == "shimmer":
        taps_l = [(21, 0.36), (43, 0.29), (79, 0.22), (127, 0.16), (181, 0.11), (241, 0.07)]
        taps_r = [(27, 0.35), (53, 0.28), (89, 0.21), (139, 0.15), (197, 0.10), (257, 0.07)]
        band = (280.0, 7600.0)
    else:  # "scoring"
        taps_l = [(17, 0.34), (39, 0.26), (67, 0.19), (109, 0.13), (157, 0.09), (223, 0.05)]
        taps_r = [(23, 0.33), (47, 0.25), (77, 0.18), (119, 0.12), (169, 0.08), (233, 0.05)]
        band = (180.0, 4800.0)

    rev = np.zeros_like(st, dtype=np.float32)
    mono = 0.5 * (st[:, 0] + st[:, 1])
    for ms, g in taps_l:
        d = int(round(ms * 0.001 * SR))
        if d < n:
            rev[d:, 0] += (st[:-d, 0] * 0.65 + mono[:-d] * 0.35) * g
    for ms, g in taps_r:
        d = int(round(ms * 0.001 * SR))
        if d < n:
            rev[d:, 1] += (st[:-d, 1] * 0.65 + mono[:-d] * 0.35) * g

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


# ── Bespoke Precision-Engineering F Minor Synthesizers ───────────────────────

def _build_precision_sub_pulse(t_arr: np.ndarray, phase_offset_s: float = 0.0) -> np.ndarray:
    """Punchy F1 (43.65 Hz) + F2 (87.31 Hz) 118 BPM engineering sub-bass pulse."""
    tp = t_arr - phase_offset_s
    # Sleek syncopated 8th-note pump locked to 118 BPM (distinct from previous 1-beat lfo)
    eighth_ph = (t_arr / EIGHTH_S) % 1.0
    beat_idx = np.floor(t_arr / EIGHTH_S).astype(np.int64) % 4
    accent_map = np.array([1.00, 0.72, 0.88, 0.78], dtype=np.float32)
    step_acc = accent_map[beat_idx]
    env = (0.58 + 0.42 * np.exp(-4.2 * eighth_ph)).astype(np.float32) * step_acc

    wave_sub = (
        np.sin(2.0 * math.pi * F1_HZ * tp) * 0.68
        + np.sin(2.0 * math.pi * F2_HZ * tp) * 0.30
        + np.sin(2.0 * math.pi * (F2_HZ * 1.5) * tp) * 0.06  # gentle C3 warmth
    ).astype(np.float32)
    return np.tanh(wave_sub * env * 1.12).astype(np.float32)


def _synth_sub_punch(freq_hz: float, dur_s: float = 0.38, drop_amt: float = 0.90) -> np.ndarray:
    """Tight precision sub-bass punch synced to ballistic & engineering milestones."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f_inst = freq_hz * (1.0 + drop_amt * np.exp(-36.0 * t))
    ph = 2.0 * math.pi * np.cumsum(f_inst, dtype=np.float64) / float(SR)
    env = np.clip(t / 0.003, 0.0, 1.0) * np.exp(-5.8 * t)
    y = (np.sin(ph).astype(np.float32) * 0.80 + np.sin(2.0 * ph).astype(np.float32) * 0.22) * env
    return np.tanh(y * 1.18).astype(np.float32)


def _synth_precision_pluck(
    midi: float,
    dur_s: float,
    brightness: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """
    Crisp syncopated muted FM/analog engineering synth pluck (F minor curiosity).
    Clean transient snap + warm damped body + stereo detune shimmer.
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)

    att = np.clip(t / 0.0025, 0.0, 1.0)
    rel = np.clip((dur_s - t) / 0.028, 0.0, 1.0)
    amp_env = att * rel * np.exp(-7.2 * t)
    fm_env = att * np.exp(-26.0 * t) * (0.45 + 0.95 * float(np.clip(brightness, 0.0, 1.0)))

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    # 2-voice stereo FM-muted analog pluck (ratio 2:1 & 3:1 clean harmonic bite)
    for det_c, pl, pr, ph0 in ((-4.5, 0.84, 0.28, 0.2), (+4.8, 0.28, 0.84, 1.9)):
        fc = f0 * (2.0 ** (det_c / 1200.0))
        mod = np.sin(2.0 * math.pi * (fc * 2.0) * t + ph0 * 0.5) * fm_env
        mod3 = np.sin(2.0 * math.pi * (fc * 3.0) * t) * (fm_env * 0.35)
        car = np.sin(ph0 + 2.0 * math.pi * fc * t + 1.45 * mod + 0.60 * mod3)
        sub_body = np.sin(ph0 + 2.0 * math.pi * fc * t) * 0.45
        voice = (car * 0.65 + sub_body) * amp_env
        out_l += voice * pl
        out_r += voice * pr

    # Micro electrostatic key-click transient
    snap = rng.standard_normal((n, 2)).astype(np.float32) * np.exp(-340.0 * t)[:, None]
    snap = _butter_filter(snap, "band", (2800.0, 7800.0), order=2) * (0.06 + 0.06 * brightness)

    st = np.stack([out_l * 0.46, out_r * 0.46], axis=-1) + snap
    cutoff = 950.0 + 2200.0 * float(np.clip(brightness, 0.0, 1.0))
    st = _butter_filter(st, "low", cutoff, order=2)
    return st.astype(np.float32)


def _synth_layer_ping(midi: float, dur_s: float = 0.72) -> np.ndarray:
    """Glassy cobalt-teal harmonic ping synced to Beat 2's 7-layer engineering sweeps."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)
    att = np.clip(t / 0.006, 0.0, 1.0)
    env1 = att * np.exp(-3.8 * t)
    env2 = att * np.exp(-8.5 * t)

    l_sig = (
        np.sin(2.0 * math.pi * f0 * t) * 0.55 * env1
        + np.sin(2.0 * math.pi * (f0 * 2.002) * t + 0.7) * 0.30 * env2
        + np.sin(2.0 * math.pi * (f0 * 3.0) * t + 1.4) * 0.14 * env2
    )
    r_sig = (
        np.sin(2.0 * math.pi * (f0 * 1.0015) * t + 0.4) * 0.55 * env1
        + np.sin(2.0 * math.pi * (f0 * 1.998) * t + 1.2) * 0.30 * env2
        + np.sin(2.0 * math.pi * (f0 * 3.003) * t + 2.1) * 0.14 * env2
    )
    st = np.stack([l_sig, r_sig], axis=-1).astype(np.float32)
    return _butter_filter(st, "high", 520.0, order=2)


def _synth_shimmer_arp_note(
    midi: float,
    dur_s: float,
    shimmer: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """
    Shimmering arpeggiated tension harmonic for Beat 3 (7,500 m/s Kevlar stress-wave).
    Crystalline FM-glass + upper harmonic halo that sits cleanly ABOVE vocal core!
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)

    att = np.clip(t / 0.004, 0.0, 1.0)
    rel = np.clip((dur_s - t) / 0.045, 0.0, 1.0)
    env_main = att * rel * np.exp(-5.4 * t)
    env_spark = att * np.exp(-16.0 * t)

    # Crystalline tension FM bell (3:1 & 4:1 harmonic shimmer)
    mod_l = np.sin(2.0 * math.pi * (f0 * 2.0) * t) * (0.65 * shimmer * env_spark)
    mod_r = np.sin(2.0 * math.pi * (f0 * 2.003) * t + 0.9) * (0.65 * shimmer * env_spark)
    car_l = np.sin(2.0 * math.pi * f0 * t + mod_l) * 0.56 * env_main
    car_r = np.sin(2.0 * math.pi * (f0 * 1.002) * t + 0.6 + mod_r) * 0.56 * env_main

    # Octave glass overtone (sits above 3.5 kHz for supersonic silk shimmer)
    over_l = np.sin(2.0 * math.pi * (f0 * 2.0) * t + 0.3) * (0.26 * shimmer) * env_spark
    over_r = np.sin(2.0 * math.pi * (f0 * 1.999) * t + 1.5) * (0.26 * shimmer) * env_spark

    air = rng.standard_normal((n, 2)).astype(np.float32) * (env_spark[:, None] * 0.04 * shimmer)
    air = _butter_filter(air, "band", (4200.0, 11500.0), order=2)

    st = np.stack([car_l + over_l, car_r + over_r], axis=-1).astype(np.float32) + air
    return _butter_filter(st, "band", (360.0, 12500.0), order=2)


def _synth_precision_perc(rng: np.random.Generator, kind: str, accent: float) -> np.ndarray:
    """Sleek precision studio micro-percussion (118 BPM engineering groove)."""
    if kind == "pulse_kick":
        dur = 0.22
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        f_inst = F1_HZ * (1.0 + 2.6 * np.exp(-52.0 * t))
        ph = 2.0 * math.pi * np.cumsum(f_inst, dtype=np.float64) / float(SR)
        body = np.sin(ph).astype(np.float32) * np.exp(-13.0 * t)
        tick = rng.standard_normal(n).astype(np.float32) * np.exp(-260.0 * t)
        tick = _butter_filter(tick, "band", (1400.0, 5200.0), order=2) * 0.20
        att = np.clip(t / 0.0012, 0.0, 1.0)
        return (np.tanh((body * 0.92 + tick) * 1.15) * att * float(accent)).astype(np.float32)

    if kind == "electro_hat":
        dur = 0.036
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        nz = rng.standard_normal(n).astype(np.float32)
        env = np.clip(t / 0.0004, 0.0, 1.0) * np.exp(-155.0 * t)
        hi = _butter_filter(nz * env, "band", (6800.0, 13400.0), order=2)
        # Subtle metallic FM shimmer inside closed hat
        ring = np.sin(2.0 * math.pi * 8420.0 * t + 0.5 * np.sin(2.0 * math.pi * 5310.0 * t))
        y = (hi * 0.86 + ring * env * 0.14) * float(accent)
        return y.astype(np.float32)

    if kind == "studio_rim":
        dur = 0.048
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        f1 = 1240.0 + float(rng.uniform(-18.0, 18.0))
        f2 = 3420.0 + float(rng.uniform(-35.0, 35.0))
        env = np.clip(t / 0.0006, 0.0, 1.0) * np.exp(-98.0 * t)
        tone = np.sin(2.0 * math.pi * f1 * t) * 0.52 + np.sin(2.0 * math.pi * f2 * t) * 0.48
        snap = rng.standard_normal(n).astype(np.float32) * np.exp(-260.0 * t)
        snap = _butter_filter(snap, "band", (3200.0, 8800.0), order=2) * 0.35
        return ((tone * env + snap) * float(accent)).astype(np.float32)

    if kind == "ind_kick":
        dur = 0.28
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        f_inst = F1_HZ * (1.0 + 3.1 * np.exp(-44.0 * t))
        ph = 2.0 * math.pi * np.cumsum(f_inst, dtype=np.float64) / float(SR)
        body = np.sin(ph).astype(np.float32) * np.exp(-9.8 * t)
        grit = np.sin(2.0 * ph).astype(np.float32) * np.exp(-16.0 * t) * 0.30
        click = rng.standard_normal(n).astype(np.float32) * np.exp(-210.0 * t)
        click = _butter_filter(click, "band", (900.0, 4400.0), order=2) * 0.30
        att = np.clip(t / 0.0012, 0.0, 1.0)
        return (np.tanh((body + grit + click) * 1.45) * att * float(accent)).astype(np.float32)

    # "ind_snare" — aggressive filtered industrial anvil snare for Act 3A
    dur = 0.19
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    punch = np.sin(2.0 * math.pi * 215.0 * t * (1.0 + 0.55 * np.exp(-60.0 * t))) * np.exp(-32.0 * t) * 0.55
    metal = (
        np.sin(2.0 * math.pi * 920.0 * t) * 0.25
        + np.sin(2.0 * math.pi * 2410.0 * t) * 0.20
        + np.sin(2.0 * math.pi * 4120.0 * t) * 0.14
    ) * np.exp(-36.0 * t)
    nz = rng.standard_normal(n).astype(np.float32) * np.exp(-28.0 * t)
    nz = _butter_filter(nz, "band", (1800.0, 9600.0), order=2) * 0.72
    att = np.clip(t / 0.0008, 0.0, 1.0)
    return (np.tanh((punch + metal + nz) * 1.35) * att * float(accent)).astype(np.float32)


def _synth_engineering_pad(
    midis: list[float],
    dur_s: float,
    attack_s: float = 0.60,
    release_s: float = 0.70,
    warmth: float = 0.45,
    cutoff_hz: float = 2400.0,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Sleek dark-cinematic engineering synth pad (clean hollow harmonic air)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    att = np.clip(t / max(0.02, attack_s), 0.0, 1.0) ** 1.35
    rel = np.clip((dur_s - t) / max(0.02, release_s), 0.0, 1.0) ** 1.20
    sway_l = 0.88 + 0.12 * np.sin(2.0 * math.pi * 0.36 * t)
    sway_r = 0.88 + 0.12 * np.sin(2.0 * math.pi * 0.36 * t + 1.25)
    env_l = att * rel * sway_l
    env_r = att * rel * sway_r

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    inv_cnt = 1.0 / max(1.0, math.sqrt(len(midis)))

    for idx, m in enumerate(midis):
        f0 = _midi_hz(m)
        spread = 0.22 if m < 48 else 0.70
        pan_base = -spread if (idx % 2 == 0) else spread
        for v_i, (det_c, pan_off) in enumerate(((-7.5, -0.22), (0.0, 0.0), (+7.8, +0.22))):
            f = f0 * (2.0 ** (det_c / 1200.0))
            ph0 = 1.61 * (idx * 3 + v_i)
            ph = ph0 + 2.0 * math.pi * f * t + 0.0018 * (f / 3.9) * np.sin(2.0 * math.pi * 3.9 * t + v_i)
            voice = (
                np.sin(ph) * 0.58
                + np.sin(2.0 * ph) * (0.20 + 0.10 * warmth)
                + np.sin(3.0 * ph) * (0.14 + 0.08 * warmth)
                + np.sin(4.0 * ph) * (0.06 * warmth)
            ) * (0.36 * inv_cnt)
            ang = (float(np.clip(pan_base + pan_off, -0.92, 0.92)) + 1.0) * (math.pi / 4.0)
            out_l += voice * math.cos(ang)
            out_r += voice * math.sin(ang)

    st = np.stack([out_l * env_l, out_r * env_r], axis=-1)
    if rng is not None and warmth > 0.15:
        air = rng.standard_normal((n, 2)).astype(np.float32)
        air = _butter_filter(air, "band", (3400.0, 8200.0), order=2)
        st += air * (np.stack([env_l, env_r], axis=-1) * 0.015 * warmth)

    return _butter_filter(st, "low", cutoff_hz, order=2).astype(np.float32)


def _synth_industrial_reese_bass(dur_s: float, start_s: float) -> np.ndarray:
    """
    Driving high-stakes Act 3A F-minor industrial Reese bass (28.00 s -> 35.98 s).
    Snarling detuned sawtooth bass cycling F1 -> Ab1 -> G1 -> Db2 -> C2 on 16th-note pulse.
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = np.clip(t / max(0.05, dur_s), 0.0, 1.0)

    # 16th-note industrial driving gate locked to 118 BPM
    phase_16 = ((t + start_s) / SIXTEENTH_S) % 1.0
    gate = (0.30 + 0.70 * np.clip(phase_16 / 0.12, 0.0, 1.0) * np.exp(-2.1 * phase_16)).astype(np.float32)

    # Dynamic root contour matching Beats 5A -> 5B -> 6A (F1 -> Db1/Db2 -> Eb2 -> F1)
    root_midi = np.full(n, 29.0, dtype=np.float64)  # F1
    # Beat 5B steel spall shift (~31.25..34.50s -> relative 3.25..6.50s): tense Db2 / C2 / F1
    m_5b_a = (t >= 3.25) & (t < 4.90)
    m_5b_b = (t >= 4.90) & (t < 6.50)
    root_midi[m_5b_a] = 32.0  # Ab1 (51.91 Hz)
    root_midi[m_5b_b] = 37.0 - 12.0 + 12.0  # Db2 (69.30 Hz) -> drops to F1 at 6.50s (34.50s ceramic cut!)

    f_base = 440.0 * (2.0 ** ((root_midi - 69.0) / 12.0))

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    # 4 detuned Reese voices across fundamental + octave
    voices = [
        (1.0, -14.0, 0.78, 0.34, 0.45, 0.0),
        (1.0, +14.0, 0.34, 0.78, 0.45, 2.2),
        (2.0, -18.0, 0.90, 0.18, 0.34, 1.1),
        (2.0, +18.0, 0.18, 0.90, 0.34, 3.7),
    ]
    for oct_mul, det_c, pl, pr, wt, ph0 in voices:
        f_v = f_base * oct_mul * (2.0 ** (det_c / 1200.0))
        ph = ph0 + 2.0 * math.pi * np.cumsum(f_v, dtype=np.float64) / float(SR)
        saw = np.zeros(n, dtype=np.float32)
        for k in range(1, 9):
            saw += ((-1.0) ** (k + 1)) * np.sin(k * ph).astype(np.float32) * (1.0 / float(k))
        saw *= 0.54 * wt
        out_l += saw * pl
        out_r += saw * pr

    raw = np.stack([out_l, out_r], axis=-1) * gate[:, None]

    # Progressive industrial filter opening across 28.00 s -> 35.98 s
    lo = _butter_filter(raw, "low", 340.0, order=2)
    mid = _butter_filter(raw, "band", (260.0, 1450.0), order=2)
    hi = _butter_filter(raw, "band", (1300.0, 4800.0), order=2)
    w_lo = 0.95 - 0.15 * u
    w_mid = 0.25 + 0.72 * (u ** 1.15)
    w_hi = 0.08 + 0.85 * (u ** 1.80)
    st = lo * w_lo[:, None] + mid * w_mid[:, None] + hi * w_hi[:, None]

    env = np.clip(t / 0.18, 0.0, 1.0) * (0.52 + 0.48 * (u ** 1.25)) * np.clip((dur_s - t) / 0.012, 0.0, 1.0)
    return (np.tanh(st * 1.38) * env[:, None]).astype(np.float32)


def _synth_filtered_perc_riser(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """
    Rising filtered industrial percussion & harmonic tension riser peaking right at 35.98 s!
    Combines accelerating filtered snare/metallic hits + sweeping noise + gliding F minor tension.
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = np.clip(t / max(0.05, dur_s), 0.0, 1.0)
    ramp = (u ** 1.95) * np.clip((dur_s - t) / 0.008, 0.0, 1.0)

    # 1) Accelerating filtered industrial percussion roll inside the riser itself
    roll_bus = np.zeros((n, 2), dtype=np.float32)
    t_hit = 0.0
    hit_i = 0
    while t_hit < dur_s - 0.018:
        uh = float(np.clip(t_hit / max(0.05, dur_s), 0.0, 1.0))
        kind = "ind_snare" if (uh > 0.42) else "studio_rim"
        pan = -0.36 if (hit_i % 2 == 0) else +0.36
        hit = _synth_precision_perc(rng, kind, accent=0.45 + 0.75 * (uh ** 1.5))
        _add_stereo(roll_bus, hit, t_hit, pan=pan, gain=0.35 + 0.55 * (uh ** 1.4))
        # Accelerates from 8th-note -> 16th -> 32nd -> 64th right before 35.98s
        step_s = max(0.036, EIGHTH_S * (1.0 - 0.82 * (uh ** 1.25)))
        t_hit += step_s
        hit_i += 1

    # Progressive high-pass / band-pass sweep on the accelerating percussion roll
    r_lo = _butter_filter(roll_bus, "band", (280.0, 1800.0), order=2)
    r_hi = _butter_filter(roll_bus, "band", (1400.0, 8800.0), order=2)
    roll_swept = r_lo * (1.0 - 0.65 * u)[:, None] + r_hi * (0.25 + 1.05 * (u ** 1.4))[:, None]

    # 2) Gliding F-minor harmonic riser (F2->F4, C3->C5, Ab3->F5)
    f1 = _midi_hz(41.0) * (2.0 ** (2.0 * (u ** 1.50)))
    f2 = _midi_hz(48.0) * (2.0 ** (2.0 * (u ** 1.50)))
    f3 = _midi_hz(56.0) * (2.0 ** (1.75 * (u ** 1.40)))
    ph1 = 2.0 * math.pi * np.cumsum(f1, dtype=np.float64) / float(SR)
    ph2 = 2.0 * math.pi * np.cumsum(f2, dtype=np.float64) / float(SR)
    ph3 = 2.0 * math.pi * np.cumsum(f3, dtype=np.float64) / float(SR)

    def _saw(ph: np.ndarray, det: float, ph0: float) -> np.ndarray:
        p = ph0 + ph * det
        return (
            np.sin(p) * 0.50
            - np.sin(2.0 * p) * 0.25
            + np.sin(3.0 * p) * 0.15
            - np.sin(4.0 * p) * 0.09
        ).astype(np.float32)

    s_l = _saw(ph1, 0.994, 0.1) * 0.35 + _saw(ph2, 1.006, 1.4) * 0.33 + _saw(ph3, 0.996, 2.5) * 0.32
    s_r = _saw(ph1, 1.006, 2.2) * 0.35 + _saw(ph2, 0.994, 3.6) * 0.33 + _saw(ph3, 1.004, 0.8) * 0.32
    tone_st = np.stack([s_l, s_r], axis=-1)
    tone_lo = _butter_filter(tone_st, "low", 1000.0, order=2)
    tone_hi = _butter_filter(tone_st, "band", (900.0, 6600.0), order=2)
    tone_swept = (tone_lo * (1.0 - 0.5 * u)[:, None] + tone_hi * (0.20 + 0.95 * (u ** 1.6))[:, None]) * ramp[:, None]

    # 3) Sweeping metallic turbine air wash + rising F1->F2 sub
    nz = rng.standard_normal((n, 2)).astype(np.float32)
    nz_mid = _butter_filter(nz, "band", (750.0, 2800.0), order=2)
    nz_hi = _butter_filter(nz, "band", (2600.0, 9600.0), order=2)
    nz_swept = (nz_mid * (np.sin(math.pi * u) * 0.30)[:, None] + nz_hi * ((u ** 2.0) * 0.52)[:, None]) * ramp[:, None]

    f_sub = F1_HZ * (1.0 + 1.0 * (u ** 2.0))
    ph_sub = 2.0 * math.pi * np.cumsum(f_sub, dtype=np.float64) / float(SR)
    sub = np.sin(ph_sub).astype(np.float32) * 0.38 * ramp

    st = roll_swept * 0.72 + tone_swept * 0.56 + nz_swept * 0.46 + np.stack([sub, sub], axis=-1)
    return np.tanh(st * 1.18).astype(np.float32)


def _synth_heroic_brass_braam(rng: np.random.Generator, dur_s: float = 3.10) -> np.ndarray:
    """
    Massive heroic F minor low-brass / sub-drop impact launching on 36.317 s (`bgm_resume`),
    right after the dead-silent SiC ceramic Voronoi shatter!
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)

    # 1) Seismic center-locked F1 (43.65 Hz) + C2 (65.41 Hz) + F2 (87.31 Hz) sub impact
    f_drop = F1_HZ * (1.0 + 1.65 * np.exp(-22.0 * t))
    ph_drop = 2.0 * math.pi * np.cumsum(f_drop, dtype=np.float64) / float(SR)
    sub_att = np.clip(t / 0.008, 0.0, 1.0)
    sub_core = (
        np.sin(ph_drop).astype(np.float32) * 0.60 * np.exp(-0.88 * t)
        + np.sin(2.0 * math.pi * C2_HZ * t) * 0.34 * np.exp(-0.98 * t)
        + np.sin(2.0 * math.pi * F2_HZ * t) * 0.34 * np.exp(-0.94 * t)
    ) * sub_att

    # 2) Wide stereo heroic low-brass French horn + bass trombone stack (F1, C2, F2, Ab2, C3, F3, C4)
    brass_env = np.clip(t / 0.022, 0.0, 1.0) * np.exp(-0.66 * t) * np.clip((dur_s - t) / 0.45, 0.0, 1.0)
    blare_env = np.clip(t / 0.030, 0.0, 1.0) * np.exp(-1.45 * t)

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    chord_notes = [
        (29.0, 0.12, 0.48),  # F1
        (36.0, 0.30, 0.44),  # C2
        (41.0, 0.48, 0.52),  # F2
        (44.0, 0.62, 0.36),  # Ab2 (heroic minor third!)
        (48.0, 0.74, 0.42),  # C3
        (53.0, 0.84, 0.36),  # F3
        (60.0, 0.90, 0.24),  # C4
    ]
    for idx, (midi, spread, weight) in enumerate(chord_notes):
        f0 = _midi_hz(midi)
        p_sign = -1.0 if (idx % 2 == 0) else 1.0
        for v_i, (det_c, p_off) in enumerate(((-12.0, -0.25), (-5.0, -0.10), (0.0, 0.0), (+5.0, +0.10), (+12.0, +0.25))):
            f = f0 * (2.0 ** (det_c / 1200.0))
            ph0 = 0.0 if (midi <= 29.0 and v_i == 2) else 1.53 * (idx * 5 + v_i)
            ph = ph0 + 2.0 * math.pi * f * t
            voice = (
                np.sin(ph) * 0.46
                + np.sin(2.0 * ph) * 0.28
                + np.sin(3.0 * ph) * (0.18 + 0.14 * blare_env)
                + np.sin(4.0 * ph) * (0.10 + 0.12 * blare_env)
                + np.sin(5.0 * ph) * (0.06 * blare_env)
                + np.sin(6.0 * ph) * (0.04 * blare_env)
            ) * (0.19 * weight)
            pan = float(np.clip(p_sign * spread + p_off, -0.94, 0.94))
            ang = (pan + 1.0) * (math.pi / 4.0)
            out_l += voice * math.cos(ang)
            out_r += voice * math.sin(ang)

    brass_st = np.stack([out_l, out_r], axis=-1) * brass_env[:, None]
    brass_st = _butter_filter(brass_st, "low", 4600.0, order=2)

    # 3) Cinematic cymbal/air crash bloom delayed 8ms so it enters cleanly after the 8ms fade-in
    cym = rng.standard_normal((n, 2)).astype(np.float32)
    cym = _butter_filter(cym, "band", (3200.0, 10800.0), order=2)
    cym_env = np.clip((t - 0.008) / 0.015, 0.0, 1.0) * np.exp(-1.8 * np.maximum(0.0, t - 0.008))
    cym *= cym_env[:, None] * 0.18

    st = np.stack([sub_core, sub_core], axis=-1) * 0.64 + brass_st * 1.15 + cym
    return np.tanh(st * 1.16).astype(np.float32)


def _synth_heroic_brass_strings(
    midis: list[float],
    dur_s: float,
    attack_s: float = 0.28,
    release_s: float = 0.60,
    brass_amt: float = 0.65,
    string_air: float = 0.55,
    cutoff_hz: float = 3800.0,
) -> np.ndarray:
    """Lush wide-stereo heroic low-brass + soaring orchestral string swell for Act 3B."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    att = np.clip(t / max(0.02, attack_s), 0.0, 1.0) ** 1.30
    rel = np.clip((dur_s - t) / max(0.02, release_s), 0.0, 1.0) ** 1.25
    swell = (0.78 + 0.22 * np.sin(math.pi * np.clip(t / max(0.1, dur_s), 0.0, 1.0))).astype(np.float32)
    env = att * rel * swell

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    inv_cnt = 1.0 / max(1.0, math.sqrt(len(midis)))

    for idx, m in enumerate(midis):
        f0 = _midi_hz(m)
        is_string_voice = m >= 53.0
        spread = 0.20 if m < 45 else (0.78 if is_string_voice else 0.56)
        pan_base = -spread if (idx % 2 == 0) else spread
        vib_rate = 5.2 if is_string_voice else 3.8
        vib_depth = 0.0026 if is_string_voice else 0.0012

        for v_i, (det_c, p_off) in enumerate(((-10.5, -0.24), (-3.5, -0.08), (+3.5, +0.08), (+10.5, +0.24))):
            f = f0 * (2.0 ** (det_c / 1200.0))
            ph0 = 1.83 * (idx * 4 + v_i)
            ph = ph0 + 2.0 * math.pi * f * t + vib_depth * (f / vib_rate) * np.sin(2.0 * math.pi * vib_rate * t + v_i)
            if is_string_voice:
                # Lush bowed string ensemble harmonics
                v = (
                    np.sin(ph) * 0.48
                    + np.sin(2.0 * ph) * 0.25
                    + np.sin(3.0 * ph) * (0.16 * string_air)
                    + np.sin(4.0 * ph) * (0.10 * string_air)
                    + np.sin(5.0 * ph) * (0.06 * string_air)
                ) * (0.28 * inv_cnt)
            else:
                # Authoritative heroic French horn / low-brass body
                v = (
                    np.sin(ph) * 0.52
                    + np.sin(2.0 * ph) * (0.27 + 0.10 * brass_amt)
                    + np.sin(3.0 * ph) * (0.15 + 0.12 * brass_amt)
                    + np.sin(4.0 * ph) * (0.08 * brass_amt)
                    + np.sin(5.0 * ph) * (0.04 * brass_amt)
                ) * (0.29 * inv_cnt)
            ang = (float(np.clip(pan_base + p_off, -0.94, 0.94)) + 1.0) * (math.pi / 4.0)
            out_l += v * math.cos(ang)
            out_r += v * math.sin(ang)

    st = np.stack([out_l, out_r], axis=-1) * env[:, None]
    return _butter_filter(st, "low", cutoff_hz, order=2).astype(np.float32)


# ── Full 45.0 s 3-Act Precision-Engineering Dark-Cinematic Composition ───────

def compose_bgm_array(sil_start: float, sil_end: float) -> np.ndarray:
    """Compose the full 45.000 s (2,160,000 samples) 48 kHz stereo F-minor @ 118 BPM score."""
    rng = np.random.default_rng(2026118)  # Deterministic F-minor @ 118 BPM episode seed

    t_all = np.arange(TOTAL_SAMPLES, dtype=np.float64) / float(SR)
    t_f32 = t_all.astype(np.float32)

    # Dedicated mix buses: dry center sub, wet synth/brass/strings, shimmer arp, tight perc
    sub_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    synth_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    arp_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    perc_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    # Exact `explainer_contract.EV` milestone timestamps (seconds)
    t_gun_fire = _ev_s("gun_fire")                       # 1.000 s
    t_vest_hit = _ev_s("vest_hit_9mm")                   # 3.400 s
    t_explode_cut = _ev_s("explode_cut")                 # 5.017 s
    t_sweep_cordura = _ev_s("layer_sweep_cordura")       # 6.000 s
    t_sweep_tpu = _ev_s("layer_sweep_tpu")               # 7.250 s
    t_explode_peak = _ev_s("explode_peak")               # 7.800 s
    t_sweep_kevlar = _ev_s("layer_sweep_kevlar")         # 8.750 s
    t_sweep_inner = _ev_s("layer_sweep_inner")           # 10.250 s
    t_stress_cut = _ev_s("stress_wave_cut")              # 12.017 s
    t_kevlar_touch = _ev_s("stage3_kevlar_touch")        # 13.000 s
    t_wave_launch = _ev_s("stress_wave_launch")          # 13.100 s
    t_wave_peak = _ev_s("stress_wave_peak")              # 17.500 s
    t_clay_cut = _ev_s("clay_cut")                       # 20.517 s
    t_clay_start = _ev_s("clay_dent_start")              # 22.000 s
    t_mushroom_peak = _ev_s("mushroom_peak")             # 22.500 s
    t_clay_peak = _ev_s("clay_dent_peak")                # 25.000 s
    t_rifle_cut = _ev_s("rifle_pivot_cut")               # 28.017 s
    t_soft_pierce = _ev_s("soft_kevlar_pierce")          # 29.400 s
    t_soft_exit = _ev_s("soft_kevlar_exit")              # 30.300 s
    t_steel_cut = _ev_s("steel_spall_cut")               # 31.267 s
    t_steel_hit = _ev_s("steel_spall_hit")               # 32.400 s
    t_steel_neck = _ev_s("steel_spall_neck_pass")        # 33.200 s
    t_ceramic_cut = _ev_s("ceramic_climax_cut")          # 34.517 s
    t_ceramic_dwell = _ev_s("ceramic_dwell_start")       # 35.800 s
    t_uhmwpe_peak = _ev_s("uhmwpe_catch_peak")           # 38.000 s
    t_finale_cut = _ev_s("finale_cut")                   # 42.017 s
    t_plate_tilt = _ev_s("plate_tilt")                   # 42.667 s

    # ══════════════════════════════════════════════════════════════════════════
    # LAYER 1: Precision Sub-Bass Pulse (F1 = 43.65 Hz + F2 = 87.31 Hz @ 118 BPM)
    # ══════════════════════════════════════════════════════════════════════════
    base_sub = _build_precision_sub_pulse(t_all, phase_offset_s=0.0)
    sub_env = np.full(TOTAL_SAMPLES, 0.31, dtype=np.float32)

    # Dynamic 3-act sub contour
    m_b2 = (t_all >= 5.0) & (t_all < 12.0)
    sub_env[m_b2] = np.linspace(0.32, 0.37, int(np.sum(m_b2)), dtype=np.float32)
    m_b3 = (t_all >= 12.0) & (t_all < 20.50)
    sub_env[m_b3] = np.linspace(0.36, 0.42, int(np.sum(m_b3)), dtype=np.float32)
    # Softens cleanly in Beat 4 under clinical clay measurement!
    m_b4 = (t_all >= 20.50) & (t_all < 28.00)
    sub_env[m_b4] = np.linspace(0.28, 0.25, int(np.sum(m_b4)), dtype=np.float32)
    # Surges in Act 3A driving industrial section (28.00..36.00 s)
    m_3a = (t_all >= 28.00) & (t_all < sil_start)
    sub_env[m_3a] = np.linspace(0.42, 0.54, int(np.sum(m_3a)), dtype=np.float32)
    # Heroic Act 3B warmth settling smoothly to Act 1 opening level for seamless loop
    m_3b = (t_all >= sil_end) & (t_all < 42.00)
    sub_env[m_3b] = np.linspace(0.46, 0.38, int(np.sum(m_3b)), dtype=np.float32)
    m_b7 = t_all >= 42.00
    sub_env[m_b7] = np.linspace(0.36, 0.31, int(np.sum(m_b7)), dtype=np.float32)

    # Clinical harmonic bass movement in Beat 4 (Db2 & Eb2 soft pedal tones)
    b4_pedal = np.zeros(TOTAL_SAMPLES, dtype=np.float32)
    m_b4_db = (t_all >= 22.50) & (t_all < 25.25)
    t_db = t_all[m_b4_db]
    w_db = np.sin(math.pi * (t_db - 22.50) / 2.75).astype(np.float32)
    b4_pedal[m_b4_db] = np.sin(2.0 * math.pi * DB2_HZ * t_db).astype(np.float32) * 0.16 * w_db
    m_b4_eb = (t_all >= 25.25) & (t_all < 27.90)
    t_eb = t_all[m_b4_eb]
    w_eb = np.sin(math.pi * (t_eb - 25.25) / 2.65).astype(np.float32)
    b4_pedal[m_b4_eb] = np.sin(2.0 * math.pi * EB2_HZ * t_eb).astype(np.float32) * 0.16 * w_eb

    sub_mono = base_sub * sub_env + b4_pedal
    sub_bus[:, 0] += sub_mono
    sub_bus[:, 1] += sub_mono

    # Contract-synced sub punches (±1f to C.EV)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.36, drop_amt=0.80), t_gun_fire, pan=0.0, gain=0.28)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.44, drop_amt=0.95), t_vest_hit, pan=0.0, gain=0.36)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.34, drop_amt=0.55), t_explode_peak, pan=0.0, gain=0.22)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.42, drop_amt=0.85), t_kevlar_touch, pan=0.0, gain=0.30)
    _add_stereo(sub_bus, _synth_sub_punch(C2_HZ * 0.5, dur_s=0.36, drop_amt=0.45), t_clay_start, pan=0.0, gain=0.20)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.38, drop_amt=0.50), t_clay_peak, pan=0.0, gain=0.22)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.44, drop_amt=0.95), t_rifle_cut, pan=0.0, gain=0.34)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.40, drop_amt=0.90), t_steel_hit, pan=0.0, gain=0.36)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.46, drop_amt=0.60), t_finale_cut, pan=0.0, gain=0.28)

    # ══════════════════════════════════════════════════════════════════════════
    # LAYER 2: Act 1 (0.0–12.0 s) Syncopated Muted Synth Plucks & 7-Layer Pings
    # ══════════════════════════════════════════════════════════════════════════
    # Fresh F minor syncopated precision motif (zero clone of D Phrygian cello!)
    motif_b1 = [53.0, 60.0, 56.0, 55.0, 53.0, 51.0]                # F3, C4, Ab3, G3, F3, Eb3
    motif_b2 = [53.0, 55.0, 56.0, 60.0, 58.0, 56.0, 55.0, 60.0]    # Curious 7-layer ascending line

    # Syncopated 16th-note pocket slots inside each 16-step bar (distinct syncopated engineering groove)
    slots_b1 = {0, 3, 6, 10, 14}
    slots_b2 = {0, 3, 6, 8, 11, 14, 15}
    slots_b3_under = {0, 6, 10, 14}

    n_16ths = int(round(DURATION_S / SIXTEENTH_S))
    m_ptr = 0
    for step in range(n_16ths):
        t_st = step * SIXTEENTH_S
        if t_st >= 20.40:
            break
        bar_pos = step % 16

        if t_st < 5.0:
            if t_st < 0.10 or bar_pos not in slots_b1:
                continue
            midi = motif_b1[m_ptr % len(motif_b1)]
            m_ptr += 1
            bright = 0.42 if (bar_pos in (0, 6)) else 0.30
            gain = 0.32 if bar_pos == 0 else 0.24
            dur_n = EIGHTH_S * 1.15
        elif t_st < 12.0:
            if bar_pos not in slots_b2:
                continue
            midi = motif_b2[m_ptr % len(motif_b2)]
            m_ptr += 1
            u2 = (t_st - 5.0) / 7.0
            bright = 0.46 + 0.34 * u2
            gain = (0.35 if bar_pos in (0, 8) else 0.25) * (0.95 + 0.15 * u2)
            dur_n = EIGHTH_S * 1.05
        else:
            # Subtle muted pluck undertone in Beat 3 beneath the shimmering stress-wave arpeggio
            if bar_pos not in slots_b3_under:
                continue
            midi = motif_b1[m_ptr % len(motif_b1)]
            m_ptr += 1
            bright = 0.35
            gain = 0.17
            dur_n = EIGHTH_S * 0.95

        pl = _synth_precision_pluck(midi, dur_s=dur_n, brightness=bright, rng=rng)
        _add_stereo(synth_bus, pl, t_st, gain=gain)

        # Warm octave-down anchor on Beat 2 downbeats
        if 5.0 <= t_st < 12.0 and bar_pos == 0:
            pl_lo = _synth_precision_pluck(midi - 12.0, dur_s=BEAT_S * 0.85, brightness=0.28, rng=rng)
            _add_stereo(synth_bus, pl_lo, t_st, gain=0.22)

    # Glassy cobalt-teal engineering chimes synced ±1f to Beat 2's 7-layer highlight sweeps!
    layer_chimes = [
        (t_sweep_cordura, 65.0, 0.20),  # F4 — Cordura 1000D
        (t_sweep_tpu,     67.0, 0.21),  # G4 — Ripstop TPU
        (t_sweep_kevlar,  68.0, 0.24),  # Ab4 — 30-Ply Golden Kevlar
        (t_sweep_inner,   72.0, 0.26),  # C5 — UHMWPE / SiC / EVA / 3D Mesh
    ]
    for tc, mc, gc in layer_chimes:
        _add_stereo(arp_bus, _synth_layer_ping(mc, dur_s=0.78), tc, gain=gc)

    # Sleek Act 1 dark-cobalt engineering atmosphere (0.20..11.90 s)
    pad_b1 = _synth_engineering_pad([41.0, 48.0, 53.0], dur_s=4.80, attack_s=0.65, release_s=0.65, warmth=0.22, cutoff_hz=1700.0, rng=rng)
    _add_stereo(synth_bus, pad_b1, 0.20, gain=0.14)
    pad_b2 = _synth_engineering_pad([41.0, 48.0, 55.0, 56.0], dur_s=6.95, attack_s=0.55, release_s=0.65, warmth=0.38, cutoff_hz=2300.0, rng=rng)
    _add_stereo(synth_bus, pad_b2, t_explode_cut, gain=0.24)  # Fm9 curious engineering shimmer

    # ══════════════════════════════════════════════════════════════════════════
    # LAYER 3: Act 2 (12.0–28.0 s) Shimmering Arpeggiated Tension Harmonics
    #          Synced to 7,500 m/s Kevlar Stress-Wave -> Softening for Clay Lab
    # ══════════════════════════════════════════════════════════════════════════
    # Supersonic arpeggio cycle in F minor (F4, C5, G5, Ab5, Eb5, C5, Bb4, G4)
    arp_cycle_b3 = [65.0, 72.0, 79.0, 80.0, 75.0, 72.0, 70.0, 67.0]
    # Softened clinical clay harmonic cycle (half-density, calm F minor / Db / Eb color)
    arp_cycle_b4 = [65.0, 72.0, 68.0, 75.0, 65.0, 70.0]

    arp_ptr = 0
    for step in range(n_16ths):
        t_st = step * SIXTEENTH_S
        if t_st < t_stress_cut or t_st >= 27.85:
            continue

        if t_st < t_clay_cut:
            # Beat 3 (12.0..20.5 s): builds smoothly at 12.0s, IGNITES into shimmering
            # 16th-note radial tension harmonics on `stage3_kevlar_touch` (13.00s) & `stress_wave_launch` (13.10s)!
            if t_st < t_kevlar_touch:
                # Sparse anticipation 8th-notes before copper touches Kevlar
                if step % 2 != 0:
                    continue
                shimmer = 0.35
                gain = 0.16
                dur_a = EIGHTH_S * 1.4
            else:
                # Full supersonic 16th-note shimmering arpeggio cascade!
                u_wave = float(np.clip((t_st - t_wave_launch) / max(0.2, t_wave_peak - t_wave_launch), 0.0, 1.0))
                shimmer = 0.55 + 0.45 * math.sin(u_wave * math.pi * 0.85)
                gain = 0.21 + 0.14 * (u_wave ** 0.75)
                dur_a = EIGHTH_S * 1.65

            midi_a = arp_cycle_b3[arp_ptr % len(arp_cycle_b3)]
            arp_ptr += 1
            note = _synth_shimmer_arp_note(midi_a, dur_s=dur_a, shimmer=shimmer, rng=rng)
            # Stereo ping-pong panning simulating radial stress-wave spreading outward across yarns
            pan_wave = 0.62 * math.sin(arp_ptr * 0.95)
            ang = (pan_wave + 1.0) * (math.pi / 4.0)
            note_panned = np.stack([note[:, 0] * math.cos(ang), note[:, 1] * math.sin(ang)], axis=-1)
            _add_stereo(arp_bus, note_panned, t_st, gain=gain)
        else:
            # Beat 4 (20.5..28.0 s): Softens clearly under clinical clay caliper measurement!
            # Sparse dotted-8th/quarter soft harmonic whispers
            if step % 4 not in (0, 2):
                continue
            if step % 8 == 2:
                continue  # leave generous clinical air for narration
            midi_a = arp_cycle_b4[arp_ptr % len(arp_cycle_b4)]
            arp_ptr += 1
            note = _synth_shimmer_arp_note(midi_a, dur_s=BEAT_S * 1.15, shimmer=0.26, rng=rng)
            note = _butter_filter(note, "low", 5200.0, order=2)
            _add_stereo(arp_bus, note, t_st, gain=0.13)

    # Beat 3 dark satin stress-wave tension pad (`Fm11`, swelling at `stress_wave_launch`)
    pad_b3 = _synth_engineering_pad(
        [41.0, 48.0, 55.0, 58.0], dur_s=8.45, attack_s=0.55, release_s=0.70, warmth=0.52, cutoff_hz=2800.0, rng=rng
    )
    _add_stereo(synth_bus, pad_b3, t_stress_cut, gain=0.28)
    # Subtle supersonic crystalline halo at `stress_wave_launch` -> `stress_wave_peak`
    _add_stereo(arp_bus, _synth_layer_ping(77.0, dur_s=1.35), t_wave_launch, gain=0.22)  # F5 radial ignition
    _add_stereo(arp_bus, _synth_layer_ping(80.0, dur_s=1.25), t_wave_peak, gain=0.18)    # Ab5 full weave peak

    # Beat 4 calm clinical clay measurement pad (soft, restrained, carved out of voice)
    pad_b4_a = _synth_engineering_pad(
        [41.0, 48.0, 53.0, 56.0], dur_s=3.80, attack_s=0.50, release_s=0.75, warmth=0.20, cutoff_hz=1550.0, rng=rng
    )
    _add_stereo(synth_bus, pad_b4_a, t_clay_cut, gain=0.19)
    pad_b4_b = _synth_engineering_pad(
        [37.0, 44.0, 51.0, 56.0], dur_s=3.95, attack_s=0.55, release_s=0.60, warmth=0.22, cutoff_hz=1500.0, rng=rng
    )  # Dbmaj9 clinical depth
    _add_stereo(synth_bus, pad_b4_b, 23.95, gain=0.18)

    # ══════════════════════════════════════════════════════════════════════════
    # LAYER 4: Precision 118 BPM Percussion Backbone (Acts 1 & 2) + Beat 7 Loop
    # ══════════════════════════════════════════════════════════════════════════
    for step in range(n_16ths):
        t_st = step * SIXTEENTH_S
        if sil_start - 0.03 <= t_st < sil_end:
            continue

        bar_pos = step % 16
        # Act 3A (28.00..36.00 s) uses its own heavy industrial percussion kit below
        if 28.00 <= t_st < sil_start:
            continue

        pan = -0.24 if (step % 2 == 0) else +0.24

        if t_st < 12.0:
            # Act 1 (0.0..12.0 s): Crisp precision engineering pulse
            if bar_pos in (0, 6, 10):
                kind = "pulse_kick" if bar_pos == 0 else "studio_rim"
                acc = 0.90 if bar_pos == 0 else 0.72
                g = 0.25 if t_st < 5.0 else 0.30
            elif bar_pos % 2 == 0:
                kind = "electro_hat"
                acc = 0.70
                g = 0.17 if t_st < 5.0 else 0.21
            else:
                if t_st < 2.2:
                    continue
                kind = "electro_hat"
                acc = 0.40
                g = 0.14
        elif t_st < 20.50:
            # Beat 3 (12.0..20.5 s): Tight supersonic 16th-note pulse beneath Kevlar wave
            if bar_pos in (0, 8):
                kind = "pulse_kick"
                acc = 0.88
                g = 0.28
            elif bar_pos in (4, 12, 14):
                kind = "studio_rim"
                acc = 0.68
                g = 0.22
            else:
                kind = "electro_hat"
                acc = 0.52 if (bar_pos % 2 == 0) else 0.34
                g = 0.18
        elif t_st < 28.00:
            # Beat 4 (20.5..28.0 s): Softened clinical clay measurement pulse (sparse!)
            if bar_pos == 0:
                kind = "pulse_kick"
                acc = 0.58
                g = 0.17
            elif bar_pos == 8:
                kind = "studio_rim"
                acc = 0.45
                g = 0.13
            elif bar_pos in (4, 12):
                kind = "electro_hat"
                acc = 0.35
                g = 0.10
            else:
                continue
        elif t_st < 42.00:
            # Act 3B (36.32..42.00 s): Authoritative half-time cinematic resolution pulse
            if bar_pos == 0:
                kind = "ind_kick"
                acc = 0.92
                g = 0.36
            elif bar_pos == 8:
                kind = "studio_rim"
                acc = 0.65
                g = 0.22
            elif bar_pos % 4 == 2:
                kind = "electro_hat"
                acc = 0.42
                g = 0.14
            else:
                continue
        else:
            # Beat 7 (42.00..45.00 s): Graceful return to Act 1 precision pulse for seamless loop!
            u7 = float(np.clip((t_st - 42.0) / 3.0, 0.0, 1.0))
            if bar_pos == 0:
                kind = "pulse_kick"
                acc = 0.72 + 0.18 * u7
                g = 0.22
            elif bar_pos in (6, 10):
                kind = "studio_rim"
                acc = 0.55 + 0.15 * u7
                g = 0.18
            elif bar_pos % 2 == 0:
                kind = "electro_hat"
                acc = 0.50 + 0.18 * u7
                g = 0.15
            else:
                continue

        ev_p = _synth_precision_perc(rng, kind=kind, accent=acc)
        _add_stereo(perc_bus, ev_p, t_st, pan=(0.0 if "kick" in kind else pan), gain=g)

    # ══════════════════════════════════════════════════════════════════════════
    # LAYER 5: Act 3A (28.00–36.00 s) Driving Industrial Bass & Filtered Riser
    # ══════════════════════════════════════════════════════════════════════════
    # 1) Driving high-stakes F-minor industrial Reese bass (28.00 s -> 35.98 s)
    reese_dur = max(0.5, (sil_start - 0.015) - 28.00)
    reese_bass = _synth_industrial_reese_bass(dur_s=reese_dur, start_s=28.00)
    _add_stereo(synth_bus, reese_bass, 28.00, gain=0.40)

    # Dark menacing upper tension pad across Beats 5A -> 6A
    pad_3a = _synth_engineering_pad(
        [41.0, 48.0, 56.0, 61.0], dur_s=reese_dur, attack_s=0.25, release_s=0.10, warmth=0.62, cutoff_hz=3200.0, rng=rng
    )  # Fm(b6) high-stakes industrial drone
    _add_stereo(synth_bus, pad_3a, 28.00, gain=0.26)

    # 2) Heavy industrial percussion groove (28.00 s -> 35.92 s)
    for step in range(n_16ths):
        t_st = step * SIXTEENTH_S
        if t_st < 28.00 or t_st >= sil_start - 0.06:
            continue
        u_3a = float(np.clip((t_st - 28.00) / max(0.1, sil_start - 28.00), 0.0, 1.0))
        bar_pos = step % 16

        if bar_pos in (0, 6, 10):
            _add_stereo(
                perc_bus,
                _synth_precision_perc(rng, "ind_kick", accent=0.88 + 0.24 * u_3a),
                t_st,
                pan=0.0,
                gain=0.38 + 0.10 * u_3a,
            )
        if bar_pos in (4, 12):
            _add_stereo(
                perc_bus,
                _synth_precision_perc(rng, "ind_snare", accent=0.84 + 0.26 * u_3a),
                t_st,
                pan=+0.14 if bar_pos == 4 else -0.14,
                gain=0.33 + 0.11 * u_3a,
            )
        if bar_pos % 2 == 1:
            _add_stereo(
                perc_bus,
                _synth_precision_perc(rng, "electro_hat", accent=0.62 + 0.30 * u_3a),
                t_st,
                pan=-0.30 if (step % 4 == 1) else +0.30,
                gain=0.21 + 0.08 * u_3a,
            )

    # Extra contract-synced high-stakes industrial hits on rifle/steel/dwell milestones
    _add_stereo(perc_bus, _synth_precision_perc(rng, "ind_snare", 1.05), t_soft_pierce, pan=-0.22, gain=0.38)
    _add_stereo(perc_bus, _synth_precision_perc(rng, "studio_rim", 1.00), t_soft_exit, pan=+0.26, gain=0.28)
    _add_stereo(perc_bus, _synth_precision_perc(rng, "ind_snare", 1.15), t_steel_hit, pan=+0.22, gain=0.44)
    _add_stereo(perc_bus, _synth_precision_perc(rng, "studio_rim", 1.05), t_steel_neck, pan=-0.32, gain=0.32)
    _add_stereo(perc_bus, _synth_precision_perc(rng, "ind_kick", 1.10), t_ceramic_cut, pan=0.0, gain=0.42)
    _add_stereo(perc_bus, _synth_precision_perc(rng, "ind_snare", 1.18), t_ceramic_dwell, pan=0.0, gain=0.40)

    # 3) Rising filtered percussion & harmonic riser peaking at exact 35.98 s!
    riser_start = 32.35
    riser_peak_s = sil_start - 0.012  # Peaks at ~35.988 s right into the 8ms fade to dead silence!
    riser = _synth_filtered_perc_riser(rng, dur_s=max(0.5, riser_peak_s - riser_start))
    _add_stereo(synth_bus, riser, riser_start, gain=0.64)

    # ══════════════════════════════════════════════════════════════════════════
    # LAYER 6: Act 3B (36.317–45.00 s) Massive Heroic Low-Brass & String Swell
    # ══════════════════════════════════════════════════════════════════════════
    # Colossal F minor low-brass braam + sub explosion right on `bgm_resume` (36.317 s)!
    heroic_braam = _synth_heroic_brass_braam(rng, dur_s=3.15)
    _add_stereo(synth_bus, heroic_braam, sil_end, gain=0.66)
    _add_stereo(perc_bus, _synth_precision_perc(rng, "ind_kick", accent=1.18), sil_end, pan=0.0, gain=0.50)

    # Heroic F minor resolution chord arc (`Fm -> Dbmaj7 -> Ebadd9 -> Fm9/F5`)
    act3b_chords = [
        # (start_s, dur_s, midis, brass_amt, string_air, cutoff_hz, gain)
        (sil_end + 0.04,        2.05, [29.0, 36.0, 41.0, 44.0, 48.0, 53.0, 60.0, 65.0], 0.85, 0.72, 4100.0, 0.44),  # Fm heroic
        (t_uhmwpe_peak - 0.08,  2.25, [37.0, 44.0, 48.0, 53.0, 56.0, 60.0, 65.0],       0.74, 0.80, 4200.0, 0.45),  # Dbmaj7 catch swell!
        (40.00,                 2.25, [39.0, 46.0, 53.0, 55.0, 58.0, 63.0, 67.0],       0.68, 0.78, 3900.0, 0.42),  # Ebadd9 heroic lift
        (t_finale_cut - 0.04,   2.70, [29.0, 36.0, 41.0, 48.0, 55.0, 56.0, 60.0],       0.38, 0.56, 2600.0, 0.34),  # Fm9 warm survivor resolve
    ]
    for st_s, d_s, midis, b_amt, s_air, cut_hz, gn in act3b_chords:
        chord = _synth_heroic_brass_strings(
            midis,
            dur_s=d_s,
            attack_s=0.22,
            release_s=0.62,
            brass_amt=b_amt,
            string_air=s_air,
            cutoff_hz=cut_hz,
        )
        _add_stereo(synth_bus, chord, st_s, gain=gn)

    # Warm crystalline harmonic shimmer on `plate_tilt` (42.67 s) & subtle Beat 7 return plucks
    _add_stereo(arp_bus, _synth_layer_ping(72.0, dur_s=1.10), t_plate_tilt, gain=0.16)  # C5 golden glint
    b7_echo_plucks = [
        (42.712, 53.0, 0.44, 0.21),  # F3
        (43.220, 60.0, 0.42, 0.19),  # C4
        (43.729, 56.0, 0.44, 0.20),  # Ab3
        (44.237, 55.0, 0.42, 0.18),  # G3 -> leads magnetically back to F3 at 0.00s!
    ]
    for tp, mp, dp, gp in b7_echo_plucks:
        _add_stereo(synth_bus, _synth_precision_pluck(mp, dur_s=dp, brightness=0.34, rng=rng), tp, gain=gp)

    # ══════════════════════════════════════════════════════════════════════════
    # BUS COHESION, STEREO PING-PONG DELAY, REVERB & VOCAL-POCKET EQ CARVE
    # ══════════════════════════════════════════════════════════════════════════
    # 118 BPM tempo-locked stereo ping-pong echo on shimmering arp & upper synth (>340 Hz)
    arp_hi = _butter_filter(arp_bus, "high", 340.0, order=2)
    d_l = int(round(SIXTEENTH_S * 1.5 * SR))   # dotted-16th L tap (~190.7 ms)
    d_r = int(round(SIXTEENTH_S * 3.0 * SR))   # dotted-8th R tap (~381.4 ms)
    arp_echo = np.zeros_like(arp_bus, dtype=np.float32)
    arp_echo[d_l:, 0] += arp_hi[:-d_l, 1] * 0.28
    arp_echo[d_r:, 1] += arp_hi[:-d_r, 0] * 0.24
    arp_wide = arp_bus + arp_echo

    synth_hi = _butter_filter(synth_bus, "high", 280.0, order=2)
    d_sl = int(round(SIXTEENTH_S * 0.5 * SR))  # 32nd-note L micro-width (~63.6 ms)
    d_sr = int(round(SIXTEENTH_S * 1.0 * SR))  # 16th-note R micro-width (~127.1 ms)
    synth_echo = np.zeros_like(synth_bus, dtype=np.float32)
    synth_echo[d_sl:, 0] += synth_hi[:-d_sl, 1] * 0.19
    synth_echo[d_sr:, 1] += synth_hi[:-d_sr, 0] * 0.19
    synth_wide = synth_bus + synth_echo

    # Sub stays 100% dry & mono-centered; synth gets scoring hall; arp gets lush shimmer; perc stays tight
    synth_wet = _precision_hall_reverb(synth_wide, wet=0.16, mode="scoring")
    arp_wet = _precision_hall_reverb(arp_wide, wet=0.26, mode="shimmer")
    perc_wet = _precision_hall_reverb(perc_bus, wet=0.08, mode="tight")
    bus = (sub_bus + synth_wet + arp_wet + perc_wet).astype(np.float32)

    # Clean sub-28 Hz rumble while preserving full F1 (43.65 Hz) punch
    bus = _butter_filter(bus, "high", 28.0, order=2)

    # MANDATORY VOCAL-POCKET MIDRANGE CARVE (250–3500 Hz) for `en-US-BrianNeural` clarity:
    # 1) Broad -3.8 dB saddle centered at geometric mean sqrt(250 * 3500) = 935 Hz (Q=0.45)
    # 2) Focused -1.5 dB consonant/presence pocket at 2600 Hz (Q=1.10)
    bus = _peaking_eq(bus, freq=935.0, q=0.45, gain_db=-3.8)
    bus = _peaking_eq(bus, freq=2600.0, q=1.10, gain_db=-1.5)

    # Silky top-end anti-harshness polish
    bus = _butter_filter(bus, "low", 14800.0, order=2)

    # ══════════════════════════════════════════════════════════════════════════
    # SEAMLESS LOOP CROSSFADE (44.50–45.00 s -> 0.00 s)
    # ══════════════════════════════════════════════════════════════════════════
    xfade_start = 44.50
    xfade_mask = t_f32 >= xfade_start
    if np.any(xfade_mask):
        t_xf = t_all[xfade_mask]
        u_xf = np.clip((t_xf - xfade_start) / (DURATION_S - xfade_start), 0.0, 1.0).astype(np.float32)
        w_in = 0.5 * (1.0 - np.cos(math.pi * u_xf))
        w_out = 1.0 - w_in

        # Phase-locked F1/F2 sub continuation (`t - 45.0` reaches exact phase 0.0 at t=45.000 s == t=0.000 s!)
        loop_sub = _build_precision_sub_pulse(t_xf, phase_offset_s=DURATION_S) * 0.31
        tp_xf = t_xf - DURATION_S
        loop_anchor = (
            np.sin(2.0 * math.pi * F2_HZ * tp_xf) * 0.05
            + np.sin(2.0 * math.pi * (C2_HZ * 2.0) * tp_xf) * 0.035
        ).astype(np.float32)
        loop_target = np.stack([loop_sub + loop_anchor, loop_sub + loop_anchor], axis=-1).astype(np.float32)
        loop_target += perc_wet[xfade_mask] * 1.10
        bus[xfade_mask] = bus[xfade_mask] * w_out[:, None] + loop_target * w_in[:, None]

    # ══════════════════════════════════════════════════════════════════════════
    # EXACT 317 ms CLIMAX TOTAL DIGITAL SILENCE DROP (36.000 s .. 36.317 s)
    # Applied POST-reverb, POST-echo & POST-EQ with 8 ms anti-click fades!
    # ══════════════════════════════════════════════════════════════════════════
    mute_mask = np.ones(TOTAL_SAMPLES, dtype=np.float32)
    fade_s = 0.008  # Exact 8 ms raised-cosine anti-click fades at edges

    s0_idx = int(round(sil_start * SR))
    s1_idx = int(round(sil_end * SR))
    fade_n = int(round(fade_s * SR))

    # Exact 100% digital zero across [s0_idx, s1_idx]
    mute_mask[s0_idx : s1_idx + 1] = 0.0

    # Smooth 8 ms fade-out immediately preceding sil_start
    pre_start = max(0, s0_idx - fade_n)
    if s0_idx > pre_start:
        u_pre = np.linspace(0.0, 1.0, s0_idx - pre_start, endpoint=False, dtype=np.float32)
        mute_mask[pre_start:s0_idx] = 0.5 * (1.0 + np.cos(math.pi * u_pre))

    # Smooth 8 ms fade-in immediately following sil_end
    post_end = min(TOTAL_SAMPLES, s1_idx + 1 + fade_n)
    if post_end > s1_idx + 1:
        u_post = np.linspace(0.0, 1.0, post_end - (s1_idx + 1), endpoint=True, dtype=np.float32)
        mute_mask[s1_idx + 1 : post_end] = 0.5 * (1.0 - np.cos(math.pi * u_post))

    bus *= mute_mask[:, None]

    # ══════════════════════════════════════════════════════════════════════════
    # BROADCAST HEADROOM NORMALIZATION, SOFT-KNEE GLUE & ZERO-CLICK GUARD
    # ══════════════════════════════════════════════════════════════════════════
    rms = float(np.sqrt(np.mean(bus.astype(np.float64) ** 2) + 1e-12))
    bus *= 0.195 / max(1e-5, rms)

    # Transparent musical soft-knee glue (~ -14.8 dBFS RMS with punchy crest factor)
    bus = (0.86 * np.tanh(bus / 0.86)).astype(np.float32)

    peak = float(np.max(np.abs(bus)))
    if peak > 0.85:
        bus *= 0.85 / peak

    # Re-enforce 100% exact digital 0.000000 across [sil_start, sil_end] post-scaling!
    bus[s0_idx : s1_idx + 1, :] = 0.0

    # Micro 5 ms boundary anti-click taper
    micro = int(round(0.005 * SR))
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]

    return bus.astype(np.float32)


def _resolve_silence_window(ep_path: Path) -> tuple[float, float]:
    """Lock climax silence drop strictly to `explainer_contract.EV` (317 ms: 36.000 s -> 36.317 s)."""
    ev_start = _ev_s("bgm_silence_start")          # 2160 / 60 = 36.000000 s
    ev_end = _ev_s("bgm_resume")                   # 2179 / 60 = 36.316667 s (316.67 ms ~ 317 ms)
    tl_path = ep_path / "config" / "timeline.json"
    if tl_path.exists():
        tl = json.loads(tl_path.read_text(encoding="utf-8"))
        win = tl.get("audio", {}).get("bgmSilenceWindowS")
        if isinstance(win, (list, tuple)) and len(win) == 2:
            s0 = min(ev_start, float(win[0]))
            s1 = max(ev_end, float(win[1]))
            return (s0, s1)
    return (ev_start, ev_end)


def build_bgm_stem(ep_dir: Path | str | None = None) -> Path:
    """
    Generate, verify, and write `audio/output/bgm_stem.wav` (48000 Hz, stereo,
    exact 45.000 s = 2,160,000 samples) for `how-bulletproof-jacket-works-explained`.
    """
    ep_path = Path(ep_dir).resolve() if ep_dir is not None else EPISODE_ROOT
    out_path = ep_path / "audio" / "output" / "bgm_stem.wav"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    sil_start, sil_end = _resolve_silence_window(ep_path)
    stem = compose_bgm_array(sil_start, sil_end)

    # Strict DSP & contract assertions
    assert stem.shape == (TOTAL_SAMPLES, CHANNELS), f"Unexpected shape: {stem.shape}"
    assert np.all(np.isfinite(stem)), "BGM stem contains NaN or Inf!"

    s0 = int(round(sil_start * SR))
    s1 = int(round(sil_end * SR))
    drop_peak = float(np.max(np.abs(stem[s0 : s1 + 1])))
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

    rb_drop_peak = float(np.max(np.abs(readback[s0 : s1 + 1])))
    assert rb_drop_peak == 0.0, f"Written WAV silence drop failed: peak={rb_drop_peak}"

    # Verify strict 36.01..36.30 s interior silence check
    chk0 = int(round(36.01 * SR))
    chk1 = int(round(36.30 * SR))
    rb_inner_peak = float(np.max(np.abs(readback[chk0:chk1])))
    assert rb_inner_peak == 0.0, f"Interior silence 36.01..36.30 s failed: peak={rb_inner_peak}"

    rms_db = 20.0 * math.log10(max(1e-9, float(np.sqrt(np.mean(readback.astype(np.float64) ** 2)))))
    peak_db = 20.0 * math.log10(max(1e-9, float(np.max(np.abs(readback)))))
    print(
        f"[BGM] Verified {out_path}: {SR} Hz {CHANNELS}ch PCM_16, "
        f"{TOTAL_SAMPLES:,} samples ({DURATION_S:.3f} s @ {BPM:.0f} BPM F minor), "
        f"RMS={rms_db:.2f} dBFS, Peak={peak_db:.2f} dBFS, "
        f"SilenceDrop({sil_start:.3f}s..{sil_end:.3f}s = {(sil_end - sil_start) * 1000.0:.1f} ms) "
        f"max_abs={rb_drop_peak:.6f} (36.01..36.30s max_abs={rb_inner_peak:.6f})"
    )
    return out_path


def main() -> None:
    build_bgm_stem(EPISODE_ROOT)


if __name__ == "__main__":
    main()
