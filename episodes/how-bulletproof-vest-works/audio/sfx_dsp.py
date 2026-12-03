"""
sfx_dsp.py — Core DSP, WAV Sample Loader, Filters, Envelopes, Panners,
Soft Saturation, PCM_16 Writer & Studio Room Tone for `how-bulletproof-vest-works`.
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
for _p in (str(AUDIO_DIR), str(SRC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from vest_contract import DURATION_S, FPS  # noqa: E402

SR: int = 48000
CHANNELS: int = 2
TOTAL_SAMPLES: int = int(round(float(DURATION_S) * SR))

SAMPLES_DIR = AUDIO_DIR / "samples"
OUTPUT_DIR = AUDIO_DIR / "output"
SFX_STEM_PATH = OUTPUT_DIR / "sfx_stem.wav"

_RNG_SEED = 20261203


def frame_s(frame: float) -> float:
    """Convert 1-indexed timeline frame number to exact seconds matching `ev_s()`."""
    return (float(frame) - 1.0) / float(FPS)


def safe_pow(arr: np.ndarray, exp: float) -> np.ndarray:
    """Apply fractional power safely without negative-base RuntimeWarnings."""
    return np.power(np.maximum(0.0, arr), exp)


def pan_stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """Constant-power stereo panner (-1.0 left .. +1.0 right)."""
    p = float(np.clip(pan, -1.0, 1.0))
    angle = (p + 1.0) * (math.pi * 0.25)
    left = mono * math.cos(angle)
    right = mono * math.sin(angle)
    return np.stack([left, right], axis=-1).astype(np.float32)


def pan_dynamic(mono: np.ndarray, pan_curve: np.ndarray) -> np.ndarray:
    """Time-varying constant-power stereo panner."""
    p = np.clip(pan_curve, -1.0, 1.0).astype(np.float64)
    angle = (p + 1.0) * (math.pi * 0.25)
    left = mono * np.cos(angle)
    right = mono * np.sin(angle)
    return np.stack([left, right], axis=-1).astype(np.float32)


def stereo_widen(stereo: np.ndarray, width: float = 1.45, haas_ms: float = 0.0) -> np.ndarray:
    """Mid/Side stereo widener with optional subtle Haas micro-delay on Side/Right."""
    st = stereo.astype(np.float64, copy=True)
    if haas_ms > 0.0:
        d = max(1, int(round(haas_ms * 0.001 * SR)))
        if d < len(st):
            delayed_r = np.zeros_like(st[:, 1])
            delayed_r[d:] = st[:-d, 1]
            st[:, 1] = 0.65 * st[:, 1] + 0.35 * delayed_r
    mid = 0.5 * (st[:, 0] + st[:, 1])
    side = 0.5 * (st[:, 0] - st[:, 1]) * float(width)
    return np.stack([mid + side, mid - side], axis=-1).astype(np.float32)


def butter_sos(
    audio: np.ndarray,
    btype: str,
    cutoff: float | tuple[float, float],
    order: int = 2,
) -> np.ndarray:
    """Apply numerically stable Butterworth SOS filter along axis=0."""
    nyq = 0.5 * SR
    if isinstance(cutoff, tuple):
        lo = float(np.clip(cutoff[0] / nyq, 1e-4, 0.990))
        hi = float(np.clip(cutoff[1] / nyq, lo + 1e-4, 0.995))
        wn: float | list[float] = [lo, hi]
    else:
        wn = float(np.clip(cutoff / nyq, 1e-4, 0.995))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, audio, axis=0).astype(np.float32)


def add_event(bus: np.ndarray, event: np.ndarray, start_s: float, gain: float = 1.0) -> None:
    """Mix mono or stereo event into the stereo bus at exact start_s (seconds)."""
    if event.size == 0 or gain == 0.0:
        return
    if event.ndim == 1:
        ev = pan_stereo(event, 0.0)
    else:
        ev = event.astype(np.float32, copy=False)
    idx = int(round(start_s * SR))
    if idx >= len(bus) or idx + len(ev) <= 0:
        return
    src0 = max(0, -idx)
    dst0 = max(0, idx)
    n = min(len(ev) - src0, len(bus) - dst0)
    if n > 0:
        bus[dst0 : dst0 + n] += (ev[src0 : src0 + n] * float(gain)).astype(np.float32)


def make_env(n: int, attack_s: float, release_s: float, curve: float = 1.0) -> np.ndarray:
    """Smooth attack/release envelope clamped >= 0."""
    env = np.ones(n, dtype=np.float64)
    na = min(n, max(1, int(round(attack_s * SR))))
    nr = min(n, max(1, int(round(release_s * SR))))
    if na > 1:
        ramp_a = np.linspace(0.0, 1.0, na, dtype=np.float64)
        env[:na] *= safe_pow(ramp_a, curve)
    if nr > 1:
        ramp_r = np.linspace(1.0, 0.0, nr, dtype=np.float64)
        env[-nr:] *= safe_pow(ramp_r, curve)
    return np.maximum(0.0, env)


def swept_sine(f0: float, f1: float, dur_s: float, curve: float = 1.0) -> np.ndarray:
    """Phase-continuous exponential/curved frequency sweep."""
    n = max(2, int(round(dur_s * SR)))
    u = np.linspace(0.0, 1.0, n, dtype=np.float64)
    shaped = safe_pow(u, curve)
    freq = f0 + (f1 - f0) * shaped
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    return np.sin(phase)


def soft_sat(x: np.ndarray, drive: float = 1.4) -> np.ndarray:
    """Warm analog soft saturation."""
    return (np.tanh(x * drive) / math.tanh(drive)).astype(np.float32)


def _fallback_sample_wav(name: str) -> np.ndarray:
    """Graceful deterministic procedural fallback if a staged sample WAV is missing."""
    rng = np.random.default_rng(abs(hash(name)) % (2**31 - 1))
    if "braam" in name.lower():
        dur = 1.50
        n = int(round(dur * SR))
        t = np.arange(n, dtype=np.float64) / SR
        sub = swept_sine(68.0, 36.0, dur, curve=0.55) * np.exp(-t / 0.85) * 0.72
        brass = (
            0.35 * np.tanh(2.4 * swept_sine(110.0, 55.0, dur, curve=0.6))
            + 0.22 * butter_sos(rng.standard_normal(n), "band", (65.0, 420.0), order=3)
        ) * np.exp(-t / 0.70)
        mono = soft_sat((sub + brass) * make_env(n, 0.008, 0.28), drive=1.6)
        return pan_stereo(mono, pan=0.0)

    dur = 0.58
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    sub = swept_sine(130.0, 46.0, dur, curve=0.32) * np.exp(-t / 0.075) * 0.75
    mid = butter_sos(rng.standard_normal(n), "band", (220.0, 2600.0), order=3) * np.exp(-t / 0.055) * 0.85
    hi = butter_sos(rng.standard_normal(n), "band", (3800.0, 12000.0), order=3) * np.exp(-t / 0.014) * 0.80
    mono = soft_sat((sub + mid + hi) * make_env(n, 0.0004, 0.12), drive=1.8)
    return pan_stereo(mono, pan=0.0)


def load_sample_wav(name: str, align_transient: bool = False) -> np.ndarray:
    """
    Load a real CC0/PD WAV from `AUDIO_DIR / "samples" / name`, converting to
    `48000 Hz` float32 stereo `(N, 2)`, with graceful procedural fallback if missing.
    """
    path = SAMPLES_DIR / name
    if not path.is_file():
        return _fallback_sample_wav(name)

    try:
        if sf is not None:
            data, file_sr = sf.read(str(path), dtype="float32", always_2d=True)
        else:
            with wave.open(str(path), "rb") as wf:
                file_sr = wf.getframerate()
                nch = wf.getnchannels()
                sw = wf.getsampwidth()
                nframes = wf.getnframes()
                raw = wf.readframes(nframes)
            if sw == 2:
                arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
            elif sw == 4:
                arr = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
            else:
                arr = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
            data = arr.reshape(-1, nch)
    except Exception:
        return _fallback_sample_wav(name)

    if data.size == 0:
        return _fallback_sample_wav(name)

    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    elif data.shape[1] > 2:
        data = data[:, :2]

    if int(file_sr) != SR:
        gcd = math.gcd(int(SR), int(file_sr))
        up = int(SR) // gcd
        down = int(file_sr) // gcd
        data = signal.resample_poly(data, up, down, axis=0).astype(np.float32)

    if align_transient and len(data) > 64:
        mono = np.max(np.abs(data), axis=1)
        pk = float(np.max(mono))
        if pk > 1e-5:
            onset_candidates = np.flatnonzero(mono >= 0.12 * pk)
            if onset_candidates.size > 0:
                trim0 = max(0, int(onset_candidates[0]) - int(round(0.0008 * SR)))
                if 0 < trim0 < len(data) - 64:
                    data = data[trim0:].copy()
                    fade_n = min(24, len(data))
                    data[:fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]

    return data.astype(np.float32, copy=False)


def write_wav_pcm16(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    """Write `(N, 2)` float32 array to 48 kHz Stereo PCM_16 WAV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(stereo, -1.0, 1.0).astype(np.float32)
    if sf is not None:
        sf.write(str(path), clipped, sr, subtype="PCM_16")
        return
    pcm = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def synth_studio_room_tone(rng: np.random.Generator) -> np.ndarray:
    """Clean, bright modern soundstage air bed (~-39 dB RMS, zero harsh hiss)."""
    n = TOTAL_SAMPLES
    left = rng.standard_normal(n).astype(np.float64)
    right = rng.standard_normal(n).astype(np.float64)
    common = rng.standard_normal(n).astype(np.float64)

    st = np.stack([0.65 * common + 0.35 * left, 0.65 * common + 0.35 * right], axis=-1)
    st = butter_sos(st, "band", (55.0, 1100.0), order=2)
    st_lo = butter_sos(st, "low", 260.0, order=2)
    bed = 0.72 * st_lo + 0.28 * st

    t = np.arange(n, dtype=np.float64) / SR
    drift = 0.90 + 0.10 * np.sin(2.0 * math.pi * 0.12 * t)
    bed *= drift[:, None]

    rms = float(np.sqrt(np.mean(bed.astype(np.float64) ** 2)))
    target_rms = 10.0 ** (-39.0 / 20.0)
    if rms > 1e-9:
        bed = bed * (target_rms / rms)
    return bed.astype(np.float32)
