"""
gen_bgm.py — V16 Bespoke 35.0s 3-Act Dynamic Score + Funny Swagger Finale (v2.0) for
`episodes/how-bulletproof-jacket-works-explained/`
("How a Bulletproof Jacket Stops a Bullet (Step-by-Step All Layers)",
60 fps, 2100 frames, 35.000 s = 1,680,000 samples @ 48000 Hz stereo).

100% Zero-Clone Creative Musical DNA (F minor @ 118 BPM, Vocal-Pocket Carved 250–3500 Hz):
  - Key & Tempo: F minor @ 118 BPM
      * F1 = 43.65 Hz, Ab1 = 51.91 Hz, Bb1 = 58.27 Hz, C2 = 65.41 Hz,
        Db2 = 69.30 Hz, Eb2 = 77.78 Hz, F2 = 87.31 Hz
      * 118 BPM -> BEAT_S = 0.508475 s, EIGHTH_S = 0.254237 s, SIXTEENTH_S = 0.127119 s
  - Act 1 (0.00–13.50 s, Beats 1–3 — Gunshot & 5s Slow-Mo Bullet Tracking -> Chest Hit):
      Sleek cinematic low-sub pulse (F1/F2) + atmospheric high-speed time-dilation shimmer
      blooming on `bullet_barrel_exit` (1.333 s) across the 5.0 s slow-mo runway (`4.50–9.50 s`)
      and building intensity straight into the `10.000 s` SWAT chest hit (`vest_hit_9mm`)!
  - Act 2 (13.50–18.86 s, Beat 4 — Layers 1 & 2 Cutaway):
      Clean inquisitive precision-engineering 16th-note arpeggio pulse synced ±1f to
      `layer1_cordura_rip` (14.750 s) and `layer2_tpu_pierce` (16.833 s), rising tightly
      with an accelerating filtered tension riser straight into `18.86 s`!
  - EXACT CLIMAX SILENCE DROP (18.867 s .. 19.167 s, f=1132..1150 = exact 300.0 ms):
      Locked strictly to `C.EV["bgm_silence_start"]` (1132 -> 18.867 s) through
      `C.EV["bgm_resume"]` (1150 -> 19.167 s). Applied POST-reverb, POST-echo, POST-EQ,
      and re-enforced POST-normalization with 8 ms raised-cosine anti-click edges so
      every sample inside [18.867 s, 19.167 s] is exact 0.000000 digital silence while
      the bullet slams into Layer 3 Golden Kevlar (`19.000 s`)!
  - Act 3A (19.17–31.00 s, Beats 5–6 — Kevlar Catch + UHMWPE Stop + Cushion):
      Massive F-minor golden-catch sub-braam + triumphant driving cinematic synth-strings
      & bass (`Fm -> Dbmaj7 -> Ebadd9 -> Fm9`) resolving cleanly across `stress_wave_peak`
      (22.500 s), `bullet_mushroom_peak` (24.500 s), `layer4_uhmwpe_stop` (26.250 s),
      `layer5_foam_cushion_peak` (28.500 s), and `layer6_mesh_disperse` (29.833 s)!
  - Act 3B (31.00–35.00 s, Beat 7 — FUNNY COOL SURVIVOR FINALE!):
      Playful, confident, swaggering F-minor pentatonic funk/cinematic bass groove + crisp
      muted funk plucks & dry tight snap-beat matching the bodyguard's bullet-pluck
      (`32.083 s`), smug flick (`32.867 s`), and shoulder dust-brush (`33.467 s`),
      crossfading cleanly across `34.40–35.00 s -> 0.00 s` for a phase-locked seamless loop!
  - Vocal-Pocket Midrange Carve (250–3500 Hz):
      Broad -3.8 dB saddle at 935 Hz (Q=0.45) + -1.5 dB articulation pocket at 2600 Hz
      (Q=1.10) so `en-US-BrianNeural` cuts through effortlessly.
"""
from __future__ import annotations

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
DURATION_S = float(C.DURATION_S)             # 35.000 s
TOTAL_SAMPLES = int(round(DURATION_S * SR))  # Exact 1,680,000 samples

# 118 BPM => BEAT_S = 0.508475 s, EIGHTH_S = 0.254237 s, SIXTEENTH_S = 0.127119 s
BPM = 118.0
BEAT_S = 60.0 / BPM
EIGHTH_S = BEAT_S * 0.5
SIXTEENTH_S = BEAT_S * 0.25

# Exact F minor fundamental anchors (Hz)
F1_HZ = 43.653529    # MIDI 29 (F1)
AB1_HZ = 51.913087   # MIDI 32 (Ab1)
BB1_HZ = 58.270470   # MIDI 34 (Bb1)
C2_HZ = 65.406391    # MIDI 36 (C2)
DB2_HZ = 69.295658   # MIDI 37 (Db2)
EB2_HZ = 77.781746   # MIDI 39 (Eb2)
F2_HZ = 87.307058    # MIDI 41 (F2)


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
        taps_l = [(9, 0.30), (19, 0.22), (37, 0.14), (61, 0.08)]
        taps_r = [(11, 0.29), (23, 0.21), (43, 0.13), (67, 0.07)]
        band = (320.0, 6200.0)
    elif mode == "shimmer":
        taps_l = [(21, 0.36), (43, 0.29), (79, 0.22), (127, 0.16), (181, 0.11), (241, 0.07)]
        taps_r = [(27, 0.35), (53, 0.28), (89, 0.21), (139, 0.15), (197, 0.10), (257, 0.07)]
        band = (300.0, 8200.0)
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


# ── Bespoke 3-Act + Swagger Finale F-Minor Synthesizers ──────────────────────

def _build_cinematic_sub_pulse(t_arr: np.ndarray, phase_offset_s: float = 0.0) -> np.ndarray:
    """Sleek cinematic F1 (43.65 Hz) + F2 (87.31 Hz) low-sub pulse locked to 118 BPM."""
    tp = t_arr - phase_offset_s
    eighth_ph = (t_arr / EIGHTH_S) % 1.0
    beat_idx = np.floor(t_arr / EIGHTH_S).astype(np.int64) % 4
    accent_map = np.array([1.00, 0.74, 0.88, 0.78], dtype=np.float32)
    step_acc = accent_map[beat_idx]
    env = (0.58 + 0.42 * np.exp(-4.0 * eighth_ph)).astype(np.float32) * step_acc

    wave_sub = (
        np.sin(2.0 * math.pi * F1_HZ * tp) * 0.70
        + np.sin(2.0 * math.pi * F2_HZ * tp) * 0.28
        + np.sin(2.0 * math.pi * (F2_HZ * 1.5) * tp) * 0.05
    ).astype(np.float32)
    return np.tanh(wave_sub * env * 1.12).astype(np.float32)


def _synth_sub_punch(freq_hz: float, dur_s: float = 0.40, drop_amt: float = 0.90) -> np.ndarray:
    """Tight precision sub-bass punch synced ±1f to ballistic milestones."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f_inst = freq_hz * (1.0 + drop_amt * np.exp(-34.0 * t))
    ph = 2.0 * math.pi * np.cumsum(f_inst, dtype=np.float64) / float(SR)
    env = np.clip(t / 0.003, 0.0, 1.0) * np.exp(-5.4 * t)
    y = (np.sin(ph).astype(np.float32) * 0.82 + np.sin(2.0 * ph).astype(np.float32) * 0.20) * env
    return np.tanh(y * 1.18).astype(np.float32)


def _synth_time_dilation_shimmer(
    dur_s: float,
    rng: np.random.Generator,
    intensity_rise: float = 1.0,
) -> np.ndarray:
    """
    Act 1 high-speed slow-motion bullet-tracking time-dilation shimmer (1.33 s -> 10.00 s).
    Combines ethereal Doppler-gliding crystalline F-minor glass harmonics (`F4, C5, G5, Ab5, F6`)
    with airy high-speed stereo wind-wash that builds smoothly straight into the 10.0s chest hit!
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = np.clip(t / max(0.05, dur_s), 0.0, 1.0)

    att = np.clip(t / 0.35, 0.0, 1.0) ** 1.4
    rel = np.clip((dur_s - t) / 0.04, 0.0, 1.0)
    swell = (0.34 + 0.66 * (u ** 1.35) * intensity_rise) * att * rel

    # Slow hypnotic stereo phase-drift & subtle upward pitch-dilation right before impact
    pitch_lift = 1.0 + 0.018 * (u ** 2.6)
    lfo_l = 0.84 + 0.16 * np.sin(2.0 * math.pi * 0.42 * t)
    lfo_r = 0.84 + 0.16 * np.sin(2.0 * math.pi * 0.42 * t + 1.57)

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    # High crystalline Fm9 harmonics sitting cleanly ABOVE voice core!
    harm_midis = [
        (65.0, 0.32, -0.58),  # F4
        (72.0, 0.36, +0.62),  # C5
        (79.0, 0.28, -0.74),  # G5 (sleek cinematic 9th)
        (80.0, 0.26, +0.76),  # Ab5 (minor tension)
        (89.0, 0.18, -0.84),  # F6 (glassy time-dilation halo)
    ]
    for idx, (m, wt, pan_c) in enumerate(harm_midis):
        f0 = _midi_hz(m)
        for v_i, (det_c, p_off) in enumerate(((-9.0, -0.18), (+9.5, +0.18))):
            f_inst = f0 * (2.0 ** (det_c / 1200.0)) * pitch_lift
            ph = (1.37 * (idx * 2 + v_i)) + 2.0 * math.pi * np.cumsum(f_inst, dtype=np.float64) / float(SR)
            mod = 0.35 * (0.3 + 0.7 * u) * np.sin(2.0 * ph + 0.4 * idx)
            voice = (np.sin(ph + mod).astype(np.float32) * 0.72 + np.sin(2.0 * ph).astype(np.float32) * 0.24) * wt
            ang = (float(np.clip(pan_c + p_off, -0.94, 0.94)) + 1.0) * (math.pi / 4.0)
            out_l += voice * math.cos(ang)
            out_r += voice * math.sin(ang)

    # Silky high-speed air-vortex shimmer bed (4.2–11.5 kHz) rising into 10.0s hit
    air = rng.standard_normal((n, 2)).astype(np.float32)
    air_mid = _butter_filter(air, "band", (2200.0, 5800.0), order=2)
    air_hi = _butter_filter(air, "band", (5500.0, 12200.0), order=2)
    air_bed = air_mid * (0.04 + 0.06 * u)[:, None] + air_hi * (0.03 + 0.11 * (u ** 1.8))[:, None]

    st = np.stack([out_l * lfo_l, out_r * lfo_r], axis=-1) * 0.28 + air_bed
    st *= swell[:, None]
    return _butter_filter(st, "high", 360.0, order=2).astype(np.float32)


def _synth_precision_pluck(
    midi: float,
    dur_s: float,
    brightness: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Crisp inquisitive FM/analog precision-engineering arpeggio pluck (Act 2 Layers 1–2)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)

    att = np.clip(t / 0.0022, 0.0, 1.0)
    rel = np.clip((dur_s - t) / 0.024, 0.0, 1.0)
    amp_env = att * rel * np.exp(-7.4 * t)
    fm_env = att * np.exp(-26.0 * t) * (0.45 + 0.95 * float(np.clip(brightness, 0.0, 1.0)))

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    for det_c, pl, pr, ph0 in ((-4.2, 0.84, 0.28, 0.2), (+4.5, 0.28, 0.84, 1.9)):
        fc = f0 * (2.0 ** (det_c / 1200.0))
        mod = np.sin(2.0 * math.pi * (fc * 2.0) * t + ph0 * 0.5) * fm_env
        mod3 = np.sin(2.0 * math.pi * (fc * 3.0) * t) * (fm_env * 0.35)
        car = np.sin(ph0 + 2.0 * math.pi * fc * t + 1.45 * mod + 0.58 * mod3)
        sub_body = np.sin(ph0 + 2.0 * math.pi * fc * t) * 0.45
        voice = (car * 0.65 + sub_body) * amp_env
        out_l += voice * pl
        out_r += voice * pr

    snap = rng.standard_normal((n, 2)).astype(np.float32) * np.exp(-340.0 * t)[:, None]
    snap = _butter_filter(snap, "band", (2800.0, 8200.0), order=2) * (0.06 + 0.06 * brightness)

    st = np.stack([out_l * 0.46, out_r * 0.46], axis=-1) + snap
    cutoff = 1100.0 + 2500.0 * float(np.clip(brightness, 0.0, 1.0))
    return _butter_filter(st, "low", cutoff, order=2).astype(np.float32)


def _synth_layer_ping(midi: float, dur_s: float = 0.76) -> np.ndarray:
    """Glassy harmonic ping synced ±1f to cutaway layer transitions & golden Kevlar wave."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)
    att = np.clip(t / 0.005, 0.0, 1.0)
    env1 = att * np.exp(-3.6 * t)
    env2 = att * np.exp(-8.4 * t)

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
    """Crystalline FM-glass arpeggio harmonic for golden Kevlar web tension."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)

    att = np.clip(t / 0.0035, 0.0, 1.0)
    rel = np.clip((dur_s - t) / 0.042, 0.0, 1.0)
    env_main = att * rel * np.exp(-5.2 * t)
    env_spark = att * np.exp(-15.5 * t)

    mod_l = np.sin(2.0 * math.pi * (f0 * 2.0) * t) * (0.62 * shimmer * env_spark)
    mod_r = np.sin(2.0 * math.pi * (f0 * 2.003) * t + 0.9) * (0.62 * shimmer * env_spark)
    car_l = np.sin(2.0 * math.pi * f0 * t + mod_l) * 0.56 * env_main
    car_r = np.sin(2.0 * math.pi * (f0 * 1.002) * t + 0.6 + mod_r) * 0.56 * env_main

    over_l = np.sin(2.0 * math.pi * (f0 * 2.0) * t + 0.3) * (0.25 * shimmer) * env_spark
    over_r = np.sin(2.0 * math.pi * (f0 * 1.999) * t + 1.5) * (0.25 * shimmer) * env_spark

    air = rng.standard_normal((n, 2)).astype(np.float32) * (env_spark[:, None] * 0.035 * shimmer)
    air = _butter_filter(air, "band", (4200.0, 11500.0), order=2)

    st = np.stack([car_l + over_l, car_r + over_r], axis=-1).astype(np.float32) + air
    return _butter_filter(st, "band", (360.0, 12500.0), order=2)


def _synth_perc(rng: np.random.Generator, kind: str, accent: float) -> np.ndarray:
    """Precision cinematic + tight swagger-funk studio percussion kit."""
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

    if kind == "funk_kick":
        # Tight dry punchy swagger kick (52 Hz fundamental snap, zero mud)
        dur = 0.16
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        f_inst = 52.0 * (1.0 + 3.2 * np.exp(-68.0 * t))
        ph = 2.0 * math.pi * np.cumsum(f_inst, dtype=np.float64) / float(SR)
        body = np.sin(ph).astype(np.float32) * np.exp(-18.5 * t)
        beater = rng.standard_normal(n).astype(np.float32) * np.exp(-320.0 * t)
        beater = _butter_filter(beater, "band", (2000.0, 6200.0), order=2) * 0.28
        att = np.clip(t / 0.0008, 0.0, 1.0)
        return (np.tanh((body * 0.94 + beater) * 1.24) * att * float(accent)).astype(np.float32)

    if kind == "funk_snap":
        # Crisp dry finger-snap / tight funk rim-clap for Beat 7 swagger!
        dur = 0.095
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        # Triple-micro-flam clap bursts (0 ms, 7 ms, 13 ms) + crisp woodbody pop
        nz = rng.standard_normal(n).astype(np.float32)
        flam = (
            np.exp(-190.0 * t)
            + 0.72 * np.where(t >= 0.007, np.exp(-170.0 * np.maximum(0.0, t - 0.007)), 0.0)
            + 0.85 * np.where(t >= 0.013, np.exp(-62.0 * np.maximum(0.0, t - 0.013)), 0.0)
        ).astype(np.float32)
        clap = _butter_filter(nz * flam, "band", (1500.0, 7800.0), order=2) * 0.78
        pop = np.sin(2.0 * math.pi * 1680.0 * t) * np.exp(-130.0 * t) * 0.24
        att = np.clip(t / 0.0005, 0.0, 1.0)
        return (np.tanh((clap + pop) * 1.22) * att * float(accent)).astype(np.float32)

    if kind == "electro_hat":
        dur = 0.036
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        nz = rng.standard_normal(n).astype(np.float32)
        env = np.clip(t / 0.0004, 0.0, 1.0) * np.exp(-155.0 * t)
        hi = _butter_filter(nz * env, "band", (6800.0, 13400.0), order=2)
        ring = np.sin(2.0 * math.pi * 8420.0 * t + 0.5 * np.sin(2.0 * math.pi * 5310.0 * t))
        return ((hi * 0.86 + ring * env * 0.14) * float(accent)).astype(np.float32)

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

    if kind == "cine_kick":
        dur = 0.28
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float32) / float(SR)
        f_inst = F1_HZ * (1.0 + 3.0 * np.exp(-44.0 * t))
        ph = 2.0 * math.pi * np.cumsum(f_inst, dtype=np.float64) / float(SR)
        body = np.sin(ph).astype(np.float32) * np.exp(-9.6 * t)
        grit = np.sin(2.0 * ph).astype(np.float32) * np.exp(-16.0 * t) * 0.28
        click = rng.standard_normal(n).astype(np.float32) * np.exp(-210.0 * t)
        click = _butter_filter(click, "band", (900.0, 4400.0), order=2) * 0.28
        att = np.clip(t / 0.0012, 0.0, 1.0)
        return (np.tanh((body + grit + click) * 1.40) * att * float(accent)).astype(np.float32)

    # "tight_snare" — crisp rising tension snare for Act 2 build into 18.86 s
    dur = 0.17
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    punch = np.sin(2.0 * math.pi * 220.0 * t * (1.0 + 0.5 * np.exp(-62.0 * t))) * np.exp(-34.0 * t) * 0.52
    nz = rng.standard_normal(n).astype(np.float32) * np.exp(-30.0 * t)
    nz = _butter_filter(nz, "band", (1900.0, 9600.0), order=2) * 0.72
    att = np.clip(t / 0.0008, 0.0, 1.0)
    return (np.tanh((punch + nz) * 1.30) * att * float(accent)).astype(np.float32)


def _synth_engineering_pad(
    midis: list[float],
    dur_s: float,
    attack_s: float = 0.55,
    release_s: float = 0.65,
    warmth: float = 0.42,
    cutoff_hz: float = 2300.0,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Sleek dark-cinematic engineering synth pad."""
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
        st += air * (np.stack([env_l, env_r], axis=-1) * 0.014 * warmth)

    return _butter_filter(st, "low", cutoff_hz, order=2).astype(np.float32)


def _synth_tight_climax_riser(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """
    Tight Act 2 precision tension riser peaking right at 18.855 s into the 300 ms silence drop!
    Combines accelerating filtered snare/rim hits + gliding F-minor harmonic riser + turbine wash.
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    u = np.clip(t / max(0.05, dur_s), 0.0, 1.0)
    ramp = (u ** 1.85) * np.clip((dur_s - t) / 0.008, 0.0, 1.0)

    # 1) Accelerating filtered percussion roll
    roll_bus = np.zeros((n, 2), dtype=np.float32)
    t_hit = 0.0
    hit_i = 0
    while t_hit < dur_s - 0.016:
        uh = float(np.clip(t_hit / max(0.05, dur_s), 0.0, 1.0))
        kind = "tight_snare" if (uh > 0.45) else "studio_rim"
        pan = -0.34 if (hit_i % 2 == 0) else +0.34
        hit = _synth_perc(rng, kind, accent=0.42 + 0.72 * (uh ** 1.45))
        _add_stereo(roll_bus, hit, t_hit, pan=pan, gain=0.34 + 0.52 * (uh ** 1.35))
        step_s = max(0.036, EIGHTH_S * (1.0 - 0.80 * (uh ** 1.20)))
        t_hit += step_s
        hit_i += 1

    r_lo = _butter_filter(roll_bus, "band", (280.0, 1900.0), order=2)
    r_hi = _butter_filter(roll_bus, "band", (1500.0, 8800.0), order=2)
    roll_swept = r_lo * (1.0 - 0.62 * u)[:, None] + r_hi * (0.25 + 1.00 * (u ** 1.4))[:, None]

    # 2) Gliding F-minor harmonic riser (F2->F4, C3->C5, Ab3->F5)
    f1 = _midi_hz(41.0) * (2.0 ** (2.0 * (u ** 1.45)))
    f2 = _midi_hz(48.0) * (2.0 ** (2.0 * (u ** 1.45)))
    f3 = _midi_hz(56.0) * (2.0 ** (1.75 * (u ** 1.35)))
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
    tone_lo = _butter_filter(tone_st, "low", 1050.0, order=2)
    tone_hi = _butter_filter(tone_st, "band", (900.0, 6600.0), order=2)
    tone_swept = (tone_lo * (1.0 - 0.5 * u)[:, None] + tone_hi * (0.20 + 0.95 * (u ** 1.55))[:, None]) * ramp[:, None]

    # 3) Sweeping air wash + rising F1->F2 sub
    nz = rng.standard_normal((n, 2)).astype(np.float32)
    nz_hi = _butter_filter(nz, "band", (2600.0, 9800.0), order=2)
    nz_swept = nz_hi * ((u ** 1.9) * 0.48)[:, None] * ramp[:, None]

    f_sub = F1_HZ * (1.0 + 1.0 * (u ** 2.0))
    ph_sub = 2.0 * math.pi * np.cumsum(f_sub, dtype=np.float64) / float(SR)
    sub = np.sin(ph_sub).astype(np.float32) * 0.36 * ramp

    st = roll_swept * 0.68 + tone_swept * 0.54 + nz_swept * 0.44 + np.stack([sub, sub], axis=-1)
    return np.tanh(st * 1.16).astype(np.float32)


def _synth_golden_catch_braam(rng: np.random.Generator, dur_s: float = 2.95) -> np.ndarray:
    """
    Massive triumphant F-minor low-brass & sub impact launching right on `bgm_resume` (19.167 s),
    immediately after the 300 ms dead-silent golden Kevlar impact!
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)

    f_drop = F1_HZ * (1.0 + 1.55 * np.exp(-22.0 * t))
    ph_drop = 2.0 * math.pi * np.cumsum(f_drop, dtype=np.float64) / float(SR)
    sub_att = np.clip(t / 0.008, 0.0, 1.0)
    sub_core = (
        np.sin(ph_drop).astype(np.float32) * 0.60 * np.exp(-0.90 * t)
        + np.sin(2.0 * math.pi * C2_HZ * t) * 0.34 * np.exp(-1.00 * t)
        + np.sin(2.0 * math.pi * F2_HZ * t) * 0.34 * np.exp(-0.96 * t)
    ) * sub_att

    brass_env = np.clip(t / 0.022, 0.0, 1.0) * np.exp(-0.68 * t) * np.clip((dur_s - t) / 0.45, 0.0, 1.0)
    blare_env = np.clip(t / 0.028, 0.0, 1.0) * np.exp(-1.50 * t)

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    chord_notes = [
        (29.0, 0.12, 0.48),  # F1
        (36.0, 0.30, 0.44),  # C2
        (41.0, 0.48, 0.52),  # F2
        (44.0, 0.62, 0.36),  # Ab2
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
            ) * (0.19 * weight)
            pan = float(np.clip(p_sign * spread + p_off, -0.94, 0.94))
            ang = (pan + 1.0) * (math.pi / 4.0)
            out_l += voice * math.cos(ang)
            out_r += voice * math.sin(ang)

    brass_st = np.stack([out_l, out_r], axis=-1) * brass_env[:, None]
    brass_st = _butter_filter(brass_st, "low", 4600.0, order=2)

    cym = rng.standard_normal((n, 2)).astype(np.float32)
    cym = _butter_filter(cym, "band", (3200.0, 10800.0), order=2)
    cym_env = np.clip((t - 0.008) / 0.015, 0.0, 1.0) * np.exp(-1.9 * np.maximum(0.0, t - 0.008))
    cym *= cym_env[:, None] * 0.18

    st = np.stack([sub_core, sub_core], axis=-1) * 0.64 + brass_st * 1.12 + cym
    return np.tanh(st * 1.16).astype(np.float32)


def _synth_triumphant_synth_strings(
    midis: list[float],
    dur_s: float,
    attack_s: float = 0.24,
    release_s: float = 0.58,
    brass_amt: float = 0.58,
    string_air: float = 0.65,
    cutoff_hz: float = 4000.0,
) -> np.ndarray:
    """Lush wide-stereo driving cinematic synth-strings & low-brass ensemble for Act 3A."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    att = np.clip(t / max(0.02, attack_s), 0.0, 1.0) ** 1.25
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
                v = (
                    np.sin(ph) * 0.48
                    + np.sin(2.0 * ph) * 0.25
                    + np.sin(3.0 * ph) * (0.16 * string_air)
                    + np.sin(4.0 * ph) * (0.10 * string_air)
                    + np.sin(5.0 * ph) * (0.06 * string_air)
                ) * (0.28 * inv_cnt)
            else:
                v = (
                    np.sin(ph) * 0.52
                    + np.sin(2.0 * ph) * (0.27 + 0.10 * brass_amt)
                    + np.sin(3.0 * ph) * (0.15 + 0.12 * brass_amt)
                    + np.sin(4.0 * ph) * (0.08 * brass_amt)
                ) * (0.29 * inv_cnt)
            ang = (float(np.clip(pan_base + p_off, -0.94, 0.94)) + 1.0) * (math.pi / 4.0)
            out_l += v * math.cos(ang)
            out_r += v * math.sin(ang)

    st = np.stack([out_l, out_r], axis=-1) * env[:, None]
    return _butter_filter(st, "low", cutoff_hz, order=2).astype(np.float32)


def _synth_driving_cinematic_bass(
    midi: float,
    dur_s: float,
    grit: float = 0.55,
) -> np.ndarray:
    """Punchy driving 8th-note Act 3A synth-bass note locking under the triumphant strings."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = _midi_hz(midi)
    att = np.clip(t / 0.004, 0.0, 1.0)
    rel = np.clip((dur_s - t) / 0.030, 0.0, 1.0)
    env = att * rel * (0.45 + 0.55 * np.exp(-6.5 * t))

    ph_l = 2.0 * math.pi * (f0 * 0.997) * t
    ph_r = 2.0 * math.pi * (f0 * 1.003) * t
    sub = np.sin(2.0 * math.pi * f0 * t) * 0.65
    saw_l = (np.sin(ph_l) * 0.50 + np.sin(2.0 * ph_l) * 0.30 + np.sin(3.0 * ph_l) * (0.18 * grit)) * 0.42
    saw_r = (np.sin(ph_r) * 0.50 + np.sin(2.0 * ph_r) * 0.30 + np.sin(3.0 * ph_r) * (0.18 * grit)) * 0.42

    st = np.stack([sub + saw_l, sub + saw_r], axis=-1) * env[:, None]
    st = _butter_filter(st, "low", 720.0 + 680.0 * grit, order=2)
    return np.tanh(st * 1.18).astype(np.float32)


def _synth_swagger_funk_bass(
    midi: float,
    dur_s: float,
    pop: float = 0.65,
    slide_from_midi: float | None = None,
) -> np.ndarray:
    """
    Playful, confident, swaggering Act 3B funk/cinematic bass note (Beat 7 funny survivor finale).
    Rubbery envelope-filtered Moog/slap bass with tight low-end punch & cheeky finger-pop bite!
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    f_end = _midi_hz(midi)
    if slide_from_midi is not None:
        f_start = _midi_hz(slide_from_midi)
        f_inst = f_end + (f_start - f_end) * np.exp(-34.0 * t)
    else:
        f_inst = np.full(n, f_end, dtype=np.float64)

    ph = 2.0 * math.pi * np.cumsum(f_inst, dtype=np.float64) / float(SR)
    att = np.clip(t / 0.0022, 0.0, 1.0)
    rel = np.clip((dur_s - t) / 0.022, 0.0, 1.0)
    amp_env = att * rel * (0.28 + 0.72 * np.exp(-8.5 * t))
    bite_env = att * np.exp(-26.0 * t) * float(np.clip(pop, 0.0, 1.0))

    # Fundamental warmth + rubbery resonant harmonics
    body = (
        np.sin(ph).astype(np.float32) * 0.72
        + np.sin(2.0 * ph).astype(np.float32) * (0.34 + 0.16 * bite_env)
        + np.sin(3.0 * ph).astype(np.float32) * (0.16 + 0.24 * bite_env)
        + np.sin(4.0 * ph).astype(np.float32) * (0.14 * bite_env)
        + np.sin(5.0 * ph).astype(np.float32) * (0.09 * bite_env)
    )
    # Envelope-filter resonant sweep feel (bright snap decaying into round thump)
    lo = _butter_filter(body, "low", 340.0, order=2)
    mid = _butter_filter(body, "band", (320.0, 1850.0), order=2)
    y = (lo * 0.88 + mid * (0.24 + 0.78 * bite_env)) * amp_env
    return np.tanh(y * 1.28).astype(np.float32)


def _synth_muted_funk_pluck(
    midis: list[float],
    dur_s: float,
    snappiness: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """
    Crisp muted funk-guitar / cinematic clavinet chord stab for Beat 7's smug survivor groove!
    Ultra-tight staccato pluck with percussive pick transient and wide stereo sparkle.
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float32) / float(SR)
    att = np.clip(t / 0.0018, 0.0, 1.0)
    rel = np.clip((dur_s - t) / 0.018, 0.0, 1.0)
    amp_env = att * rel * np.exp(-16.5 * t)
    fm_env = att * np.exp(-44.0 * t) * (0.55 + 0.85 * float(np.clip(snappiness, 0.0, 1.0)))

    out_l = np.zeros(n, dtype=np.float32)
    out_r = np.zeros(n, dtype=np.float32)
    inv_cnt = 1.0 / max(1.0, math.sqrt(len(midis)))

    for idx, m in enumerate(midis):
        f0 = _midi_hz(m)
        pan_c = -0.58 if (idx % 2 == 0) else +0.58
        ang = (pan_c + 1.0) * (math.pi / 4.0)
        mod = np.sin(2.0 * math.pi * (f0 * 3.0) * t) * fm_env
        car = (
            np.sin(2.0 * math.pi * f0 * t + 1.15 * mod) * 0.56
            + np.sin(2.0 * math.pi * (f0 * 2.0) * t) * 0.28
            + np.sin(2.0 * math.pi * (f0 * 4.0) * t) * 0.14 * fm_env
        ) * amp_env * inv_cnt
        out_l += car * math.cos(ang)
        out_r += car * math.sin(ang)

    # Crisp muted-string pick chuck
    pick = rng.standard_normal((n, 2)).astype(np.float32) * np.exp(-360.0 * t)[:, None]
    pick = _butter_filter(pick, "band", (2400.0, 7600.0), order=2) * (0.14 + 0.10 * snappiness)

    st = np.stack([out_l * 0.52, out_r * 0.52], axis=-1) + pick
    return _butter_filter(st, "band", (260.0, 6200.0), order=2).astype(np.float32)


# ── Full 35.0 s 3-Act Dynamic Score + Funny Survivor Finale Composition ──────

def compose_bgm_array(sil_start: float, sil_end: float) -> np.ndarray:
    """Compose the full 35.000 s (1,680,000 samples) 48 kHz stereo F-minor @ 118 BPM score."""
    rng = np.random.default_rng(2026350)  # Deterministic v2.0 35s F-minor @ 118 BPM seed

    t_all = np.arange(TOTAL_SAMPLES, dtype=np.float64) / float(SR)
    t_f32 = t_all.astype(np.float32)

    # Dedicated mix buses: dry center sub/bass, scoring synth/strings, shimmer/arp, tight perc, dry funk
    sub_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    synth_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    arp_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    perc_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)
    funk_bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    # Exact `explainer_contract.EV` milestone timestamps (seconds)
    t_gun_fire = _ev_s("gun_fire")                             #  1.133 s
    t_barrel_exit = _ev_s("bullet_barrel_exit")                #  1.333 s
    t_tracking_cut = _ev_s("tracking_cut")                     #  4.517 s
    t_midflight = _ev_s("bullet_midflight")                    #  7.000 s
    t_impact_cut = _ev_s("impact_cut")                         #  9.517 s
    t_vest_hit = _ev_s("vest_hit_9mm")                         # 10.000 s
    t_recoil_peak = _ev_s("operator_recoil_peak")              # 10.400 s
    t_cutaway_enter = _ev_s("cutaway_enter")                   # 13.517 s
    t_l1_cordura = _ev_s("layer1_cordura_rip")                 # 14.750 s
    t_l2_tpu = _ev_s("layer2_tpu_pierce")                      # 16.833 s
    t_wave_peak = _ev_s("stress_wave_peak")                    # 22.500 s
    t_mushroom_peak = _ev_s("bullet_mushroom_peak")            # 24.500 s
    t_l4_uhmwpe = _ev_s("layer4_uhmwpe_stop")                  # 26.250 s
    t_l5_foam = _ev_s("layer5_foam_cushion_peak")              # 28.500 s
    t_l6_mesh = _ev_s("layer6_mesh_disperse")                  # 29.833 s
    t_finale_cut = _ev_s("finale_cut")                         # 31.017 s
    t_funny_look = _ev_s("funny_look_down")                    # 31.333 s
    t_funny_pluck = _ev_s("funny_pluck_bullet")                # 32.083 s
    t_funny_flick = _ev_s("funny_flick_away")                  # 32.867 s
    t_funny_brush = _ev_s("funny_shoulder_brush")              # 33.467 s
    t_loop_whip = _ev_s("loop_whip_start")                     # 34.083 s

    n_16ths = int(round(DURATION_S / SIXTEENTH_S))

    # ══════════════════════════════════════════════════════════════════════════
    # LAYER 1: Act 1–3A Sleek Cinematic Low-Sub Pulse (0.00–31.00 s)
    # ══════════════════════════════════════════════════════════════════════════
    base_sub = _build_cinematic_sub_pulse(t_all, phase_offset_s=0.0)
    sub_env = np.zeros(TOTAL_SAMPLES, dtype=np.float32)

    # Act 1 (0.00–10.00 s): Sleek sub pulse building cleanly into 10.0s chest hit
    m_act1a = t_all < t_vest_hit
    sub_env[m_act1a] = np.linspace(0.30, 0.44, int(np.sum(m_act1a)), dtype=np.float32)
    # Post-impact recoil & smoking push-in (10.00–13.50 s)
    m_act1b = (t_all >= t_vest_hit) & (t_all < 13.50)
    sub_env[m_act1b] = np.linspace(0.42, 0.34, int(np.sum(m_act1b)), dtype=np.float32)
    # Act 2 (13.50–18.867 s): Tightening engineering pulse rising into climax drop
    m_act2 = (t_all >= 13.50) & (t_all < sil_start)
    sub_env[m_act2] = np.linspace(0.33, 0.48, int(np.sum(m_act2)), dtype=np.float32)
    # Act 3A (19.167–31.00 s): Triumphant bass support tapering cleanly into Beat 7 funk groove!
    m_act3a = (t_all >= sil_end) & (t_all < 30.85)
    sub_env[m_act3a] = np.linspace(0.45, 0.26, int(np.sum(m_act3a)), dtype=np.float32)
    m_act3a_out = (t_all >= 30.85) & (t_all < 31.05)
    sub_env[m_act3a_out] = np.linspace(0.26, 0.0, int(np.sum(m_act3a_out)), dtype=np.float32)

    sub_mono = base_sub * sub_env
    sub_bus[:, 0] += sub_mono
    sub_bus[:, 1] += sub_mono

    # Contract-synced sub punches (±1f to C.EV)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.38, drop_amt=0.85), t_gun_fire, pan=0.0, gain=0.30)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.34, drop_amt=0.55), t_tracking_cut, pan=0.0, gain=0.22)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.52, drop_amt=1.05), t_vest_hit, pan=0.0, gain=0.44)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.32, drop_amt=0.50), t_recoil_peak, pan=0.0, gain=0.20)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.34, drop_amt=0.60), t_cutaway_enter, pan=0.0, gain=0.22)
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.36, drop_amt=0.65), t_l4_uhmwpe, pan=0.0, gain=0.30)

    # ══════════════════════════════════════════════════════════════════════════
    # LAYER 2: Act 1 (0.00–13.50 s) Time-Dilation Shimmer & Chest-Hit Build
    # ══════════════════════════════════════════════════════════════════════════
    # Sleek dark atmospheric bed (0.05..13.50 s)
    pad_a1 = _synth_engineering_pad(
        [41.0, 48.0, 53.0], dur_s=4.55, attack_s=0.45, release_s=0.55, warmth=0.24, cutoff_hz=1750.0, rng=rng
    )
    _add_stereo(synth_bus, pad_a1, 0.05, gain=0.16)

    pad_a1_track = _synth_engineering_pad(
        [41.0, 48.0, 55.0, 56.0], dur_s=5.55, attack_s=0.45, release_s=0.25, warmth=0.42, cutoff_hz=2600.0, rng=rng
    )
    _add_stereo(synth_bus, pad_a1_track, t_tracking_cut, gain=0.25)

    # Atmospheric high-speed time-dilation shimmer blooming at barrel exit -> peaking at 10.0s chest hit!
    shimmer_dur = max(0.5, t_vest_hit - t_barrel_exit)
    td_shimmer = _synth_time_dilation_shimmer(dur_s=shimmer_dur, rng=rng, intensity_rise=1.05)
    _add_stereo(arp_bus, td_shimmer, t_barrel_exit, gain=0.56)

    # Mid-flight glassy crystalline glint at 7.00s + rapid tension lift into 10.00s chest hit
    _add_stereo(arp_bus, _synth_layer_ping(77.0, dur_s=1.20), t_midflight, gain=0.20)   # F5 air-vortex shimmer
    _add_stereo(arp_bus, _synth_layer_ping(80.0, dur_s=0.95), t_impact_cut, gain=0.19)  # Ab5 target lock

    # Dark post-impact tension bloom (10.00..13.50 s) as camera pushes into smoking entry hole
    pad_a1_post = _synth_engineering_pad(
        [29.0, 41.0, 48.0, 56.0], dur_s=3.55, attack_s=0.12, release_s=0.50, warmth=0.46, cutoff_hz=2100.0, rng=rng
    )
    _add_stereo(synth_bus, pad_a1_post, t_vest_hit, gain=0.28)

    # Sparse moody Act 1 plucks during slow-mo tracking (`4.50..9.90 s`) & smoking push-in (`10.50..13.40 s`)
    motif_a1 = [53.0, 60.0, 56.0, 55.0, 53.0, 51.0]  # F3, C4, Ab3, G3, F3, Eb3
    slots_a1 = {0, 6, 10, 14}
    m1_ptr = 0
    for step in range(n_16ths):
        t_st = step * SIXTEENTH_S
        if t_st < 1.35 or t_st >= 13.40:
            continue
        if 9.85 <= t_st < 10.45:
            continue  # let 10.0s chest hit breathe!
        bar_pos = step % 16
        if bar_pos not in slots_a1:
            continue
        midi = motif_a1[m1_ptr % len(motif_a1)]
        m1_ptr += 1
        u_build = float(np.clip((t_st - 4.50) / 5.50, 0.0, 1.0)) if t_st < 10.0 else 0.35
        bright = 0.28 + 0.36 * u_build
        gain = 0.16 + 0.12 * u_build
        pl = _synth_precision_pluck(midi, dur_s=EIGHTH_S * 1.15, brightness=bright, rng=rng)
        _add_stereo(synth_bus, pl, t_st, gain=gain)

    # ══════════════════════════════════════════════════════════════════════════
    # LAYER 3: Act 2 (13.50–18.86 s) Inquisitive Precision-Engineering Arpeggio
    #          & Tight Climax Riser into the 18.867 s Digital Silence Drop!
    # ══════════════════════════════════════════════════════════════════════════
    # Crisp inquisitive F-minor precision-engineering arpeggio motif
    arp_act2_lo = [53.0, 60.0, 56.0, 55.0, 53.0, 60.0, 58.0, 56.0]  # F3-C4-Ab3-G3-F3-C4-Bb3-Ab3
    arp_act2_hi = [65.0, 72.0, 75.0, 72.0, 68.0, 72.0, 79.0, 75.0]  # F4-C5-Eb5-C5-Ab4-C5-G5-Eb5

    a2_ptr = 0
    for step in range(n_16ths):
        t_st = step * SIXTEENTH_S
        if t_st < t_cutaway_enter or t_st >= sil_start - 0.020:
            continue
        u2 = float(np.clip((t_st - t_cutaway_enter) / max(0.1, sil_start - t_cutaway_enter), 0.0, 1.0))
        bar_pos = step % 16

        # Precision 16th-note inquisitive engineering plucks rising tightly toward 18.86 s
        if (bar_pos in {0, 2, 4, 6, 8, 10, 12, 14}) or (u2 > 0.35 and bar_pos in {3, 7, 11, 15}):
            m_lo = arp_act2_lo[a2_ptr % len(arp_act2_lo)]
            pl = _synth_precision_pluck(m_lo, dur_s=EIGHTH_S * 0.95, brightness=0.45 + 0.45 * u2, rng=rng)
            _add_stereo(synth_bus, pl, t_st, gain=0.25 + 0.12 * u2)

        # Upper crystalline precision arpeggio accelerating across Layers 1 -> 2 -> Kevlar approach
        if (u2 > 0.12 and step % 2 == 0) or (u2 > 0.55):
            m_hi = arp_act2_hi[a2_ptr % len(arp_act2_hi)]
            note = _synth_shimmer_arp_note(m_hi, dur_s=EIGHTH_S * 1.25, shimmer=0.40 + 0.50 * u2, rng=rng)
            pan_w = 0.52 * math.sin(a2_ptr * 0.85)
            ang = (pan_w + 1.0) * (math.pi / 4.0)
            note_p = np.stack([note[:, 0] * math.cos(ang), note[:, 1] * math.sin(ang)], axis=-1)
            _add_stereo(arp_bus, note_p, t_st, gain=0.14 + 0.14 * (u2 ** 1.1))

        a2_ptr += 1

    # Synced glassy cutaway layer pings (±1f to Layer 1 Cordura & Layer 2 TPU)
    _add_stereo(arp_bus, _synth_layer_ping(65.0, dur_s=0.80), t_l1_cordura, gain=0.22)  # F4 — Layer 1 Cordura
    _add_stereo(arp_bus, _synth_layer_ping(70.0, dur_s=0.85), t_l2_tpu, gain=0.24)      # Bb4 — Layer 2 Waterproof TPU

    # Clean engineering tension pad underneath Act 2
    pad_a2 = _synth_engineering_pad(
        [41.0, 48.0, 55.0, 56.0], dur_s=max(0.5, sil_start - t_cutaway_enter),
        attack_s=0.30, release_s=0.05, warmth=0.45, cutoff_hz=2700.0, rng=rng,
    )
    _add_stereo(synth_bus, pad_a2, t_cutaway_enter, gain=0.24)

    # Tight rising tension riser peaking right at 18.855 s into the 300 ms silence drop!
    riser_start = 16.45
    riser_peak = sil_start - 0.012
    riser = _synth_tight_climax_riser(rng, dur_s=max(0.5, riser_peak - riser_start))
    _add_stereo(synth_bus, riser, riser_start, gain=0.60)

    # ══════════════════════════════════════════════════════════════════════════
    # LAYER 4: Act 3A (19.167–31.00 s) Triumphant Driving Synth-Strings & Bass
    #          (Golden Kevlar Catch -> UHMWPE Stop -> Foam & 3D Mesh Cushion)
    # ══════════════════════════════════════════════════════════════════════════
    # 1) Colossal golden-catch sub-braam & cinematic kick immediately on `bgm_resume` (19.167 s)!
    catch_braam = _synth_golden_catch_braam(rng, dur_s=2.95)
    _add_stereo(synth_bus, catch_braam, sil_end, gain=0.64)
    _add_stereo(perc_bus, _synth_perc(rng, "cine_kick", accent=1.18), sil_end, pan=0.0, gain=0.48)

    # 2) Triumphant F-minor synth-strings chord progression resolving cleanly through Beat 6
    act3a_chords = [
        # (start_s, dur_s, midis, brass_amt, string_air, cutoff_hz, gain)
        (sil_end + 0.03,      3.45, [29.0, 36.0, 41.0, 44.0, 48.0, 53.0, 60.0, 65.0], 0.80, 0.74, 4100.0, 0.44),  # Fm heroic Kevlar catch
        (t_wave_peak - 0.06,  3.85, [37.0, 44.0, 48.0, 53.0, 56.0, 60.0, 65.0],       0.70, 0.80, 4200.0, 0.44),  # Dbmaj7 spiderweb surge
        (t_l4_uhmwpe - 0.05,  2.45, [39.0, 46.0, 53.0, 55.0, 58.0, 63.0, 67.0],       0.65, 0.78, 3900.0, 0.42),  # Ebadd9 UHMWPE dead stop!
        (t_l5_foam - 0.05,    2.55, [29.0, 36.0, 41.0, 48.0, 55.0, 56.0, 60.0],       0.38, 0.62, 2900.0, 0.36),  # Fm9 warm foam/mesh resolve
    ]
    for st_s, d_s, midis, b_amt, s_air, cut_hz, gn in act3a_chords:
        chord = _synth_triumphant_synth_strings(
            midis,
            dur_s=d_s,
            attack_s=0.20,
            release_s=0.55,
            brass_amt=b_amt,
            string_air=s_air,
            cutoff_hz=cut_hz,
        )
        _add_stereo(synth_bus, chord, st_s, gain=gn)

    # 3) Driving 8th-note cinematic bass pulse locked to the chord progression (19.17..30.65 s)
    for step in range(n_16ths):
        t_st = step * SIXTEENTH_S
        if t_st < sil_end + 0.05 or t_st >= 30.70:
            continue
        if step % 2 != 0:
            continue
        if t_st < t_wave_peak:
            b_midi = 29.0  # F1
            grit = 0.65
            gn = 0.34
        elif t_st < t_l4_uhmwpe:
            b_midi = 37.0  # Db2
            grit = 0.60
            gn = 0.33
        elif t_st < t_l5_foam:
            b_midi = 39.0  # Eb2
            grit = 0.56
            gn = 0.32
        else:
            b_midi = 29.0  # F1 resolving smoothly as cushion absorbs shock
            grit = 0.34
            gn = 0.25
        bass_n = _synth_driving_cinematic_bass(b_midi, dur_s=EIGHTH_S * 0.92, grit=grit)
        _add_stereo(sub_bus, bass_n, t_st, gain=gn)

    # 4) Golden Kevlar shimmering harmonics across Beat 5 (19.30..25.60 s) + milestone chimes
    kevlar_arp_notes = [65.0, 72.0, 79.0, 80.0, 75.0, 72.0, 68.0, 72.0]
    k_ptr = 0
    for step in range(n_16ths):
        t_st = step * SIXTEENTH_S
        if t_st < sil_end + 0.14 or t_st >= 26.20:
            continue
        u_k = float(np.clip((t_st - sil_end) / max(0.5, 26.20 - sil_end), 0.0, 1.0))
        note = _synth_shimmer_arp_note(
            kevlar_arp_notes[k_ptr % len(kevlar_arp_notes)],
            dur_s=EIGHTH_S * 1.45,
            shimmer=0.55 + 0.35 * math.sin(u_k * math.pi),
            rng=rng,
        )
        pan_w = 0.60 * math.sin(k_ptr * 0.92)
        ang = (pan_w + 1.0) * (math.pi / 4.0)
        note_p = np.stack([note[:, 0] * math.cos(ang), note[:, 1] * math.sin(ang)], axis=-1)
        _add_stereo(arp_bus, note_p, t_st, gain=0.18 + 0.08 * math.sin(u_k * math.pi))
        k_ptr += 1

    _add_stereo(arp_bus, _synth_layer_ping(77.0, dur_s=1.30), t_wave_peak, gain=0.22)      # F5 golden web peak
    _add_stereo(arp_bus, _synth_layer_ping(80.0, dur_s=1.15), t_mushroom_peak, gain=0.20)  # Ab5 flattened mushroom
    _add_stereo(arp_bus, _synth_layer_ping(75.0, dur_s=1.05), t_l4_uhmwpe, gain=0.21)      # Eb5 dead stop
    _add_stereo(arp_bus, _synth_layer_ping(72.0, dur_s=1.10), t_l6_mesh, gain=0.18)        # C5 cushioned calm

    # ══════════════════════════════════════════════════════════════════════════
    # LAYER 5: Precision 118 BPM Cinematic Percussion (Acts 1, 2 & 3A)
    # ══════════════════════════════════════════════════════════════════════════
    for step in range(n_16ths):
        t_st = step * SIXTEENTH_S
        if sil_start - 0.03 <= t_st < sil_end:
            continue
        if t_st >= 30.85:
            break  # Beat 7 switches to its own crisp dry swagger-funk groove!

        bar_pos = step % 16
        pan = -0.24 if (step % 2 == 0) else +0.24

        if t_st < 13.50:
            # Act 1 (0.00..13.50 s): Sleek cinematic slow-mo pulse tightening into 10.0s hit
            if 9.85 <= t_st < 10.15:
                continue
            if bar_pos == 0:
                kind, acc, g = "pulse_kick", 0.88, 0.26
            elif bar_pos in (6, 10) and t_st >= 4.50:
                kind, acc, g = "studio_rim", 0.68, 0.20
            elif bar_pos % 2 == 0 and t_st >= 1.35:
                kind, acc, g = "electro_hat", 0.62, 0.16
            elif t_st >= 7.50 and t_st < 10.00:
                kind, acc, g = "electro_hat", 0.45, 0.14
            else:
                continue
        elif t_st < sil_start:
            # Act 2 (13.50..18.86 s): Crisp engineering precision pulse accelerating into climax
            u2 = float(np.clip((t_st - 13.50) / max(0.1, sil_start - 13.50), 0.0, 1.0))
            if bar_pos in (0, 8):
                kind, acc, g = "pulse_kick", 0.88 + 0.18 * u2, 0.28 + 0.08 * u2
            elif bar_pos in (4, 12, 14):
                kind, acc, g = "studio_rim", 0.70 + 0.22 * u2, 0.22 + 0.06 * u2
            else:
                kind, acc, g = "electro_hat", 0.56 if (bar_pos % 2 == 0) else 0.38, 0.18 + 0.05 * u2
        else:
            # Act 3A (19.17..30.85 s): Triumphant driving cinematic percussion softening on foam/mesh
            soften = 1.0 - 0.35 * float(np.clip((t_st - 27.50) / 3.20, 0.0, 1.0))
            if bar_pos in (0, 6, 10):
                kind, acc, g = "cine_kick", 0.92 * soften, 0.36 * soften
            elif bar_pos in (4, 12):
                kind, acc, g = "tight_snare" if t_st < 28.0 else "studio_rim", 0.80 * soften, 0.26 * soften
            elif bar_pos % 2 == 0:
                kind, acc, g = "electro_hat", 0.52 * soften, 0.16 * soften
            else:
                continue

        ev_p = _synth_perc(rng, kind=kind, accent=acc)
        _add_stereo(perc_bus, ev_p, t_st, pan=(0.0 if "kick" in kind else pan), gain=g)

    # Extra crisp hit on chest impact (10.00 s) and UHMWPE stop (26.25 s)
    _add_stereo(perc_bus, _synth_perc(rng, "cine_kick", accent=1.15), t_vest_hit, pan=0.0, gain=0.45)
    _add_stereo(perc_bus, _synth_perc(rng, "cine_kick", accent=1.02), t_l4_uhmwpe, pan=0.0, gain=0.36)

    # ══════════════════════════════════════════════════════════════════════════
    # LAYER 6: Act 3B (31.00–35.00 s, Beat 7) — FUNNY COOL SURVIVOR FINALE!
    #          Playful, confident, swaggering bass groove + crisp muted funk plucks
    # ══════════════════════════════════════════════════════════════════════════
    # Grid anchored cleanly at t_b7 = 31.000 s (118 BPM 16th-note pocket -> ~31 steps in 4.00 s)
    t_b7_start = 31.000
    # Swaggering F-minor pentatonic funk bass riff (MIDI, dur_16ths, pop, slide_from_midi)
    # 16-step funky head-nod pattern (repeats cleanly for bar 1 + bar 2 leading back to F1!)
    swagger_bass_bar: list[tuple[int, float, float, float, float | None]] = [
        (0,  29.0, 1.8, 0.72, None),   # F1 — confident downbeat drop ("standing strong")
        (3,  41.0, 1.0, 0.88, 39.0),   # Eb2->F2 cheeky octave pop!
        (4,  32.0, 1.5, 0.60, None),   # Ab1 — swagger bounce
        (6,  34.0, 1.4, 0.64, None),   # Bb1
        (8,  36.0, 1.7, 0.78, None),   # C2 — cocky strut
        (10, 39.0, 1.2, 0.82, None),   # Eb2 — playful lift
        (11, 41.0, 0.9, 0.90, None),   # F2 — snappy slap pop!
        (12, 36.0, 1.4, 0.65, None),   # C2
        (14, 34.0, 1.1, 0.68, None),   # Bb1
        (15, 32.0, 0.9, 0.72, None),   # Ab1 -> snaps magnetically back to F1!
    ]

    # Crisp muted funk chord stab slots (16-step bar: Fm7 / Fm9 / Bb9 / C7#9 swagger voicings)
    funk_chords_bar: list[tuple[int, list[float], float, float]] = [
        (2,  [56.0, 60.0, 63.0, 65.0], 0.85, 0.34),  # Fm7 crisp offbeat "chika"
        (4,  [56.0, 60.0, 63.0, 67.0], 0.92, 0.42),  # Fm9 snappy beat-2 stab!
        (7,  [58.0, 62.0, 65.0, 68.0], 0.80, 0.30),  # Bb9 syncopated bounce
        (10, [56.0, 60.0, 63.0, 67.0], 0.88, 0.38),  # Fm9 cheeky upbeat
        (12, [58.0, 62.0, 65.0, 68.0], 0.94, 0.42),  # Bb9 beat-4 snap!
        (15, [60.0, 64.0, 67.0, 70.0], 0.86, 0.32),  # C7#9 turnaround stab!
    ]

    for bar_i in range(2):
        bar_t0 = t_b7_start + bar_i * (16.0 * SIXTEENTH_S)
        # 1) Swagger funk bass line
        for step_i, b_midi, dur_16, pop, slide_from in swagger_bass_bar:
            t_note = bar_t0 + step_i * SIXTEENTH_S
            if t_note >= 34.48:
                continue
            b_ev = _synth_swagger_funk_bass(
                b_midi, dur_s=dur_16 * SIXTEENTH_S, pop=pop, slide_from_midi=slide_from
            )
            _add_stereo(sub_bus, b_ev, t_note, pan=0.0, gain=0.48)

        # 2) Crisp muted funk guitar/clav plucks
        for step_i, c_midis, snap, gn in funk_chords_bar:
            t_note = bar_t0 + step_i * SIXTEENTH_S
            if t_note >= 34.35:
                continue
            c_ev = _synth_muted_funk_pluck(c_midis, dur_s=SIXTEENTH_S * 1.15, snappiness=snap, rng=rng)
            _add_stereo(funk_bus, c_ev, t_note, gain=gn)

        # 3) Dry bouncy swagger-funk drum pocket (kick + finger-snap/clap + crisp 16th hats)
        for step_i in range(16):
            t_note = bar_t0 + step_i * SIXTEENTH_S
            if t_note >= 34.45:
                continue
            pan_h = -0.28 if (step_i % 2 == 0) else +0.28
            if step_i in (0, 6, 10):
                _add_stereo(funk_bus, _synth_perc(rng, "funk_kick", accent=0.95), t_note, pan=0.0, gain=0.40)
            if step_i in (4, 12):
                _add_stereo(funk_bus, _synth_perc(rng, "funk_snap", accent=0.96), t_note, pan=0.08, gain=0.36)
            if step_i % 2 == 0:
                _add_stereo(funk_bus, _synth_perc(rng, "electro_hat", accent=0.72), t_note, pan=pan_h, gain=0.20)
            else:
                _add_stereo(funk_bus, _synth_perc(rng, "electro_hat", accent=0.44), t_note, pan=pan_h, gain=0.13)

    # Playful comedy-beat synced musical accents (±1f to Beat 7 funny milestones!)
    # Look down (31.333 s): cheeky muted pluck
    _add_stereo(funk_bus, _synth_muted_funk_pluck([60.0, 63.0, 67.0], dur_s=0.14, snappiness=0.88, rng=rng), t_funny_look, gain=0.28)
    # Pluck bullet (32.083 s): bouncy upward octave bass pop + glassy sparkle!
    _add_stereo(sub_bus, _synth_swagger_funk_bass(41.0, dur_s=0.22, pop=0.95, slide_from_midi=34.0), t_funny_pluck, pan=0.0, gain=0.38)
    _add_stereo(arp_bus, _synth_layer_ping(77.0, dur_s=0.55), t_funny_pluck, gain=0.18)
    # Smug flick away (32.867 s): bright crisp swagger stab + flick glint!
    _add_stereo(funk_bus, _synth_muted_funk_pluck([65.0, 68.0, 72.0, 75.0], dur_s=0.16, snappiness=1.0, rng=rng), t_funny_flick, gain=0.38)
    _add_stereo(arp_bus, _synth_layer_ping(84.0, dur_s=0.52), t_funny_flick, gain=0.20)  # C6 smug ding!
    # Shoulder dust-brush twice (33.467 s & +0.25 s): double crisp snap-brush swagger!
    _add_stereo(funk_bus, _synth_perc(rng, "funk_snap", accent=0.92), t_funny_brush, pan=-0.22, gain=0.30)
    _add_stereo(funk_bus, _synth_muted_funk_pluck([63.0, 67.0, 70.0], dur_s=0.13, snappiness=0.90, rng=rng), t_funny_brush, gain=0.28)
    _add_stereo(funk_bus, _synth_perc(rng, "funk_snap", accent=0.98), t_funny_brush + EIGHTH_S, pan=+0.22, gain=0.32)
    # Whip-pan lock back to Frame-1 Glock (34.083 s): sleek F1 bass anchor preparing the loop!
    _add_stereo(sub_bus, _synth_sub_punch(F1_HZ, dur_s=0.45, drop_amt=0.65), t_loop_whip, pan=0.0, gain=0.30)

    # ══════════════════════════════════════════════════════════════════════════
    # BUS COHESION, STEREO PING-PONG DELAY, REVERB & VOCAL-POCKET EQ CARVE
    # ══════════════════════════════════════════════════════════════════════════
    arp_hi = _butter_filter(arp_bus, "high", 340.0, order=2)
    d_l = int(round(SIXTEENTH_S * 1.5 * SR))
    d_r = int(round(SIXTEENTH_S * 3.0 * SR))
    arp_echo = np.zeros_like(arp_bus, dtype=np.float32)
    arp_echo[d_l:, 0] += arp_hi[:-d_l, 1] * 0.26
    arp_echo[d_r:, 1] += arp_hi[:-d_r, 0] * 0.22
    arp_wide = arp_bus + arp_echo

    synth_hi = _butter_filter(synth_bus, "high", 280.0, order=2)
    d_sl = int(round(SIXTEENTH_S * 0.5 * SR))
    d_sr = int(round(SIXTEENTH_S * 1.0 * SR))
    synth_echo = np.zeros_like(synth_bus, dtype=np.float32)
    synth_echo[d_sl:, 0] += synth_hi[:-d_sl, 1] * 0.18
    synth_echo[d_sr:, 1] += synth_hi[:-d_sr, 0] * 0.18
    synth_wide = synth_bus + synth_echo

    # Sub stays 100% dry & mono-centered; funk finale stays ultra-tight & punchy!
    synth_wet = _precision_hall_reverb(synth_wide, wet=0.16, mode="scoring")
    arp_wet = _precision_hall_reverb(arp_wide, wet=0.25, mode="shimmer")
    perc_wet = _precision_hall_reverb(perc_bus, wet=0.08, mode="tight")
    funk_wet = _precision_hall_reverb(funk_bus, wet=0.06, mode="tight")
    bus = (sub_bus + synth_wet + arp_wet + perc_wet + funk_wet).astype(np.float32)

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
    # SEAMLESS LOOP CROSSFADE (34.45–35.00 s -> 0.00 s)
    # ══════════════════════════════════════════════════════════════════════════
    xfade_start = DURATION_S - 0.55  # 34.45 s
    xfade_mask = t_f32 >= xfade_start
    if np.any(xfade_mask):
        t_xf = t_all[xfade_mask]
        u_xf = np.clip((t_xf - xfade_start) / (DURATION_S - xfade_start), 0.0, 1.0).astype(np.float32)
        w_in = 0.5 * (1.0 - np.cos(math.pi * u_xf))
        w_out = 1.0 - w_in

        # Phase-locked F1/F2 sub continuation (`t - 35.0` reaches exact phase 0.0 at t=35.000 s == t=0.000 s!)
        loop_sub = _build_cinematic_sub_pulse(t_xf, phase_offset_s=DURATION_S) * 0.30
        tp_xf = t_xf - DURATION_S
        loop_anchor = (
            np.sin(2.0 * math.pi * F2_HZ * tp_xf) * 0.045
            + np.sin(2.0 * math.pi * (C2_HZ * 2.0) * tp_xf) * 0.030
        ).astype(np.float32)
        loop_target = np.stack([loop_sub + loop_anchor, loop_sub + loop_anchor], axis=-1).astype(np.float32)
        bus[xfade_mask] = bus[xfade_mask] * w_out[:, None] + loop_target * w_in[:, None]

    # ══════════════════════════════════════════════════════════════════════════
    # EXACT 300 ms CLIMAX TOTAL DIGITAL SILENCE DROP (18.867 s .. 19.167 s)
    # Applied POST-reverb, POST-echo & POST-EQ with 8 ms anti-click edges!
    # ══════════════════════════════════════════════════════════════════════════
    mute_mask = np.ones(TOTAL_SAMPLES, dtype=np.float32)
    fade_s = 0.008  # Exact 8 ms raised-cosine anti-click fades immediately outside silence window

    s0_idx = int(round(sil_start * SR))
    s1_idx = int(round(sil_end * SR))
    fade_n = int(round(fade_s * SR))

    # Exact 100% digital zero across [s0_idx, s1_idx]
    mute_mask[s0_idx : s1_idx + 1] = 0.0

    # Smooth 8 ms raised-cosine fade-out immediately preceding sil_start
    pre_start = max(0, s0_idx - fade_n)
    if s0_idx > pre_start:
        u_pre = np.linspace(0.0, 1.0, s0_idx - pre_start, endpoint=False, dtype=np.float32)
        mute_mask[pre_start:s0_idx] = 0.5 * (1.0 + np.cos(math.pi * u_pre))

    # Smooth 8 ms raised-cosine fade-in immediately following sil_end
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

    bus = (0.86 * np.tanh(bus / 0.86)).astype(np.float32)

    peak = float(np.max(np.abs(bus)))
    if peak > 0.85:
        bus *= 0.85 / peak

    # Re-enforce 100% exact digital 0.000000 across [sil_start, sil_end] post-scaling!
    bus[s0_idx : s1_idx + 1, :] = 0.0

    # Micro 5 ms boundary anti-click taper for clean seamless loop splice
    micro = int(round(0.005 * SR))
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]

    return bus.astype(np.float32)


def _resolve_silence_window(_ep_path: Path | None = None) -> tuple[float, float]:
    """Lock climax silence drop strictly to `explainer_contract.EV` (300.0 ms: 18.867 s -> 19.167 s)."""
    ev_start = _ev_s("bgm_silence_start")  # 1132 / 60 = 18.866667 s
    ev_end = _ev_s("bgm_resume")           # 1150 / 60 = 19.166667 s (exact 300.0 ms)
    return (ev_start, ev_end)


def build_bgm_stem(ep_dir: Path | str | None = None) -> Path:
    """
    Generate, verify, and write `audio/output/bgm_stem.wav` (48000 Hz, stereo,
    exact 35.000 s = 1,680,000 samples) for `how-bulletproof-jacket-works-explained` v2.0.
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

    # Verify strict 18.88..19.15 s interior silence check
    chk0 = int(round(18.88 * SR))
    chk1 = int(round(19.15 * SR))
    rb_inner_peak = float(np.max(np.abs(readback[chk0:chk1])))
    assert rb_inner_peak == 0.0, f"Interior silence 18.88..19.15 s failed: peak={rb_inner_peak}"

    rms_db = 20.0 * math.log10(max(1e-9, float(np.sqrt(np.mean(readback.astype(np.float64) ** 2)))))
    peak_db = 20.0 * math.log10(max(1e-9, float(np.max(np.abs(readback)))))
    print(
        f"[BGM v2.0] Verified {out_path}: {SR} Hz {CHANNELS}ch PCM_16, "
        f"{TOTAL_SAMPLES:,} samples ({DURATION_S:.3f} s @ {BPM:.0f} BPM F minor), "
        f"RMS={rms_db:.2f} dBFS, Peak={peak_db:.2f} dBFS, "
        f"SilenceDrop({sil_start:.3f}s..{sil_end:.3f}s = {(sil_end - sil_start) * 1000.0:.1f} ms) "
        f"max_abs={rb_drop_peak:.6f} (18.88..19.15s max_abs={rb_inner_peak:.6f})"
    )
    return out_path


def main() -> None:
    build_bgm_stem(EPISODE_ROOT)


if __name__ == "__main__":
    main()
