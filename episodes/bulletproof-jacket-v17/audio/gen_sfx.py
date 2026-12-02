"""
gen_sfx.py — Hybrid CC0/PD + 3-Layer Hollywood Foley Engine for Episode:
"How 1 Inch of Armor Stops an AK-47 Bullet" (`bulletproof-jacket-v17`,
V17 Real-Asset & Native-4K Standard: 38.000 s @ 60 fps, 2280 frames).

Generates:
    episodes/bulletproof-jacket-v17/audio/output/sfx_stem.wav
        - 48000 Hz, Stereo (2ch), PCM_16, exact 38.000 s (1,824,000 samples)
        - Continuous stage-aware subtle outdoor desert wind / studio room-tone bed (-36 dB)
        - Hybrid layering of staged CC0/PD acoustic WAVs in `audio/samples/`:
            * `pd_gunshot_a.wav`  (AK-47 primary supersonic rifle report)
            * `pd_gunshot_b.wav`  (AK-47 mechanical/blast body layer)
            * `pd_gunshot_c.wav`  (low-passed muted 9mm pistol impact)
            * `cc0_sub_braam.wav` (30-ply Kevlar tension swell + chest sub-punch accent)
        - Full 3-Layer Procedural Foley (Sub 40-80 Hz, Mid 200 Hz-2 kHz, High 4-12 kHz)
          synced ±1 frame (16 ms) to every milestone in `bpj_contract.EV`:
            * Beat 1: bolt_rack (f=10), ak47_fire (f=28), 0.08x slow-mo whoosh (f=34..186),
                      vest_surface_touch (f=204), peephole_open (f=212), heart_lub_beat1 (f=236)
            * Beat 2: stage2_enter (f=301), cordura_rip (f=365), ceramic_contact (f=455),
                      ceramic_shatter (f=498) + stereo micro-shards + copper squish (f=540..640)
            * Beat 3: kevlar_impact (f=768), kevlar_wave_peak (f=885) + cc0_sub_braam swell,
                      spin-down whirr stopping dead at spin_zero_stop (f=1110)
            * Beat 4: 350 ms BGM silence (f=1183..1204) -> HUGE IMAX chest sledgehammer
                      backface_punch (f=1188) + crystal-clear LUB-DUB heartbeat (f=1189 & f=1201),
                      bulge_peak_38mm (f=1280), foam_disperse_peak (f=1465)
            * Beat 5: ceramic_lift_start (f=1615), pistol_9mm_hit (f=1685),
                      knife_part_threads (f=1855) razor *shing* + sinister slice -> knife_pierce_peak (f=1975)
            * Beat 6: payoff_cut (f=2041) 1.0x snap + muffled vest thud, slug_pluck (f=2115) *pop*,
                      slug_flick (f=2190) copper *ping/whoosh*, loop_whip_start (f=2226) stereo whip-pan
"""
from __future__ import annotations

import math
import sys
import wave
from pathlib import Path

import numpy as np
from scipy import signal

try:
    import soundfile as sf  # type: ignore[import-not-found]
except ImportError:
    sf = None

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import bpj_contract as C  # noqa: E402

SAMPLES_DIR = AUDIO_DIR / "samples"
OUTPUT_DIR = AUDIO_DIR / "output"
SFX_STEM_PATH = OUTPUT_DIR / "sfx_stem.wav"

PD_GUNSHOT_A = SAMPLES_DIR / "pd_gunshot_a.wav"
PD_GUNSHOT_B = SAMPLES_DIR / "pd_gunshot_b.wav"
PD_GUNSHOT_C = SAMPLES_DIR / "pd_gunshot_c.wav"
CC0_SUB_BRAAM = SAMPLES_DIR / "cc0_sub_braam.wav"

SR: int = 48000
CHANNELS: int = 2
DURATION_S: float = float(C.DURATION_S)  # 38.000 s
TOTAL_SAMPLES: int = int(round(DURATION_S * SR))  # 1,824,000 samples


def ev_time(key: str) -> float:
    """Convert a contract event key in `bpj_contract.EV` to exact seconds."""
    assert key in C.EV, f"Event {key!r} missing from bpj_contract.EV"
    return float(C.EV[key]) / float(C.FPS)


def frame_time(frame: float) -> float:
    """Convert a timeline frame number (60 fps) to exact seconds."""
    return float(frame) / float(C.FPS)


# ==============================================================================
# WAV I/O (soundfile + stdlib wave fallback) & DSP UTILITIES
# ==============================================================================

def read_wav_stereo(path: Path) -> tuple[np.ndarray, int]:
    """Read a WAV file as float32 stereo array `(N, 2)` in `[-1, 1]`."""
    if sf is not None:
        data, sr_in = sf.read(str(path), dtype="float32", always_2d=True)
        if data.shape[1] == 1:
            data = np.repeat(data, 2, axis=1)
        elif data.shape[1] > 2:
            data = data[:, :2]
        return data.astype(np.float32), int(sr_in)

    with wave.open(str(path), "rb") as wf:
        n_ch = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        sr_in = wf.getframerate()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)

    if sampwidth == 2:
        arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif sampwidth == 4:
        arr = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    elif sampwidth == 1:
        arr = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif sampwidth == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        signed = (
            b[:, 0].astype(np.int32)
            | (b[:, 1].astype(np.int32) << 8)
            | (b[:, 2].astype(np.int32) << 16)
        )
        signed = np.where(signed & 0x800000, signed - 0x1000000, signed)
        arr = signed.astype(np.float32) / 8388608.0
    else:
        raise ValueError(f"Unsupported WAV sample width: {sampwidth} bytes in {path}")

    arr = arr.reshape(-1, n_ch)
    if n_ch == 1:
        arr = np.repeat(arr, 2, axis=1)
    elif n_ch > 2:
        arr = arr[:, :2]
    return arr.astype(np.float32), int(sr_in)


def write_wav_pcm16(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    """Write a `(N, 2)` float32 array to 48 kHz Stereo PCM_16 WAV."""
    assert stereo.ndim == 2 and stereo.shape[1] == CHANNELS, f"Expected (N, 2), got {stereo.shape}"
    clipped = np.clip(stereo, -1.0, 1.0)
    if sf is not None:
        sf.write(str(path), clipped.astype(np.float32), sr, subtype="PCM_16")
        return

    pcm = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def load_sample_stereo(path: Path, max_dur_s: float | None = None, fade_out_s: float = 0.04) -> np.ndarray | None:
    """Load a staged CC0/PD WAV as peak-normalized 48 kHz stereo float32."""
    if not path.is_file():
        return None
    y, sr_in = read_wav_stereo(path)
    if sr_in != SR:
        g = math.gcd(SR, sr_in)
        y = signal.resample_poly(y.astype(np.float64), SR // g, sr_in // g, axis=0).astype(np.float32)
    if max_dur_s is not None:
        n_max = int(round(max_dur_s * SR))
        if len(y) > n_max:
            y = y[:n_max].copy()
    if fade_out_s > 0.0 and len(y) > 4:
        nf = min(int(round(fade_out_s * SR)), max(1, len(y) // 4))
        y[-nf:] *= np.linspace(1.0, 0.0, nf, dtype=np.float32)[:, None]
    return normalize_peak(y, 1.0)


def bp_filter(x: np.ndarray, lo_hz: float, hi_hz: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    lo = float(np.clip(lo_hz / nyq, 1e-4, 0.992))
    hi = float(np.clip(hi_hz / nyq, lo + 1e-4, 0.998))
    sos = signal.butter(order, [lo, hi], btype="band", output="sos")
    return signal.sosfilt(sos, x, axis=0).astype(np.float32)


def lp_filter(x: np.ndarray, cutoff_hz: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    sos = signal.butter(order, float(np.clip(cutoff_hz / nyq, 1e-4, 0.998)), btype="low", output="sos")
    return signal.sosfilt(sos, x, axis=0).astype(np.float32)


def hp_filter(x: np.ndarray, cutoff_hz: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    sos = signal.butter(order, float(np.clip(cutoff_hz / nyq, 1e-4, 0.998)), btype="high", output="sos")
    return signal.sosfilt(sos, x, axis=0).astype(np.float32)


def pan_stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """Constant-power stereo panning (`-1.0` left .. `+1.0` right)."""
    p = float(np.clip(pan, -1.0, 1.0))
    angle = (p + 1.0) * (math.pi / 4.0)
    return np.stack([mono * math.cos(angle), mono * math.sin(angle)], axis=-1).astype(np.float32)


def pan_sweep_stereo(mono: np.ndarray, pan_curve: np.ndarray) -> np.ndarray:
    """Time-varying constant-power stereo panner."""
    p = np.clip(pan_curve, -1.0, 1.0)
    angle = (p + 1.0) * (math.pi / 4.0)
    return np.stack([mono * np.cos(angle), mono * np.sin(angle)], axis=-1).astype(np.float32)


def add_stereo(bus: np.ndarray, event: np.ndarray, start_s: float, gain: float = 1.0) -> None:
    """Mix a mono or stereo event onto the master stereo bus at exact sample time."""
    if event.ndim == 1:
        event = pan_stereo(event, 0.0)
    idx = int(round(start_s * SR))
    if idx >= len(bus) or idx + len(event) <= 0:
        return
    src_s = max(0, -idx)
    dst_s = max(0, idx)
    clen = min(len(event) - src_s, len(bus) - dst_s)
    if clen > 0:
        bus[dst_s : dst_s + clen] += event[src_s : src_s + clen] * float(gain)


def env_ad(n: int, att_s: float, dec_s: float, pow_dec: float = 1.6) -> np.ndarray:
    t = np.arange(n, dtype=np.float64) / SR
    att = np.clip(t / max(1e-4, att_s), 0.0, 1.0)
    dec = np.exp(-((np.maximum(0.0, t - att_s) / max(1e-4, dec_s)) ** pow_dec))
    return (att * dec).astype(np.float32)


def env_asr(n: int, att_s: float, rel_s: float) -> np.ndarray:
    env = np.ones(n, dtype=np.float64)
    na = min(n, max(1, int(round(att_s * SR))))
    nr = min(n, max(1, int(round(rel_s * SR))))
    env[:na] *= 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, na)))
    env[-nr:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, nr)))
    return env.astype(np.float32)


def soft_clip(x: np.ndarray, drive: float = 1.0) -> np.ndarray:
    if drive <= 1e-6:
        return x.astype(np.float32)
    return (np.tanh(x * drive) / math.tanh(drive)).astype(np.float32)


def normalize_peak(x: np.ndarray, target: float = 1.0) -> np.ndarray:
    pk = float(np.max(np.abs(x))) + 1e-8
    return (x * (target / pk)).astype(np.float32)


def pink_noise(rng: np.random.Generator, n: int) -> np.ndarray:
    """Spectral 1/f pink noise via FFT shaping."""
    w = rng.standard_normal(n).astype(np.float64)
    spec = np.fft.rfft(w)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    scale = np.ones_like(freqs)
    scale[1:] = 1.0 / np.sqrt(freqs[1:])
    scale[0] = 0.0
    y = np.fft.irfft(spec * scale, n=n)
    return normalize_peak(y, 1.0)


def stretch_stereo_linear(stereo: np.ndarray, target_len: int) -> np.ndarray:
    """Linearly time-stretch stereo audio to `target_len` samples (pitch-lowered slow-mo effect)."""
    if len(stereo) == target_len or len(stereo) < 2:
        return stereo.copy()
    x_old = np.linspace(0.0, 1.0, len(stereo), dtype=np.float64)
    x_new = np.linspace(0.0, 1.0, target_len, dtype=np.float64)
    out_l = np.interp(x_new, x_old, stereo[:, 0])
    out_r = np.interp(x_new, x_old, stereo[:, 1])
    return np.stack([out_l, out_r], axis=-1).astype(np.float32)


def sfx_whoosh(
    rng: np.random.Generator,
    dur_s: float = 0.24,
    pan_from: float = -0.55,
    pan_to: float = 0.55,
    lo_hz: float = 220.0,
    hi_hz: float = 2400.0,
    sub_hz: float = 62.0,
    apex_ratio: float = 0.45,
) -> np.ndarray:
    """3-Layer cinematic camera/motion whoosh whose intensity apex lands at `dur_s * apex_ratio`."""
    n = max(16, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(1e-4, dur_s)

    # Asymmetric bell peaking cleanly at apex_ratio
    bell = np.where(
        u <= apex_ratio,
        np.maximum(0.0, np.sin(0.5 * math.pi * (u / max(1e-4, apex_ratio)))) ** 1.7,
        np.maximum(0.0, np.cos(0.5 * math.pi * ((u - apex_ratio) / max(1e-4, 1.0 - apex_ratio)))) ** 1.9,
    ).astype(np.float32)

    # Sub pressure push (40-80 Hz)
    f_sub = sub_hz * (0.85 + 0.35 * bell)
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32) * (bell ** 1.3)
    sub = bp_filter(sub, 38.0, 86.0, order=2)

    # Mid Doppler rush (200 Hz - 2 kHz)
    noise = pink_noise(rng, n)
    mid_lo = bp_filter(noise, lo_hz, min(hi_hz * 0.55, 1100.0), order=2)
    mid_hi = bp_filter(noise, max(lo_hz * 1.6, 550.0), hi_hz, order=2)
    mid = (mid_lo * (1.0 - 0.45 * bell) + mid_hi * (0.35 + 0.65 * bell)) * bell

    # High air shear (4 - 11 kHz)
    high = bp_filter(rng.standard_normal(n).astype(np.float32), 4000.0, 10800.0, order=2) * (bell ** 1.8)

    mono = 0.44 * sub + 0.50 * mid + 0.24 * high
    pan_curve = pan_from + (pan_to - pan_from) * (3.0 * u * u - 2.0 * u * u * u)
    return normalize_peak(pan_sweep_stereo(mono, pan_curve), 0.90)


# ==============================================================================
# 0. CONTINUOUS OUTDOOR DESERT WIND / STUDIO ROOM-TONE BED (-36 dB)
# ==============================================================================

def synth_room_tone_bed(rng: np.random.Generator) -> np.ndarray:
    """
    Continuous 38.0 s stage-aware ambient bed sitting at ~-36 dB RMS (~0.0158 linear):
    - Stage 1 (Beats 1 & 6: f=1..300, f=2041..2280): Golden-hour desert range breeze +
      warm canyon air + fine high-altitude dust hiss.
    - Stage 2 (Beats 2-5: f=301..2040): Velvet macro studio/cutaway proximity air floor
      so transitions and quiet pockets never feel digitally dead.
    - Climax Suction Dip: Drops gently right before `backface_punch` (f=1183..1188)
      to maximize the IMAX 350 ms BGM silence contrast.
    """
    n = TOTAL_SAMPLES
    t = np.arange(n, dtype=np.float64) / SR

    # Stage 1 outdoor desert wind (decorrelated L/R pink air + open-plain low rumble)
    wind_l = bp_filter(pink_noise(rng, n), 170.0, 1350.0, order=2)
    wind_r = bp_filter(pink_noise(rng, n), 190.0, 1420.0, order=2)
    dust_l = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 9400.0, order=2)
    dust_r = bp_filter(rng.standard_normal(n).astype(np.float32), 4400.0, 9800.0, order=2)
    sub_air = bp_filter(pink_noise(rng, n), 42.0, 88.0, order=2)

    gust_l = (0.72 + 0.28 * np.sin(2.0 * math.pi * 0.19 * t + 0.3)).astype(np.float32)
    gust_r = (0.72 + 0.28 * np.sin(2.0 * math.pi * 0.14 * t + 1.8)).astype(np.float32)

    desert = np.stack([
        0.74 * wind_l * gust_l + 0.16 * dust_l * gust_l + 0.42 * sub_air,
        0.74 * wind_r * gust_r + 0.16 * dust_r * gust_r + 0.42 * sub_air,
    ], axis=-1).astype(np.float32)

    # Stage 2 subtle macro studio room tone (warmer, tighter, cleaner)
    studio_l = bp_filter(pink_noise(rng, n), 110.0, 820.0, order=2)
    studio_r = bp_filter(pink_noise(rng, n), 125.0, 860.0, order=2)
    studio_sub = bp_filter(pink_noise(rng, n), 44.0, 78.0, order=2)
    studio_hi = bp_filter(rng.standard_normal(n).astype(np.float32), 4600.0, 8800.0, order=2)
    studio = np.stack([
        0.62 * studio_l + 0.48 * studio_sub + 0.08 * studio_hi,
        0.62 * studio_r + 0.48 * studio_sub + 0.08 * studio_hi,
    ], axis=-1).astype(np.float32)

    # Smooth Stage 1 <-> Stage 2 crossfade mask
    mask_s2 = np.zeros(n, dtype=np.float32)
    i_s2_in = int(round(ev_time("stage2_enter") * SR))
    i_s2_out = int(round(ev_time("payoff_cut") * SR))
    xfade = int(round(0.18 * SR))
    mask_s2[i_s2_in:i_s2_out] = 1.0
    if i_s2_in >= xfade:
        mask_s2[i_s2_in - xfade : i_s2_in] = np.linspace(0.0, 1.0, xfade, dtype=np.float32)
    if i_s2_out + xfade <= n:
        mask_s2[i_s2_out : i_s2_out + xfade] = np.linspace(1.0, 0.0, xfade, dtype=np.float32)

    bed = desert * (1.0 - mask_s2)[:, None] + studio * mask_s2[:, None]

    # Normalize bed precisely to -36 dB RMS (~0.01585)
    cur_rms = float(np.sqrt(np.mean(bed.astype(np.float64) ** 2))) + 1e-9
    target_rms = 10.0 ** (-36.0 / 20.0)
    bed *= float(target_rms / cur_rms)

    # Dramatic suction dip during the pre-punch silence pocket (`bgm_silence_start` -> `backface_punch`)
    dip = np.ones(n, dtype=np.float32)
    i_dip0 = int(round((ev_time("bgm_silence_start") - 0.05) * SR))
    i_dip1 = int(round(ev_time("backface_punch") * SR))
    i_rec1 = int(round((ev_time("bgm_resume") + 0.18) * SR))
    if i_dip1 > i_dip0:
        dip[i_dip0:i_dip1] = np.linspace(1.0, 0.18, i_dip1 - i_dip0, dtype=np.float32)
    if i_rec1 > i_dip1:
        dip[i_dip1:i_rec1] = np.linspace(0.28, 1.0, i_rec1 - i_dip1, dtype=np.float32)

    bed *= dip[:, None]
    bed *= env_asr(n, 0.06, 0.08)[:, None]
    return bed.astype(np.float32)


# ==============================================================================
# 1. BEAT 1 — AK-47 BOLT RACK, SUPERSONIC BLAST, 0.08x WHOOSH & HEART PEEPHOLE
# ==============================================================================

def sfx_ak47_bolt_rack(rng: np.random.Generator) -> np.ndarray:
    """
    `bolt_rack` (f=10): Crisp metallic AK-47 bolt/hammer click.
    3-Layer Foley:
    - Sub (55-80 Hz): Tight stamped-steel receiver thud
    - Mid (450-1950 Hz): Dual-transient bolt carrier latch + sear lock
    - High (4.5-11.8 kHz): Razor-crisp steel-on-steel metallic *chk-clack* + tiny spring ping
    """
    dur_s = 0.20
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    out = np.zeros(n, dtype=np.float32)

    # Two rapid steel contacts: primary click at t=0.000s, secondary lock at t=0.052s
    for onset_s, amp, pitch_mul in [(0.000, 1.00, 1.00), (0.052, 0.78, 1.18)]:
        idx = int(round(onset_s * SR))
        mlen = min(n - idx, int(round(0.11 * SR)))
        if mlen <= 8:
            continue
        tm = np.arange(mlen, dtype=np.float64) / SR

        sub = np.sin(2.0 * math.pi * (68.0 * pitch_mul) * tm).astype(np.float32) * env_ad(mlen, 0.001, 0.022, 2.0)
        mid_ring = (
            0.55 * np.sin(2.0 * math.pi * 920.0 * pitch_mul * tm)
            + 0.35 * np.sin(2.0 * math.pi * 1580.0 * pitch_mul * tm + 0.5)
            + 0.25 * bp_filter(rng.standard_normal(mlen).astype(np.float32), 480.0, 1950.0, order=3)
        ).astype(np.float32) * env_ad(mlen, 0.0008, 0.028, 2.2)

        hi_ring = (
            0.48 * np.sin(2.0 * math.pi * 4950.0 * pitch_mul * tm)
            + 0.32 * np.sin(2.0 * math.pi * 7620.0 * pitch_mul * tm + 1.1)
            + 0.65 * bp_filter(rng.standard_normal(mlen).astype(np.float32), 4500.0, 11800.0, order=3)
        ).astype(np.float32) * env_ad(mlen, 0.0005, 0.018, 2.4)

        out[idx : idx + mlen] += amp * (0.28 * sub + 0.48 * mid_ring + 0.52 * hi_ring)

    # Subtle steel recoil spring ping tail
    spring = (
        0.16 * np.sin(2.0 * math.pi * 3150.0 * t) * np.exp(-t / 0.055)
        + 0.10 * np.sin(2.0 * math.pi * 6280.0 * t + 0.8) * np.exp(-t / 0.032)
    ).astype(np.float32)
    out += spring
    return pan_stereo(normalize_peak(soft_clip(out, drive=1.25), 0.88), -0.38)


def sfx_ak47_fire_hybrid(
    rng: np.random.Generator,
    sample_a: np.ndarray | None,
    sample_b: np.ndarray | None,
) -> np.ndarray:
    """
    `ak47_fire` (f=28): Huge AK-47 muzzle blast combining:
    - Real `pd_gunshot_a.wav` (primary supersonic muzzle report)
    - Real `pd_gunshot_b.wav` (mechanical receiver & body punch, offset +6 ms for width)
    - Sub (55 Hz): Massive chest-rattling propellant shockwave drop (78 Hz -> 46 Hz)
    - Mid (220 Hz - 1.9 kHz): Desert canyon blast roar + warm propellant expansion
    - High (4 - 12 kHz): Razor supersonic N-wave ballistic crack + brass eject clink
    """
    dur_s = 1.05
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    st = np.zeros((n, CHANNELS), dtype=np.float32)

    # 1. Real staged PD gunshot samples
    if sample_a is not None:
        add_stereo(st, sample_a, 0.0, gain=0.92)
    if sample_b is not None:
        # Slight 6 ms micro-delay + subtle stereo flip for massive Hollywood blast width
        b_wide = np.stack([sample_b[:, 1], sample_b[:, 0]], axis=-1)
        add_stereo(st, b_wide, 0.006, gain=0.68)

    # 2. Procedural 55 Hz Sub-Punch (78 -> 45 Hz exponential drop)
    f_sub = 45.0 + 34.0 * np.exp(-t / 0.065)
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32)
    sub = soft_clip(sub * 1.4, drive=1.5) * env_ad(n, 0.002, 0.24, 1.55)
    sub = bp_filter(sub, 38.0, 86.0, order=2)
    add_stereo(st, pan_stereo(sub, -0.18), 0.0, gain=0.88)

    # 3. Mid propellant roar + desert canyon tail (200 Hz - 2 kHz)
    roar_l = bp_filter(pink_noise(rng, n), 200.0, 1850.0, order=2) * env_ad(n, 0.003, 0.34, 1.35)
    roar_r = bp_filter(pink_noise(rng, n), 215.0, 1920.0, order=2) * env_ad(n, 0.004, 0.38, 1.32)
    st += np.stack([roar_l, roar_r], axis=-1) * 0.42

    # 4. High supersonic N-wave ballistic crack (4 - 12 kHz)
    crack_n = int(round(0.14 * SR))
    crack_w = bp_filter(rng.standard_normal(crack_n).astype(np.float32), 4000.0, 12000.0, order=3)
    crack_w *= env_ad(crack_n, 0.0005, 0.024, 2.2)
    add_stereo(st, pan_stereo(crack_w, -0.25), 0.0, gain=0.72)

    # 5. Hot brass casing eject micro-ping at +100 ms (f=34)
    clink_n = int(round(0.18 * SR))
    tc = np.arange(clink_n, dtype=np.float64) / SR
    clink = (
        0.45 * np.sin(2.0 * math.pi * 5420.0 * tc) * np.exp(-tc / 0.045)
        + 0.35 * np.sin(2.0 * math.pi * 8310.0 * tc + 0.7) * np.exp(-tc / 0.028)
        + 0.22 * np.sin(2.0 * math.pi * 11100.0 * tc + 1.4) * np.exp(-tc / 0.018)
    ).astype(np.float32) * env_ad(clink_n, 0.001, 0.06, 1.5)
    add_stereo(st, pan_stereo(clink, -0.62), 0.10, gain=0.22)

    return normalize_peak(soft_clip(st, drive=1.22), 0.96)


def sfx_slowmo_bullet_whoosh(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """
    `0.08x` time-stretch bullet flight whoosh (`f=34..186`, ~2.53 s):
    - Sub (40-78 Hz): Deep time-stretched Mach-2.1 shock-cone rumble
    - Mid (200-1400 Hz): Helical 3,000 RPM spinning rifling air flutter + Doppler drop
    - High (4-9.5 kHz): Silky slow-motion vapor trail & copper boundary-layer hiss
    - Sweeps stereo L -> R (-0.72 -> +0.42) tracking the 7.62mm round across the desert range.
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(1e-4, dur_s)

    # Time-dilation pitch droop (time slowing down into 0.08x)
    f_sub = 74.0 - 28.0 * (u ** 0.75) + 4.5 * np.sin(2.0 * math.pi * 6.5 * t)
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32)
    sub = bp_filter(sub, 38.0, 82.0, order=2)

    # Spinning bullet helical flutter (amplitude modulated pink bandpass)
    spin_hz = 16.0 - 6.0 * u
    flutter = (0.68 + 0.32 * np.sin(2.0 * math.pi * np.cumsum(spin_hz) / SR)).astype(np.float32)
    mid_air = bp_filter(pink_noise(rng, n), 210.0, 1280.0, order=3) * flutter
    # Subtle whistling bullet core harmonic
    f_whistle = 540.0 - 180.0 * u + 12.0 * np.sin(2.0 * math.pi * 5.0 * t)
    whistle = np.sin(2.0 * math.pi * np.cumsum(f_whistle) / SR).astype(np.float32) * 0.22 * flutter

    # High boundary-layer air shear
    hi_air = bp_filter(rng.standard_normal(n).astype(np.float32), 4000.0, 9200.0, order=2) * (0.45 + 0.55 * flutter)

    env = env_asr(n, 0.12, 0.24) * (0.65 + 0.35 * np.sin(math.pi * np.clip(u, 0.0, 1.0))).astype(np.float32)
    mono = (0.50 * sub + 0.46 * (mid_air + whistle) + 0.20 * hi_air) * env

    pan_curve = -0.72 + 1.14 * (u ** 0.92)
    return normalize_peak(pan_sweep_stereo(mono, pan_curve), 0.78)


def sfx_vest_surface_touch(rng: np.random.Generator) -> np.ndarray:
    """
    `vest_surface_touch` (f=204): Crisp heavy 1000D ballistic Cordura fabric thump
    as the 7.62mm copper nose kisses the outer vest surface & time freezes 10,000x.
    """
    dur_s = 0.34
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Sub fabric-on-chest thump (74 -> 48 Hz)
    f_sub = 48.0 + 28.0 * np.exp(-t / 0.025)
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32) * env_ad(n, 0.002, 0.095, 1.7)
    sub = bp_filter(sub, 40.0, 84.0, order=2)

    # Mid taut heavy nylon slap (240 - 1400 Hz)
    mid = bp_filter(pink_noise(rng, n), 240.0, 1450.0, order=3) * env_ad(n, 0.0015, 0.055, 2.0)

    # High coarse weave contact brush (4.2 - 9.8 kHz)
    high = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 9800.0, order=3) * env_ad(n, 0.001, 0.035, 2.1)

    mono = 0.62 * sub + 0.48 * mid + 0.30 * high
    return pan_stereo(normalize_peak(soft_clip(mono, drive=1.15), 0.86), 0.14)


def sfx_peephole_open(rng: np.random.Generator) -> np.ndarray:
    """
    `peephole_open` (f=212): Clean tactile X-ray iris aperture reveal opening onto the
    beating heart 25 mm behind the vest.
    """
    dur_s = 0.56
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s

    sub = np.sin(2.0 * math.pi * (54.0 + 14.0 * u) * t).astype(np.float32) * env_asr(n, 0.06, 0.22)
    # Subtle optical-lens crystalline sweep (Mid + High)
    f_iris = 380.0 + 620.0 * (u ** 0.75)
    ph = 2.0 * math.pi * np.cumsum(f_iris) / SR
    mid = (
        0.55 * np.sin(ph)
        + 0.28 * np.sin(2.0 * ph + 0.4)
        + 0.35 * bp_filter(pink_noise(rng, n), 420.0, 1650.0, order=2)
    ).astype(np.float32) * env_ad(n, 0.035, 0.24, 1.6)

    high = bp_filter(rng.standard_normal(n).astype(np.float32), 4500.0, 10500.0, order=2) * env_ad(n, 0.04, 0.18, 1.8)

    left = 0.46 * sub + 0.42 * mid + 0.22 * high
    right = 0.46 * sub + 0.42 * np.roll(mid, 14) + 0.22 * bp_filter(rng.standard_normal(n).astype(np.float32), 4600.0, 10800.0, order=2) * env_ad(n, 0.04, 0.18, 1.8)
    return normalize_peak(np.stack([left, right], axis=-1), 0.72)


def synth_single_heartbeat_thump(
    rng: np.random.Generator,
    base_hz: float = 50.0,
    dur_s: float = 0.26,
    imax_weight: float = 1.0,
) -> np.ndarray:
    """Single physiological valve closure thump (`LUB` or `DUB`) with thoracic cavity resonance."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Sub cardiac muscle thump (pitch drops slightly as valve closes)
    f_sub = base_hz * (0.86 + 0.34 * np.exp(-t / 0.032))
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32)
    sub2 = 0.42 * np.sin(2.0 * math.pi * (base_hz * 1.92) * t + 0.25).astype(np.float32)
    sub_body = soft_clip((sub + sub2) * (1.15 * imax_weight), drive=1.35) * env_ad(n, 0.010, 0.082, 1.65)
    sub_body = lp_filter(sub_body, 145.0, order=3)

    # Mid chest-cavity damped blood surge (180 - 520 Hz)
    mid = bp_filter(pink_noise(rng, n), 170.0, 520.0, order=3) * env_ad(n, 0.012, 0.068, 1.75)

    # Very subtle valve click / arterial rush (High, low in level for warmth)
    high = bp_filter(rng.standard_normal(n).astype(np.float32), 3800.0, 6800.0, order=2) * env_ad(n, 0.008, 0.030, 2.0)

    mono = 0.80 * sub_body + 0.34 * mid + 0.06 * high
    return normalize_peak(mono, 0.96)


def sfx_lub_dub_heartbeat(
    rng: np.random.Generator,
    dub_delay_s: float = 0.195,
    base_hz: float = 50.0,
    imax_weight: float = 1.0,
    pan: float = 0.0,
) -> np.ndarray:
    """Deep visceral 50 Hz `LUB-DUB` double cardiac heartbeat."""
    total_s = dub_delay_s + 0.34
    n = int(round(total_s * SR))
    st = np.zeros((n, CHANNELS), dtype=np.float32)

    lub = synth_single_heartbeat_thump(rng, base_hz=base_hz, dur_s=0.28, imax_weight=imax_weight)
    dub = synth_single_heartbeat_thump(rng, base_hz=base_hz * 1.22, dur_s=0.24, imax_weight=imax_weight * 0.90)

    add_stereo(st, pan_stereo(lub, pan), 0.0, gain=1.00)
    add_stereo(st, pan_stereo(dub, pan), dub_delay_s, gain=0.76)
    return normalize_peak(st, 0.96)


# ==============================================================================
# 2. BEAT 2 — CORDURA RIP, CERAMIC SHATTER + STEREO SHARDS & COPPER SQUISH
# ==============================================================================

def sfx_cordura_rip(rng: np.random.Generator) -> np.ndarray:
    """
    `cordura_rip` (f=365): Tight tearing 1000D ballistic nylon rip.
    - Sub (48-80 Hz): Tight punchy weave pull
    - Mid (280 Hz - 2 kHz): Rapid staggered nylon yarn snaps (canvas/denim tear signature)
    - High (4 - 11.5 kHz): Crisp high-tensile synthetic thread shear
    """
    dur_s = 0.36
    n = int(round(dur_s * SR))
    st = np.zeros((n, CHANNELS), dtype=np.float32)

    # Sub fabric tug
    t = np.arange(n, dtype=np.float64) / SR
    sub = np.sin(2.0 * math.pi * (62.0 - 14.0 * (t / dur_s)) * t).astype(np.float32) * env_ad(n, 0.004, 0.09, 1.8)
    sub = bp_filter(sub, 40.0, 84.0, order=2)
    add_stereo(st, pan_stereo(sub, -0.05), 0.0, gain=0.44)

    # 16 micro-strand tearing impulses accelerating across 240 ms
    for i in range(16):
        u = i / 15.0
        t0 = 0.002 + 0.215 * (u ** 1.15) + float(rng.uniform(-0.003, 0.003))
        t0 = max(0.0, t0)
        mlen = int(round(rng.uniform(0.018, 0.036) * SR))
        w = rng.standard_normal(mlen).astype(np.float32)
        mid_tear = bp_filter(w, rng.uniform(320.0, 720.0), rng.uniform(1350.0, 2150.0), order=3)
        hi_tear = bp_filter(w, rng.uniform(4200.0, 6200.0), rng.uniform(8600.0, 11800.0), order=3)
        snap = (0.62 * mid_tear + 0.56 * hi_tear) * env_ad(mlen, 0.001, 0.014, 2.1)
        pan = float(rng.uniform(-0.32, 0.32))
        amp = float(0.55 + 0.45 * math.sin(math.pi * u))
        add_stereo(st, pan_stereo(snap, pan), t0, gain=amp * 0.45)

    return normalize_peak(soft_clip(st, drive=1.18), 0.88)


def sfx_ceramic_contact_crack(rng: np.random.Generator) -> np.ndarray:
    """
    `ceramic_contact` (f=455): Initial hairline strike-face ping as the sharp 7.62mm steel tip
    strikes the 8 mm Boron-Carbide ceramic tile before catastrophic fracture at f=498.
    """
    dur_s = 0.48
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    sub = np.sin(2.0 * math.pi * 70.0 * t).astype(np.float32) * env_ad(n, 0.001, 0.055, 2.0)
    mid = (
        0.55 * np.sin(2.0 * math.pi * 1380.0 * t) * np.exp(-t / 0.05)
        + 0.45 * bp_filter(rng.standard_normal(n).astype(np.float32), 620.0, 1980.0, order=3) * env_ad(n, 0.0008, 0.045, 2.2)
    ).astype(np.float32)
    hi = (
        0.52 * np.sin(2.0 * math.pi * 5180.0 * t) * np.exp(-t / 0.04)
        + 0.40 * np.sin(2.0 * math.pi * 8450.0 * t + 0.6) * np.exp(-t / 0.025)
        + 0.65 * bp_filter(rng.standard_normal(n).astype(np.float32), 4800.0, 11800.0, order=3) * env_ad(n, 0.0005, 0.06, 2.0)
    ).astype(np.float32)

    # Hairline fracture creeping clicks leading toward f=498
    st = pan_stereo(0.42 * sub + 0.46 * mid + 0.54 * hi, -0.08)
    for k in range(6):
        tk = 0.06 + k * 0.058 + float(rng.uniform(-0.01, 0.01))
        clen = int(round(0.024 * SR))
        c = bp_filter(rng.standard_normal(clen).astype(np.float32), 4500.0, 11200.0, order=3) * env_ad(clen, 0.0005, 0.009, 2.4)
        add_stereo(st, pan_stereo(c, float(rng.uniform(-0.45, 0.45))), tk, gain=0.28 + 0.05 * k)

    return normalize_peak(st, 0.84)


def sfx_ceramic_shatter_burst(rng: np.random.Generator) -> np.ndarray:
    """
    `ceramic_shatter` (f=498): Explosive Boron-Carbide crystalline ceramic shatter +
    36 stereo micro-shards panning dynamically across L/R!
    - Sub (42-80 Hz): Explosive ceramic fracture shockwave drop
    - Mid (280 Hz - 2 kHz): Dense porcelain/stone fracture crunch & structural breakup
    - High (4 - 12 kHz): 36 crystalline Boron-Carbide shards zipping & clinking L/R
    """
    dur_s = 1.65
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    st = np.zeros((n, CHANNELS), dtype=np.float32)

    # 1. Sub fracture punch (76 -> 42 Hz)
    f_sub = 42.0 + 36.0 * np.exp(-t / 0.055)
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32)
    sub = bp_filter(soft_clip(sub * 1.35, drive=1.35), 38.0, 84.0, order=2) * env_ad(n, 0.0015, 0.24, 1.6)
    add_stereo(st, pan_stereo(sub, 0.0), 0.0, gain=0.86)

    # 2. Mid core shatter crunch (stereo decorrelated)
    mid_l = bp_filter(pink_noise(rng, n), 260.0, 1950.0, order=3) * env_ad(n, 0.001, 0.26, 1.55)
    mid_r = bp_filter(pink_noise(rng, n), 280.0, 1980.0, order=3) * env_ad(n, 0.001, 0.28, 1.55)
    st += np.stack([mid_l, mid_r], axis=-1) * 0.56

    # 3. Initial ultra-crisp glass/ceramic crackle burst (4 - 12 kHz)
    hi_l = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 12000.0, order=3) * env_ad(n, 0.0006, 0.18, 1.7)
    hi_r = bp_filter(rng.standard_normal(n).astype(np.float32), 4400.0, 12000.0, order=3) * env_ad(n, 0.0006, 0.19, 1.7)
    st += np.stack([hi_l, hi_r], axis=-1) * 0.62

    # 4. 36 Individual crystalline ceramic micro-shards bursting & panning across L/R
    for i in range(36):
        onset_s = 0.004 + float(rng.exponential(0.24))
        onset_s = min(onset_s, dur_s - 0.16)
        slen = int(round(rng.uniform(0.055, 0.16) * SR))
        ts = np.arange(slen, dtype=np.float64) / SR

        f1 = float(rng.uniform(2900.0, 6800.0))
        f2 = f1 * float(rng.uniform(1.38, 1.74))  # inharmonic ceramic mode
        f3 = min(11900.0, f1 * float(rng.uniform(2.05, 2.65)))

        shard = (
            0.52 * np.sin(2.0 * math.pi * f1 * ts) * np.exp(-ts / rng.uniform(0.022, 0.055))
            + 0.34 * np.sin(2.0 * math.pi * f2 * ts + rng.uniform(0, 6.28)) * np.exp(-ts / rng.uniform(0.015, 0.040))
            + 0.22 * np.sin(2.0 * math.pi * f3 * ts + rng.uniform(0, 6.28)) * np.exp(-ts / rng.uniform(0.010, 0.026))
            + 0.28 * bp_filter(rng.standard_normal(slen).astype(np.float32), 4800.0, 11800.0, order=2) * env_ad(slen, 0.0005, 0.012, 2.2)
        ).astype(np.float32) * env_ad(slen, 0.0005, 0.08, 1.5)

        pan_start = float(rng.uniform(-0.35, 0.35))
        pan_end = float(np.clip(pan_start + rng.choice([-1.0, 1.0]) * rng.uniform(0.38, 0.72), -0.95, 0.95))
        u_s = np.linspace(0.0, 1.0, slen, dtype=np.float32)
        shard_st = pan_sweep_stereo(shard, pan_start + (pan_end - pan_start) * u_s)
        amp = float(rng.uniform(0.14, 0.34)) * math.exp(-onset_s / 0.85)
        add_stereo(st, shard_st, onset_s, gain=amp)

    return normalize_peak(soft_clip(st, drive=1.18), 0.94)


def sfx_metallic_copper_squish(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """
    `f=540..640` (`bullet_flatten_peak`): Heavy ductile copper/lead mushroom flattening
    ("like a penny on train tracks").
    - Sub (44-76 Hz): Crushing hydraulic compression rumble
    - Mid (240 Hz - 1.8 kHz): Bending brass/copper metal groan & pitch-sagging stress creak
    - High (4 - 9.8 kHz): Metallic jacket scrape & micro-petal folding screech
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(1e-4, dur_s)

    # Sub crushing load rising to peak at f=640
    f_sub = 66.0 - 20.0 * (u ** 1.1)
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32)
    sub = bp_filter(soft_clip(sub * 1.3, drive=1.35), 40.0, 82.0, order=2)

    # Mid ductile metal squish/groan (FM-modulated sagging brass harmonics)
    f_car = 520.0 - 265.0 * (u ** 0.85) + 18.0 * np.sin(2.0 * math.pi * 11.0 * t)
    ph_c = 2.0 * math.pi * np.cumsum(f_car) / SR
    mod = 1.6 * np.sin(2.0 * math.pi * (145.0 - 65.0 * u) * t)
    mid_groan = (
        0.52 * np.sin(ph_c + mod)
        + 0.34 * np.sin(1.618 * ph_c + 0.5 * mod)
        + 0.32 * bp_filter(pink_noise(rng, n), 320.0, 1750.0, order=3)
    ).astype(np.float32)
    mid_groan = bp_filter(mid_groan, 220.0, 1950.0, order=2)

    # High copper jacket shear & folding stress
    f_hi = 4600.0 + 1800.0 * np.sin(math.pi * u)
    hi_scrape = (
        0.38 * np.sin(2.0 * math.pi * np.cumsum(f_hi) / SR)
        + 0.62 * bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 9800.0, order=3)
    ).astype(np.float32)

    # Intensity swells steadily and resolves sharply right at f=640
    env = (np.sin(math.pi * np.clip(u, 0.0, 1.0)) ** 0.85).astype(np.float32) * env_asr(n, 0.14, 0.18)
    left = (0.50 * sub + 0.54 * mid_groan + 0.28 * hi_scrape) * env
    right = (0.50 * sub + 0.54 * np.roll(mid_groan, 24) + 0.28 * np.roll(hi_scrape, -18)) * env
    return normalize_peak(soft_clip(np.stack([left, right], axis=-1), drive=1.22), 0.84)


# ==============================================================================
# 3. BEAT 3 — KEVLAR TRAMPOLINE SHIMMER, CC0 SUB BRAAM & SPIN-DOWN DEAD STOP
# ==============================================================================

def sfx_kevlar_impact_and_shimmer(
    rng: np.random.Generator,
    braam_sample: np.ndarray | None,
) -> np.ndarray:
    """
    `kevlar_impact` (f=768) -> `kevlar_wave_peak` (f=885) -> `catcher_mitt_cut` (f=973):
    - Impact transient at t=0.0s (f=768): Heavy blunt-coin slap into 30-ply golden weave
    - Taut bowstring / trampoline harmonic tension shimmer peaking at +1.95 s (f=885):
      8,000 m/s aramid wave harmonics radiating wide across stereo L/R
    - Real `cc0_sub_braam.wav` swell sculpted to peak right into `kevlar_wave_peak`!
    """
    dur_s = 3.45  # Covers f=768 (12.80s) through f=975 (16.25s)
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    peak_s = ev_time("kevlar_wave_peak") - ev_time("kevlar_impact")  # 1.950 s
    st = np.zeros((n, CHANNELS), dtype=np.float32)

    # 1. Blunt-coin impact slap at f=768 (Sub + Mid + High)
    imp_n = int(round(0.42 * SR))
    ti = np.arange(imp_n, dtype=np.float64) / SR
    f_imp = 44.0 + 38.0 * np.exp(-ti / 0.040)
    imp_sub = np.sin(2.0 * math.pi * np.cumsum(f_imp) / SR).astype(np.float32) * env_ad(imp_n, 0.002, 0.16, 1.6)
    imp_mid = bp_filter(pink_noise(rng, imp_n), 220.0, 1450.0, order=3) * env_ad(imp_n, 0.0015, 0.085, 1.9)
    imp_hi = bp_filter(rng.standard_normal(imp_n).astype(np.float32), 4000.0, 9600.0, order=3) * env_ad(imp_n, 0.001, 0.045, 2.0)
    add_stereo(st, pan_stereo(0.72 * imp_sub + 0.56 * imp_mid + 0.30 * imp_hi, 0.0), 0.0, gain=0.92)

    # 2. Taut bowstring / trampoline harmonic tension shimmer peaking at `kevlar_wave_peak`
    # Rising tension envelope peaking smoothly at peak_s (1.95s)
    u_peak = np.where(
        t <= peak_s,
        np.maximum(0.0, t / max(1e-4, peak_s)) ** 0.85,
        np.exp(-((np.maximum(0.0, t - peak_s) / 0.82) ** 1.6)),
    ).astype(np.float32)

    # Stretching aramid pitch climbs slightly under load then stabilizes
    stretch_mul = 1.0 + 0.16 * np.tanh(t / 1.15)
    bow_l = np.zeros(n, dtype=np.float64)
    bow_r = np.zeros(n, dtype=np.float64)
    # Harmonically rich taut-string partials (Mid + High shimmer)
    partials = [
        (185.0, 0.42, 0.0, 0.0),
        (277.5, 0.34, 0.7, 0.4),
        (370.0, 0.30, 1.2, 1.1),
        (555.0, 0.25, 2.0, -0.6),
        (925.0, 0.20, 0.5, 1.8),
        (1480.0, 0.16, 1.7, -1.2),
        (4440.0, 0.12, 0.3, 2.1),
        (6660.0, 0.09, 2.4, -1.7),
        (8880.0, 0.06, 1.1, 2.5),
    ]
    for freq_hz, weight, ph0, detune_hz in partials:
        ph_l = 2.0 * math.pi * np.cumsum(freq_hz * stretch_mul) / SR + ph0
        ph_r = 2.0 * math.pi * np.cumsum((freq_hz + detune_hz) * stretch_mul) / SR + ph0 + 0.5
        trem_l = 0.78 + 0.22 * np.sin(2.0 * math.pi * (4.2 + 0.002 * freq_hz) * t)
        trem_r = 0.78 + 0.22 * np.sin(2.0 * math.pi * (4.5 + 0.002 * freq_hz) * t + 1.3)
        bow_l += weight * np.sin(ph_l) * trem_l
        bow_r += weight * np.sin(ph_r) * trem_r

    # Add wide radial tension-wave air shimmer (4 - 11 kHz)
    shim_l = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 11200.0, order=3)
    shim_r = bp_filter(rng.standard_normal(n).astype(np.float32), 4500.0, 11500.0, order=3)
    st[:, 0] += (0.48 * bow_l.astype(np.float32) + 0.18 * shim_l) * u_peak
    st[:, 1] += (0.48 * bow_r.astype(np.float32) + 0.18 * shim_r) * u_peak

    # 3. Layered real `cc0_sub_braam.wav` swell entering at +0.25 s and peaking right at kevlar_wave_peak
    if braam_sample is not None:
        braam = braam_sample.copy()
        bn = len(braam)
        # Sculpt braam as a taut cinematic tension swell (warm low-passed so it doesn't crowd voice)
        braam = lp_filter(braam, 680.0, order=2)
        braam *= env_asr(bn, 0.42, 0.48)[:, None]
        add_stereo(st, braam, max(0.0, peak_s - 0.95), gain=0.72)

    return normalize_peak(soft_clip(st, drive=1.12), 0.90)


def sfx_spin_down_dead_stop(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """
    `catcher_mitt_cut` (f=973) -> `spin_zero_stop` (f=1110, 18.500 s):
    Gyroscopic 3,000 -> 0 RPM bullet spin-down whirr + taut UHMWPE fiber tightening creak,
    stopping DEAD at exact `dur_s` (f=1110) with a crisp final kinetic lock-thock!
    """
    tail_s = 0.28  # Clean short lock resonance after dead stop (finishes well before f=1183 silence!)
    n_spin = int(round(dur_s * SR))
    n_tot = n_spin + int(round(tail_s * SR))
    st = np.zeros((n_tot, CHANNELS), dtype=np.float32)

    t = np.arange(n_spin, dtype=np.float64) / SR
    u = t / max(1e-4, dur_s)

    # Decelerating gyroscopic rifling whirr: velocity proportional to (1 - u) -> 0 at f=1110!
    vel = np.maximum(0.0, 1.0 - u)
    f_whirr = 62.0 + 880.0 * (vel ** 1.35)
    ph_w = 2.0 * math.pi * np.cumsum(f_whirr) / SR
    # Spinning harmonic whine + cyclic rifling modulation
    whirr = (
        0.52 * np.sin(ph_w)
        + 0.28 * np.sin(2.0 * ph_w + 0.5)
        + 0.16 * np.sin(3.0 * ph_w + 1.1)
    ).astype(np.float32)
    whirr = bp_filter(whirr, 140.0, 1950.0, order=2)

    # Sub tension drag (46 -> 72 Hz tightening catcher's mitt)
    f_sub = 46.0 + 26.0 * (u ** 0.9)
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32)
    sub = bp_filter(sub, 40.0, 82.0, order=2)

    # High fiber friction hiss tapering to zero as RPM hits 0
    hi_fric = bp_filter(rng.standard_normal(n_spin).astype(np.float32), 4200.0, 10200.0, order=3)
    hi_fric *= (0.25 + 0.75 * vel).astype(np.float32)

    # Tightening synthetic rope creaks as fibers lock
    creak_mod = (0.65 + 0.35 * np.sin(2.0 * math.pi * (3.5 + 9.0 * vel) * t)).astype(np.float32)
    spin_env = env_asr(n_spin, 0.08, 0.015) * (0.35 + 0.65 * (vel ** 0.35)).astype(np.float32)

    spin_l = (0.44 * sub + 0.52 * whirr * creak_mod + 0.22 * hi_fric) * spin_env
    spin_r = (0.44 * sub + 0.52 * np.roll(whirr, 16) * creak_mod + 0.22 * np.roll(hi_fric, -12)) * spin_env
    st[:n_spin, 0] += spin_l
    st[:n_spin, 1] += spin_r

    # Abrupt DEAD-STOP kinetic lock-thock right at f=1110 (t = dur_s)
    lock_n = int(round(tail_s * SR))
    tl = np.arange(lock_n, dtype=np.float64) / SR
    lock_sub = np.sin(2.0 * math.pi * (62.0 * np.exp(-tl / 0.08) + 38.0) * tl).astype(np.float32) * env_ad(lock_n, 0.002, 0.095, 1.9)
    lock_mid = bp_filter(pink_noise(rng, lock_n), 240.0, 1300.0, order=3) * env_ad(lock_n, 0.001, 0.045, 2.2)
    lock_hi = bp_filter(rng.standard_normal(lock_n).astype(np.float32), 4200.0, 9200.0, order=3) * env_ad(lock_n, 0.0008, 0.022, 2.4)
    lock_st = pan_stereo(0.75 * lock_sub + 0.52 * lock_mid + 0.26 * lock_hi, 0.04)
    add_stereo(st, lock_st, dur_s, gain=0.92)

    return normalize_peak(soft_clip(st, drive=1.16), 0.86)


# ==============================================================================
# 4. BEAT 4 — IMAX 350ms SILENCE SLEDGEHAMMER + LUB-DUB & TRAUMA FOAM WHOOSH
# ==============================================================================

def sfx_imax_backface_sledgehammer(
    rng: np.random.Generator,
    braam_sample: np.ndarray | None,
) -> np.ndarray:
    """
    `backface_punch` (f=1188, 19.800 s — DURING 350 ms BGM SILENCE f=1183..1204!):
    HUGE cinematic chest sledgehammer sub-thump designed to hit like an IMAX theater
    while BGM is completely muted, leaving crystal clarity for the LUB-DUB heartbeat
    at f=1189 (19.817s) & f=1201 (20.017s)!
    """
    dur_s = 0.72
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    st = np.zeros((n, CHANNELS), dtype=np.float32)

    # 1. Massive IMAX Sub Drop (92 Hz -> 36 Hz chest-wall shockwave)
    f_sub = 36.0 + 58.0 * np.exp(-t / 0.042)
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32)
    sub_harm = 0.36 * np.sin(2.0 * math.pi * np.cumsum(f_sub * 2.0) / SR + 0.2).astype(np.float32)
    sub_hit = soft_clip((sub + sub_harm) * 1.65, drive=1.55) * env_ad(n, 0.0025, 0.22, 1.55)
    sub_hit = lp_filter(sub_hit, 130.0, order=3)
    add_stereo(st, pan_stereo(sub_hit, 0.0), 0.0, gain=0.98)

    # 2. Mid heavy damped leather/sternum sledgehammer thud (160 - 780 Hz)
    mid_l = bp_filter(pink_noise(rng, n), 160.0, 780.0, order=3) * env_ad(n, 0.002, 0.11, 1.85)
    mid_r = bp_filter(pink_noise(rng, n), 175.0, 810.0, order=3) * env_ad(n, 0.002, 0.115, 1.85)
    st += np.stack([mid_l, mid_r], axis=-1) * 0.54

    # 3. Tight tactile liner-impact slap (4 - 7.8 kHz, ultra-short so heartbeat breathes cleanly)
    hi = bp_filter(rng.standard_normal(n).astype(np.float32), 4000.0, 7800.0, order=3) * env_ad(n, 0.001, 0.022, 2.4)
    add_stereo(st, pan_stereo(hi, 0.0), 0.0, gain=0.28)

    # 4. Tight low-passed punch slice from real `cc0_sub_braam.wav` for extra cinema weight
    if braam_sample is not None:
        bn = min(len(braam_sample), int(round(0.32 * SR)))
        b_punch = lp_filter(braam_sample[:bn], 160.0, order=2) * env_ad(bn, 0.004, 0.14, 1.8)[:, None]
        add_stereo(st, b_punch, 0.0, gain=0.45)

    return normalize_peak(soft_clip(st, drive=1.24), 0.98)


def sfx_bulge_rib_strain(rng: np.random.Generator) -> np.ndarray:
    """
    `bulge_peak_38mm` (f=1280): Deep tense liner-bulge pressure groan & rib-proximity strain
    as the rear backface stops 6 mm shy of the 44 mm rib-fracture threshold.
    """
    dur_s = 0.85
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s

    sub = np.sin(2.0 * math.pi * (46.0 + 12.0 * np.sin(math.pi * u)) * t).astype(np.float32)
    sub = bp_filter(sub, 38.0, 78.0, order=2)
    mid = bp_filter(pink_noise(rng, n), 210.0, 920.0, order=3) * (0.55 + 0.45 * np.sin(2.0 * math.pi * 6.5 * t)).astype(np.float32)
    hi = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 8200.0, order=2) * 0.22

    env = env_asr(n, 0.18, 0.28)
    left = (0.60 * sub + 0.44 * mid + 0.16 * hi) * env
    right = (0.60 * sub + 0.44 * np.roll(mid, 20) + 0.16 * np.roll(hi, -16)) * env
    return normalize_peak(np.stack([left, right], axis=-1), 0.72)


def sfx_foam_pneumatic_disperse(rng: np.random.Generator) -> np.ndarray:
    """
    `foam_disperse_peak` (f=1465): Airy pneumatic EVA trauma-foam cushion whoosh.
    Expands symmetrically from center outward across stereo L/R as the red impact cone
    disperses safely into a wide cyan wave across the chest.
    - Sub (44-76 Hz): Cushioned hydraulic pressure release
    - Mid (260 Hz - 1.7 kHz): Warm open-cell foam compression exhale
    - High (4 - 10.8 kHz): Silky airy pneumatic micro-cell hiss
    """
    dur_s = 1.65
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s

    bell = (np.sin(math.pi * np.clip(u, 0.0, 1.0)) ** 1.25).astype(np.float32)

    # Sub cushioned exhale (68 -> 44 Hz)
    f_sub = 68.0 - 24.0 * u
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32) * bell
    sub = bp_filter(sub, 40.0, 82.0, order=2)

    # Mid sweeping foam dispersion wave (L/R slightly staggered for expanding width)
    mid_l = bp_filter(pink_noise(rng, n), 240.0, 1650.0, order=2) * bell
    mid_r = bp_filter(pink_noise(rng, n), 260.0, 1720.0, order=2) * bell

    # High airy pneumatic micro-cell cushion hiss (4 - 10.8 kHz)
    air_l = bp_filter(rng.standard_normal(n).astype(np.float32), 4100.0, 10800.0, order=2) * (bell ** 1.3)
    air_r = bp_filter(rng.standard_normal(n).astype(np.float32), 4300.0, 10800.0, order=2) * (bell ** 1.3)

    # Subtle gentle cyan relief shimmer harmonic
    relief = (
        0.16 * np.sin(2.0 * math.pi * 520.0 * t)
        + 0.10 * np.sin(2.0 * math.pi * 780.0 * t + 0.6)
    ).astype(np.float32) * (bell ** 1.5)

    left = 0.44 * sub + 0.50 * mid_l + 0.34 * air_l + relief
    right = 0.44 * sub + 0.50 * mid_r + 0.34 * air_r + np.roll(relief, 24)
    return normalize_peak(np.stack([left, right], axis=-1), 0.80)


# ==============================================================================
# 5. BEAT 5 — CERAMIC LIFT, MUTED 9MM CATCH & RAZOR CHEF KNIFE THREAD-SLICE
# ==============================================================================

def sfx_ceramic_plate_lift(rng: np.random.Generator) -> np.ndarray:
    """
    `ceramic_lift_start` (f=1615..1660, 0.75 s): Precision mechanical slide-up whoosh
    as the Boron-Carbide plate lifts upward out of frame to expose bare soft Kevlar.
    """
    dur_s = 0.78
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s

    # Initial latch click + smooth rising mechanical glide
    f_sub = 50.0 + 26.0 * u
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32) * env_asr(n, 0.04, 0.14)
    sub = bp_filter(sub, 40.0, 84.0, order=2)

    f_glide = 310.0 + 540.0 * (u ** 0.85)
    ph = 2.0 * math.pi * np.cumsum(f_glide) / SR
    mid = (
        0.40 * np.sin(ph)
        + 0.60 * bp_filter(pink_noise(rng, n), 340.0, 1850.0, order=2)
    ).astype(np.float32) * env_asr(n, 0.05, 0.14)

    hi = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 10200.0, order=3) * env_asr(n, 0.04, 0.12)

    st = pan_sweep_stereo(0.42 * sub + 0.52 * mid + 0.28 * hi, -0.18 + 0.36 * u)

    # Crisp mechanical release clack right at t=0.000s
    cn = int(round(0.045 * SR))
    clack = bp_filter(rng.standard_normal(cn).astype(np.float32), 1800.0, 8800.0, order=3) * env_ad(cn, 0.0008, 0.016, 2.2)
    add_stereo(st, pan_stereo(clack, -0.15), 0.0, gain=0.62)
    return normalize_peak(st, 0.82)


def sfx_pistol_9mm_hit_hybrid(
    rng: np.random.Generator,
    sample_c: np.ndarray | None,
) -> np.ndarray:
    """
    `pistol_9mm_hit` (f=1685): Tight muted 9mm pistol thump (`pd_gunshot_c.wav` low-passed)
    + snappy woven Kevlar nylon catch!
    """
    dur_s = 0.68
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    st = np.zeros((n, CHANNELS), dtype=np.float32)

    # 1. Real `pd_gunshot_c.wav` low-passed for tight muted subsonic/pistol impact character
    if sample_c is not None:
        c_lp = lp_filter(sample_c, 1380.0, order=3)
        cn = min(len(c_lp), int(round(0.36 * SR)))
        c_shaped = c_lp[:cn] * env_ad(cn, 0.001, 0.12, 1.85)[:, None]
        add_stereo(st, c_shaped, 0.0, gain=0.88)

    # 2. Sub compact 9mm thump (78 -> 50 Hz)
    f_sub = 50.0 + 30.0 * np.exp(-t / 0.028)
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32) * env_ad(n, 0.0015, 0.11, 1.8)
    sub = bp_filter(sub, 40.0, 84.0, order=2)
    add_stereo(st, pan_stereo(sub, 0.06), 0.0, gain=0.78)

    # 3. Snappy soft-Kevlar nylon catch & taut rebound (+18 ms after impact)
    catch_n = int(round(0.28 * SR))
    tc = np.arange(catch_n, dtype=np.float64) / SR
    catch_mid = (
        0.58 * bp_filter(pink_noise(rng, catch_n), 320.0, 1780.0, order=3)
        + 0.42 * np.sin(2.0 * math.pi * (290.0 + 95.0 * np.exp(-tc / 0.04)) * tc)
    ).astype(np.float32) * env_ad(catch_n, 0.003, 0.085, 1.8)
    catch_hi = bp_filter(rng.standard_normal(catch_n).astype(np.float32), 4200.0, 9800.0, order=3) * env_ad(catch_n, 0.002, 0.048, 2.0)
    add_stereo(st, pan_stereo(0.58 * catch_mid + 0.36 * catch_hi, 0.10), 0.018, gain=0.68)

    return normalize_peak(soft_clip(st, drive=1.18), 0.90)


def sfx_knife_shing_and_thread_slice(rng: np.random.Generator) -> np.ndarray:
    """
    `knife_part_threads` (f=1855) -> `knife_pierce_peak` (f=1975):
    - Razor metallic *SHING!* (high-Q gleaming chef-knife steel harmonics 4.2 - 11.8 kHz)
      starting right at `knife_part_threads` (with a 110 ms gleaming draw lead-in)
    - Sinister crisp thread-parting slice as the <20 deg tip wedges effortlessly between
      individual golden Kevlar yarns and glides 65 mm through!
    """
    lead_s = 0.11
    slice_dur_s = (ev_time("knife_pierce_peak") - ev_time("knife_part_threads")) + 0.38  # ~2.38 s
    total_s = lead_s + slice_dur_s
    n = int(round(total_s * SR))
    st = np.zeros((n, CHANNELS), dtype=np.float32)

    # 1. Razor metallic *SHING* peaking cleanly at `knife_part_threads` (t = lead_s)
    shing_n = int(round(0.95 * SR))
    ts = np.arange(shing_n, dtype=np.float64) / SR
    # Gleaming chef-knife steel modes (inharmonic high-Q blade ring)
    blade = np.zeros(shing_n, dtype=np.float64)
    for freq_hz, amp, tau in [
        (1680.0, 0.24, 0.24),
        (2940.0, 0.30, 0.22),
        (4680.0, 0.42, 0.20),
        (6920.0, 0.36, 0.16),
        (9340.0, 0.26, 0.12),
        (11420.0, 0.16, 0.09),
    ]:
        # Tiny downward glide on blade resonance for cold cinema steel realism
        f_sweep = freq_hz * (1.03 - 0.03 * np.tanh(ts / 0.15))
        blade += amp * np.sin(2.0 * math.pi * np.cumsum(f_sweep) / SR) * np.exp(-ts / tau)

    steel_air = bp_filter(rng.standard_normal(shing_n).astype(np.float32), 4800.0, 11800.0, order=3)
    shing_env = env_ad(shing_n, lead_s, 0.36, 1.45)
    shing_mono = (0.68 * blade.astype(np.float32) + 0.38 * steel_air) * shing_env
    shing_st = pan_sweep_stereo(shing_mono, np.linspace(-0.42, 0.24, shing_n, dtype=np.float32))
    add_stereo(st, shing_st, 0.0, gain=0.86)

    # 2. Sinister crisp thread-parting slice (t = lead_s .. total_s)
    n_sl = n - int(round(lead_s * SR))
    tsl = np.arange(n_sl, dtype=np.float64) / SR
    usl = tsl / max(1e-4, slice_dur_s)

    # Ominous low sub-tension swell peaking right at `knife_pierce_peak`
    pierce_u = (ev_time("knife_pierce_peak") - ev_time("knife_part_threads")) / max(1e-4, slice_dur_s)
    sub_env = np.exp(-((usl - pierce_u) / 0.32) ** 2).astype(np.float32)
    sub = np.sin(2.0 * math.pi * (56.0 - 12.0 * usl) * tsl).astype(np.float32) * sub_env
    sub = bp_filter(sub, 38.0, 78.0, order=2)

    # Silky-sinister steel gliding against taut aramid filaments (Mid + High)
    glide_env = env_asr(n_sl, 0.06, 0.24) * (0.45 + 0.55 * np.sin(math.pi * np.clip(usl, 0.0, 1.0))).astype(np.float32)
    mid_scrape_l = bp_filter(pink_noise(rng, n_sl), 480.0, 1950.0, order=3) * glide_env
    mid_scrape_r = bp_filter(pink_noise(rng, n_sl), 520.0, 1980.0, order=3) * glide_env
    hi_slice_l = bp_filter(rng.standard_normal(n_sl).astype(np.float32), 5200.0, 11800.0, order=3) * glide_env
    hi_slice_r = bp_filter(rng.standard_normal(n_sl).astype(np.float32), 5500.0, 11800.0, order=3) * glide_env

    # Individual yarn-parting micro-snicks alternating L/R as the edge wedges yarns aside
    yarns_st = np.zeros((n_sl, CHANNELS), dtype=np.float32)
    for k in range(18):
        tk = 0.03 + (slice_dur_s - 0.32) * (k / 17.0) + float(rng.uniform(-0.025, 0.025))
        tk = max(0.0, tk)
        ylen = int(round(rng.uniform(0.020, 0.042) * SR))
        yw = rng.standard_normal(ylen).astype(np.float32)
        y_sig = (
            0.52 * bp_filter(yw, 900.0, 2100.0, order=3)
            + 0.64 * bp_filter(yw, 5400.0, 11600.0, order=3)
        ) * env_ad(ylen, 0.0008, 0.014, 2.2)
        side = -1.0 if (k % 2 == 0) else 1.0
        pan = side * float(rng.uniform(0.28, 0.72))
        add_stereo(yarns_st, pan_stereo(y_sig, pan), tk, gain=0.44)

    slice_st = np.stack([
        0.46 * sub + 0.42 * mid_scrape_l + 0.42 * hi_slice_l,
        0.46 * sub + 0.42 * mid_scrape_r + 0.42 * hi_slice_r,
    ], axis=-1).astype(np.float32) + yarns_st

    add_stereo(st, slice_st, lead_s, gain=0.84)
    return normalize_peak(soft_clip(st, drive=1.12), 0.90)


# ==============================================================================
# 6. BEAT 6 — 1.0x SPEED-RAMP SNAP, VEST THUD, SLUG PLUCK, FLICK & LOOP WHIP
# ==============================================================================

def sfx_payoff_speedramp_and_vest_thud(rng: np.random.Generator) -> np.ndarray:
    """
    `payoff_cut` (f=2041) & `defender_recoil_peak` (f=2060):
    - 140 ms reverse-suction speed-ramp snap accelerating HARD onto `payoff_cut` (1.0x real-speed!)
    - Heavy muffled tactical vest thud at `f=2041` (`Sub 48-78 Hz` + `Mid 180-720 Hz` heavy rig punch)
    - Subtle tactical gear rustle + desert boot gravel crunch at `defender_recoil_peak` (+0.317 s)
    """
    lead_s = 0.14
    post_s = 0.72
    total_s = lead_s + post_s
    n = int(round(total_s * SR))
    st = np.zeros((n, CHANNELS), dtype=np.float32)

    # 1. Reverse-suction speed-ramp snap into f=2041
    n_pre = int(round(lead_s * SR))
    tp = np.arange(n_pre, dtype=np.float64) / SR
    up = tp / lead_s
    f_ramp = 180.0 + 1850.0 * (up ** 2.3)
    ramp_tone = np.sin(2.0 * math.pi * np.cumsum(f_ramp) / SR).astype(np.float32)
    ramp_air = bp_filter(rng.standard_normal(n_pre).astype(np.float32), 600.0, 9500.0, order=2)
    ramp_env = (up ** 2.6).astype(np.float32)
    st[:n_pre] += pan_stereo((0.46 * ramp_tone + 0.58 * ramp_air) * ramp_env, 0.0) * 0.78

    # 2. Real-speed muffled chest vest thud right at f=2041 (t = lead_s)
    n_thud = int(round(0.45 * SR))
    tt = np.arange(n_thud, dtype=np.float64) / SR
    f_sub = 44.0 + 36.0 * np.exp(-tt / 0.030)
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32) * env_ad(n_thud, 0.002, 0.13, 1.7)
    sub = bp_filter(soft_clip(sub * 1.35, drive=1.3), 38.0, 84.0, order=2)
    mid = bp_filter(pink_noise(rng, n_thud), 170.0, 680.0, order=3) * env_ad(n_thud, 0.002, 0.085, 1.9)
    hi = bp_filter(rng.standard_normal(n_thud).astype(np.float32), 3800.0, 7600.0, order=2) * env_ad(n_thud, 0.001, 0.028, 2.2)
    add_stereo(st, pan_stereo(0.78 * sub + 0.54 * mid + 0.22 * hi, 0.12), lead_s, gain=0.94)

    # 3. Defender half-step gravel boot stagger & tactical rig rattle at `defender_recoil_peak` (+0.317 s)
    recoil_off = ev_time("defender_recoil_peak") - ev_time("payoff_cut")
    n_step = int(round(0.24 * SR))
    gravel_mid = bp_filter(pink_noise(rng, n_step), 260.0, 1450.0, order=2) * env_ad(n_step, 0.015, 0.095, 1.6)
    gravel_hi = bp_filter(rng.standard_normal(n_step).astype(np.float32), 4200.0, 9600.0, order=3) * env_ad(n_step, 0.012, 0.075, 1.8)
    add_stereo(st, pan_stereo(0.48 * gravel_mid + 0.34 * gravel_hi, 0.20), lead_s + recoil_off, gain=0.38)

    return normalize_peak(soft_clip(st, drive=1.18), 0.92)


def sfx_slug_pluck_pop(rng: np.random.Generator) -> np.ndarray:
    """
    `slug_pluck` (f=2115): Tactile *pop* as the Defender's gloved fingers pluck the
    smoking flattened copper slug straight out of the torn Cordura vest.
    """
    dur_s = 0.28
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Tactile fabric-release *pop* (rising chirp 190 -> 640 Hz in 24 ms)
    f_pop = 190.0 + 450.0 * (1.0 - np.exp(-t / 0.014))
    pop_body = np.sin(2.0 * math.pi * np.cumsum(f_pop) / SR).astype(np.float32) * env_ad(n, 0.0015, 0.032, 2.2)

    sub = np.sin(2.0 * math.pi * 68.0 * t).astype(np.float32) * env_ad(n, 0.002, 0.035, 2.0)
    mid_cloth = bp_filter(pink_noise(rng, n), 360.0, 1750.0, order=3) * env_ad(n, 0.002, 0.042, 2.0)
    # Crisp nylon snag + subtle hot-copper micro-sizzle
    hi = bp_filter(rng.standard_normal(n).astype(np.float32), 4400.0, 10800.0, order=3) * env_ad(n, 0.001, 0.055, 1.8)

    mono = 0.34 * sub + 0.68 * pop_body + 0.42 * mid_cloth + 0.34 * hi
    return pan_stereo(normalize_peak(soft_clip(mono, drive=1.12), 0.86), 0.14)


def sfx_slug_flick_ping_whoosh(rng: np.random.Generator) -> np.ndarray:
    """
    `slug_flick` (f=2190): Playful flattened-copper *PING!* followed immediately by
    a crisp stereo arc whoosh panning `+0.16 -> -0.88` past camera-left (f=2190..2225).
    """
    dur_s = 0.56
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    st = np.zeros((n, CHANNELS), dtype=np.float32)

    # 1. Playful copper-coin *PING!* right at f=2190 (t=0.0s)
    ping = (
        0.54 * np.sin(2.0 * math.pi * 2680.0 * t) * np.exp(-t / 0.16)
        + 0.38 * np.sin(2.0 * math.pi * 4890.0 * t + 0.6) * np.exp(-t / 0.11)
        + 0.26 * np.sin(2.0 * math.pi * 7420.0 * t + 1.3) * np.exp(-t / 0.075)
        + 0.14 * np.sin(2.0 * math.pi * 10250.0 * t + 2.1) * np.exp(-t / 0.045)
    ).astype(np.float32) * env_ad(n, 0.0008, 0.24, 1.3)
    # Thumb-flick snap transient
    snap_n = int(round(0.030 * SR))
    snap = bp_filter(rng.standard_normal(snap_n).astype(np.float32), 800.0, 5200.0, order=3) * env_ad(snap_n, 0.0005, 0.008, 2.3)

    # Pan the spinning copper ping dynamically as it flies past camera-left!
    u = t / dur_s
    pan_arc = 0.16 - 1.04 * (u ** 0.85)
    st += pan_sweep_stereo(ping, pan_arc) * 0.82
    add_stereo(st, pan_stereo(snap, 0.16), 0.0, gain=0.52)

    # 2. Fast zip-whoosh passing camera-left (+0.04s .. +0.44s)
    zip_w = sfx_whoosh(
        rng,
        dur_s=0.40,
        pan_from=0.18,
        pan_to=-0.92,
        lo_hz=320.0,
        hi_hz=3800.0,
        sub_hz=68.0,
        apex_ratio=0.58,
    )
    add_stereo(st, zip_w, 0.04, gain=0.68)

    return normalize_peak(st, 0.88)


def sfx_loop_whip_pan(rng: np.random.Generator, dur_s: float) -> np.ndarray:
    """
    `loop_whip_start` (f=2226..2280, 0.90 s): Fast stereo camera whip-pan locking
    seamlessly back onto Frame-1 AK-47 muzzle!
    """
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / max(1e-4, dur_s)

    # Velocity curve matching smoothstep derivative: peaks hard at midpoint u=0.52
    vel = (np.sin(math.pi * np.clip(u, 0.0, 1.0)) ** 1.45).astype(np.float32)

    # Sub air-pressure sweep (48 -> 78 -> 52 Hz)
    f_sub = 48.0 + 30.0 * vel
    sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR).astype(np.float32) * (vel ** 1.2)
    sub = bp_filter(sub, 40.0, 86.0, order=2)

    # Mid Doppler whip rush
    mid_lo = bp_filter(pink_noise(rng, n), 220.0, 1150.0, order=2)
    mid_hi = bp_filter(pink_noise(rng, n), 700.0, 2600.0, order=2)
    mid = (0.55 * mid_lo + 0.65 * mid_hi * vel) * vel

    # High wind-tear air streak (4 - 11 kHz)
    hi = bp_filter(rng.standard_normal(n).astype(np.float32), 4000.0, 11200.0, order=2) * (vel ** 1.65)

    mono = (0.48 * sub + 0.56 * mid + 0.30 * hi) * env_asr(n, 0.04, 0.08)
    # Rapid right-to-left whip matching Defender (X=1.35) -> AK-47 Muzzle (X=-0.88)!
    pan_curve = 0.82 - 1.64 * (3.0 * u * u - 2.0 * u * u * u)
    return normalize_peak(pan_sweep_stereo(mono, pan_curve), 0.90)


def sfx_layers_explode_slide(rng: np.random.Generator) -> np.ndarray:
    """Beat 2 (`stage2_enter` -> `explode_peak`): Precision hydraulic/tactical 5-layer fan-out glide."""
    dur_s = 0.68
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    sub = np.sin(2.0 * math.pi * (46.0 + 28.0 * u) * t).astype(np.float32) * env_asr(n, 0.05, 0.16)
    sub = bp_filter(sub, 38.0, 86.0, order=2)
    f_sw = 260.0 + 480.0 * (u ** 0.85)
    mid = (0.38 * np.sin(2.0 * math.pi * np.cumsum(f_sw) / SR) + 0.62 * bp_filter(pink_noise(rng, n), 300.0, 1750.0, order=2)).astype(np.float32)
    mid *= env_asr(n, 0.06, 0.18)
    hi = bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 10200.0, order=2) * env_asr(n, 0.04, 0.14)
    return normalize_peak(pan_sweep_stereo(0.46 * sub + 0.50 * mid + 0.24 * hi, -0.45 + 0.90 * u), 0.78)


def sfx_layer_highlight_tick(rng: np.random.Generator, pitch_hz: float = 1320.0, pan: float = 0.0) -> np.ndarray:
    """Clean, subtle tactical HUD tick as each of the 5 exploded armor layers highlights in Beat 2."""
    dur_s = 0.12
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    tone = (
        0.60 * np.sin(2.0 * math.pi * pitch_hz * t) * np.exp(-t / 0.024)
        + 0.30 * np.sin(2.0 * math.pi * (pitch_hz * 1.5) * t) * np.exp(-t / 0.015)
        + 0.25 * bp_filter(rng.standard_normal(n).astype(np.float32), 4200.0, 9600.0, order=3) * env_ad(n, 0.0005, 0.010, 2.2)
    ).astype(np.float32)
    return pan_stereo(normalize_peak(tone, 0.72), pan)


def sfx_layers_snap_shut_clack(rng: np.random.Generator) -> np.ndarray:
    """Beat 2 (`layers_snap_shut`): Crisp heavy ballistic armor stack SHLACK-CLACK locking tight before impact!"""
    dur_s = 0.42
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    st = np.zeros((n, CHANNELS), dtype=np.float32)
    # 1. Fast inward pneumatic suction whoosh (0.00..0.14s)
    w_in = sfx_whoosh(rng, dur_s=0.16, pan_from=0.55, pan_to=0.0, lo_hz=260.0, hi_hz=2200.0, sub_hz=64.0, apex_ratio=0.75)
    add_stereo(st, w_in, 0.0, gain=0.62)
    # 2. Heavy precision ceramic-steel CLACK right at +0.14s!
    cn = int(round(0.24 * SR))
    tc = np.arange(cn, dtype=np.float64) / SR
    sub = np.sin(2.0 * math.pi * (78.0 * np.exp(-tc / 0.035) + 42.0) * tc).astype(np.float32) * env_ad(cn, 0.001, 0.095, 1.9)
    mid = (
        0.55 * bp_filter(pink_noise(rng, cn), 320.0, 1850.0, order=3) * env_ad(cn, 0.001, 0.042, 2.2)
        + 0.45 * np.sin(2.0 * math.pi * 1180.0 * tc) * np.exp(-tc / 0.018)
    ).astype(np.float32)
    hi = bp_filter(rng.standard_normal(cn).astype(np.float32), 4200.0, 11400.0, order=3) * env_ad(cn, 0.0006, 0.024, 2.4)
    add_stereo(st, pan_stereo(0.76 * sub + 0.62 * mid + 0.44 * hi, 0.0), 0.14, gain=0.96)
    return normalize_peak(soft_clip(st, drive=1.20), 0.92)


# ==============================================================================
# MASTER SFX STEM ASSEMBLY & VERIFICATION
# ==============================================================================

def build_sfx_array() -> np.ndarray:
    """Assemble the complete 39.000 s 48 kHz stereo SFX stem synced ±1 frame to `bpj_contract.EV` (V17.2)."""
    rng = np.random.default_rng(20261202)
    bus = np.zeros((TOTAL_SAMPLES, CHANNELS), dtype=np.float32)

    # Load staged CC0/PD acoustic samples (graceful if any is missing)
    gun_a = load_sample_stereo(PD_GUNSHOT_A, max_dur_s=0.60, fade_out_s=0.05)
    gun_b = load_sample_stereo(PD_GUNSHOT_B, max_dur_s=0.60, fade_out_s=0.05)
    gun_c = load_sample_stereo(PD_GUNSHOT_C, max_dur_s=0.60, fade_out_s=0.05)
    sub_braam = load_sample_stereo(CC0_SUB_BRAAM, max_dur_s=1.80, fade_out_s=0.14)

    # 0. Continuous subtle outdoor desert wind / studio room-tone bed (-36 dB)
    bus += synth_room_tone_bed(rng)

    # ── BEAT 1: AK-47 Blast, EPIC 3.3s Bullet Tracking Ride & Heart Peephole (f=1..330) ──
    add_stereo(bus, sfx_ak47_bolt_rack(rng), ev_time("bolt_rack"), gain=0.72)
    add_stereo(bus, sfx_ak47_fire_hybrid(rng, gun_a, gun_b), ev_time("ak47_fire"), gain=0.96)

    slowmo_dur = frame_time(C.SUBSHOTS["1B"][1]) - ev_time("bullet_exit_muzzle")
    add_stereo(bus, sfx_slowmo_bullet_whoosh(rng, slowmo_dur), ev_time("bullet_exit_muzzle"), gain=0.58)

    add_stereo(
        bus,
        sfx_whoosh(rng, dur_s=0.20, pan_from=-0.35, pan_to=0.30, apex_ratio=0.45),
        ev_time("defender_cut") - 0.09,
        gain=0.28,
    )
    add_stereo(
        bus,
        sfx_whoosh(rng, dur_s=0.22, pan_from=-0.25, pan_to=0.25, apex_ratio=0.45),
        ev_time("peephole_cut") - 0.10,
        gain=0.34,
    )

    add_stereo(bus, sfx_vest_surface_touch(rng), ev_time("vest_surface_touch"), gain=0.80)
    add_stereo(bus, sfx_peephole_open(rng), ev_time("peephole_open"), gain=0.58)
    add_stereo(
        bus,
        sfx_lub_dub_heartbeat(rng, dub_delay_s=0.187, base_hz=50.0, imax_weight=1.08, pan=0.06),
        ev_time("heart_lub_beat1"),
        gain=0.84,
    )

    # ── BEAT 2: 3D EXPLODED 5-LAYER SHOWCASE FIRST -> SNAP SHUT! (f=331..780) ──
    add_stereo(bus, sfx_layers_explode_slide(rng), ev_time("stage2_enter"), gain=0.62)
    for k_idx, (hl_key, hz, pan_v) in enumerate((
        ("hl_cordura", 1046.0, -0.32),
        ("hl_ceramic", 1175.0, -0.16),
        ("hl_kevlar",  1318.0,  0.00),
        ("hl_uhmwpe",  1397.0, +0.16),
        ("hl_foam",    1568.0, +0.32),
    )):
        if hl_key in C.EV:
            add_stereo(bus, sfx_layer_highlight_tick(rng, pitch_hz=hz, pan=pan_v), ev_time(hl_key), gain=0.36)
    add_stereo(bus, sfx_layers_snap_shut_clack(rng), ev_time("layers_snap_shut") - 0.14, gain=0.84)

    # ── BEAT 3: Supersonic Impact! Cordura Rip, Ceramic Shatter + Golden Kevlar Catcher's Mitt (f=781..1230) ──
    add_stereo(bus, sfx_cordura_rip(rng), ev_time("cordura_rip"), gain=0.78)
    add_stereo(bus, sfx_ceramic_contact_crack(rng), ev_time("ceramic_contact"), gain=0.70)
    add_stereo(
        bus,
        sfx_whoosh(rng, dur_s=0.16, pan_from=-0.30, pan_to=0.30, apex_ratio=0.45),
        ev_time("ceramic_shatter_cut") - 0.07,
        gain=0.32,
    )
    add_stereo(bus, sfx_ceramic_shatter_burst(rng), ev_time("ceramic_shatter"), gain=0.92)

    squish_start = ev_time("ceramic_shatter") + 0.55
    squish_dur = max(0.65, (ev_time("bullet_flatten_peak") - squish_start) + 0.35)
    add_stereo(bus, sfx_metallic_copper_squish(rng, squish_dur), squish_start, gain=0.72)

    add_stereo(
        bus,
        sfx_whoosh(rng, dur_s=0.20, pan_from=0.35, pan_to=-0.35, apex_ratio=0.45),
        ev_time("kevlar_cut") - 0.09,
        gain=0.34,
    )
    add_stereo(bus, sfx_kevlar_impact_and_shimmer(rng, sub_braam), ev_time("kevlar_impact"), gain=0.86)

    spin_dur = max(0.60, ev_time("spin_zero_stop") - ev_time("catcher_mitt_cut"))
    add_stereo(bus, sfx_spin_down_dead_stop(rng, spin_dur), ev_time("catcher_mitt_cut"), gain=0.76)

    # ── BEAT 4: 350 ms SILENCE CLIMAX -> IMAX SLEDGEHAMMER + LUB-DUB & TRAUMA FOAM (f=1231..1650) ──
    add_stereo(bus, sfx_imax_backface_sledgehammer(rng, sub_braam), ev_time("backface_punch"), gain=1.00)

    f_punch = C.EV["backface_punch"]
    dub_gap_s = frame_time(12)  # exact 12 frames = 0.200 s
    add_stereo(
        bus,
        sfx_lub_dub_heartbeat(rng, dub_delay_s=dub_gap_s, base_hz=50.0, imax_weight=1.22, pan=0.0),
        frame_time(f_punch + 1),
        gain=0.98,
    )
    add_stereo(
        bus,
        sfx_lub_dub_heartbeat(rng, dub_delay_s=dub_gap_s, base_hz=50.0, imax_weight=0.95, pan=0.02),
        frame_time(f_punch + 51),
        gain=0.58,
    )

    add_stereo(bus, sfx_bulge_rib_strain(rng), ev_time("bulge_peak_38mm") - 0.25, gain=0.58)
    add_stereo(
        bus,
        sfx_whoosh(rng, dur_s=0.22, pan_from=-0.30, pan_to=0.35, apex_ratio=0.45),
        ev_time("trauma_foam_cut") - 0.10,
        gain=0.36,
    )
    add_stereo(bus, sfx_foam_pneumatic_disperse(rng), ev_time("foam_disperse_peak") - 0.65, gain=0.74)

    # ── BEAT 5: Ceramic Plate Lift, Muted 9mm Catch & Razor Chef Knife Slice (f=1651..2088) ──
    add_stereo(
        bus,
        sfx_whoosh(rng, dur_s=0.20, pan_from=0.30, pan_to=-0.30, apex_ratio=0.45),
        ev_time("twist_cut") - 0.09,
        gain=0.32,
    )
    add_stereo(bus, sfx_ceramic_plate_lift(rng), ev_time("ceramic_lift_start"), gain=0.72)
    add_stereo(bus, sfx_pistol_9mm_hit_hybrid(rng, gun_c), ev_time("pistol_9mm_hit"), gain=0.86)
    add_stereo(
        bus,
        sfx_whoosh(rng, dur_s=0.20, pan_from=-0.32, pan_to=0.32, apex_ratio=0.45),
        ev_time("knife_cut") - 0.09,
        gain=0.36,
    )
    add_stereo(bus, sfx_knife_shing_and_thread_slice(rng), ev_time("knife_part_threads") - 0.11, gain=0.84)

    # ── BEAT 6: 1.0x Speed-Ramp Snap, Vest Thud, Slug Pluck, Flick & Loop Whip (f=2089..2340) ──
    add_stereo(bus, sfx_payoff_speedramp_and_vest_thud(rng), ev_time("payoff_cut") - 0.14, gain=0.92)
    add_stereo(bus, sfx_slug_pluck_pop(rng), ev_time("slug_pluck"), gain=0.74)
    add_stereo(bus, sfx_slug_flick_ping_whoosh(rng), ev_time("slug_flick"), gain=0.82)

    whip_dur = DURATION_S - ev_time("loop_whip_start")
    add_stereo(bus, sfx_loop_whip_pan(rng, whip_dur), ev_time("loop_whip_start"), gain=0.84)

    # Clean sub-sonic DC/rumble high-pass (26 Hz) + peak ceiling guard + 8 ms anti-click micro-fades
    bus = hp_filter(bus, 26.0, order=2)
    pk = float(np.max(np.abs(bus)))
    if pk > 0.89:
        bus *= 0.89 / pk

    micro = int(round(0.008 * SR))
    bus[:micro] *= np.linspace(0.0, 1.0, micro, dtype=np.float32)[:, None]
    bus[-micro:] *= np.linspace(1.0, 0.0, micro, dtype=np.float32)[:, None]
    return bus.astype(np.float32)


def verify_sfx_stem(path: Path) -> None:
    """Validate sample rate, channels, PCM_16 format, exact 38.000 s length, and headroom."""
    with wave.open(str(path), "rb") as wf:
        assert wf.getframerate() == SR, f"Expected {SR} Hz, got {wf.getframerate()}"
        assert wf.getnchannels() == CHANNELS, f"Expected {CHANNELS}ch, got {wf.getnchannels()}"
        assert wf.getsampwidth() == 2, f"Expected 16-bit PCM, got {wf.getsampwidth()} bytes"
        assert wf.getnframes() == TOTAL_SAMPLES, (
            f"Expected {TOTAL_SAMPLES} samples ({DURATION_S:.3f}s), got {wf.getnframes()}"
        )

    y, sr_read = read_wav_stereo(path)
    assert sr_read == SR and len(y) == TOTAL_SAMPLES
    assert np.isfinite(y).all(), "Non-finite samples detected in sfx_stem.wav"

    pk = float(np.max(np.abs(y)))
    rms = float(np.sqrt(np.mean(y.astype(np.float64) ** 2)))
    assert 0.015 < rms < 0.45 and pk <= 0.92, f"Unexpected SFX stem level: rms={rms:.4f}, peak={pk:.4f}"

    # Verify silent-climax IMAX punch window (f=1188..1204) is strongly present
    i_climax0 = int(round(ev_time("backface_punch") * SR))
    i_climax1 = int(round(ev_time("bgm_resume") * SR))
    climax_pk = float(np.max(np.abs(y[i_climax0:i_climax1])))
    assert climax_pk > 0.35, f"Climax backface_punch + LUB-DUB too quiet: peak={climax_pk:.4f}"

    print(
        f"[SFX] Verified {path.name}: {SR} Hz {CHANNELS}ch PCM_16, "
        f"{TOTAL_SAMPLES:,} samples ({DURATION_S:.3f}s), rms={rms:.4f}, "
        f"peak={pk:.4f}, climax_pk={climax_pk:.4f}"
    )


def build_sfx_stem() -> Path:
    """Build, write, and verify `audio/output/sfx_stem.wav`, returning its Path."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stem = build_sfx_array()
    write_wav_pcm16(SFX_STEM_PATH, stem, SR)
    verify_sfx_stem(SFX_STEM_PATH)
    return SFX_STEM_PATH


# Backwards-compatible alias
build_sfx = build_sfx_stem


if __name__ == "__main__":
    build_sfx_stem()
