"""
vo_dsp.py — Silence trim/compaction, FFmpeg vocal polish & `atempo`, and WAV/manifest writers
for `how-bulletproof-vest-works` ("How a Bulletproof Vest Works").
"""
from __future__ import annotations

import json
import math
import subprocess
import wave
from pathlib import Path
from typing import Any

import numpy as np

SR = 48000
CHANNELS = 2
MAX_ATEMPO = 1.03

# Studio Condenser + Dual-Stage Opto/FET broadcast mastering vocal chain:
# clean 82 Hz rumble cut, +2.4 dB close-mic warmth @ 112 Hz, -3.8 dB booth de-box @ 275 Hz,
# +3.6 dB broadcast presence @ 2.95 kHz, -3.4 dB de-ess @ 6.6 kHz, +3.2 dB silky air shelf @ 9.5 kHz,
# Opto body leveling (2.2:1), fast FET transient polish (4.0:1), and transparent 0.88 ceiling limiter.
VOCAL_POLISH_FILTER = (
    "highpass=f=85,"
    "equalizer=f=112:t=q:w=1.1:g=1.2,"
    "equalizer=f=275:t=q:w=1.3:g=-2.4,"
    "equalizer=f=2850:t=q:w=1.0:g=3.4,"
    "equalizer=f=4400:t=q:w=1.3:g=1.8,"
    "equalizer=f=6800:t=q:w=2.4:g=-3.0,"
    "treble=g=2.8:f=9500:t=q:w=0.8,"
    "acompressor=threshold=-20dB:ratio=2.2:attack=12:release=110:knee=5:makeup=2.2dB,"
    "acompressor=threshold=-12dB:ratio=4.0:attack=3:release=45:knee=3:makeup=1.2dB,"
    "alimiter=level=false:limit=0.88:attack=2:release=40:latency=true"
)


def pan_stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    pan = float(np.clip(pan, -1.0, 1.0))
    angle = (pan + 1.0) * (math.pi / 4.0)
    return np.stack([mono * math.cos(angle), mono * math.sin(angle)], axis=-1).astype(np.float32)


def add_stereo_event(bus: np.ndarray, event: np.ndarray, start_time: float, sample_rate: int = SR) -> None:
    if event.ndim == 1:
        event = pan_stereo(event, 0.0)
    idx = int(round(start_time * sample_rate))
    if idx < 0 or idx + len(event) > len(bus):
        raise RuntimeError(
            f"Refusing to hard-slice vocal event at {start_time:.3f}s "
            f"(samples {idx}..{idx + len(event)} outside 0..{len(bus)})"
        )
    bus[idx : idx + len(event)] += event


def trim_silence(mono: np.ndarray, thresh_db: float = -48.0, sample_rate: int = SR) -> tuple[np.ndarray, float]:
    """Trim leading/trailing Edge-TTS MP3 padding cleanly while preserving soft consonant onsets/tails."""
    if len(mono) == 0:
        return mono.astype(np.float32), 0.0
    thr = float(np.max(np.abs(mono)) + 1e-12) * (10.0 ** (thresh_db / 20.0))
    idx = np.where(np.abs(mono) > thr)[0]
    if len(idx) == 0:
        return mono.astype(np.float32), 0.0
    s0 = max(0, int(idx[0]) - int(0.015 * sample_rate))
    s1 = min(len(mono), int(idx[-1]) + int(0.028 * sample_rate))
    return mono[s0:s1].astype(np.float32), s0 / float(sample_rate)


def apply_cosine_fades(mono: np.ndarray, fade_s: float = 0.012, sample_rate: int = SR) -> np.ndarray:
    out = mono.astype(np.float32, copy=True)
    fn = min(int(round(fade_s * sample_rate)), len(out) // 4)
    if fn > 0:
        t = np.linspace(0.0, math.pi, fn, dtype=np.float32)
        ramp = 0.5 * (1.0 - np.cos(t))
        out[:fn] *= ramp
        out[-fn:] *= ramp[::-1]
    return out


def _ffmpeg_filter_mono_f32(mono: np.ndarray, af_chain: str, sample_rate: int = SR) -> np.ndarray:
    """Run an FFmpeg audio filter chain on mono float32 audio with zero quantization loss."""
    raw_in = np.ascontiguousarray(mono, dtype="<f4").tobytes()
    res = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-v", "error",
            "-f", "f32le", "-ar", str(sample_rate), "-ac", "1", "-i", "pipe:0",
            "-af", af_chain, "-ar", str(sample_rate), "-ac", "1", "-f", "f32le", "pipe:1",
        ],
        input=raw_in,
        capture_output=True,
        check=True,
    )
    out = np.frombuffer(res.stdout, dtype="<f4").copy()
    if len(out) == 0 or not np.isfinite(out).all():
        raise RuntimeError(f"FFmpeg filter produced invalid audio for chain: {af_chain}")
    return out.astype(np.float32)


def ffmpeg_atempo_48k(mono: np.ndarray, rate: float, sample_rate: int = SR) -> np.ndarray:
    """Apply minimal FFmpeg atempo strictly clamped <= MAX_ATEMPO (1.03x) to avoid phase smearing."""
    if abs(rate - 1.0) < 0.004:
        return mono.astype(np.float32)
    clamped = float(np.clip(rate, 0.90, MAX_ATEMPO))
    return _ffmpeg_filter_mono_f32(mono, f"atempo={clamped:.5f}", sample_rate=sample_rate)


def ffmpeg_broadcast_vocal_polish(mono: np.ndarray, sample_rate: int = SR) -> np.ndarray:
    """Apply Neumann U87 + Dual-Stage Opto/FET broadcast mastering chain & clean 0.22 RMS calibration (zero tanh mud)."""
    y = _ffmpeg_filter_mono_f32(mono, VOCAL_POLISH_FILTER, sample_rate=sample_rate)
    y = (y - float(np.mean(y, dtype=np.float64))).astype(np.float32)
    rms = float(np.sqrt(np.mean(y.astype(np.float64) ** 2) + 1e-12))
    y = (y * (0.22 / max(1e-5, rms))).astype(np.float32)
    peak = float(np.max(np.abs(y)))
    if peak > 0.90:
        y = _ffmpeg_filter_mono_f32(
            y, "alimiter=level=false:limit=0.89:attack=2:release=35:latency=true", sample_rate=sample_rate
        )
        peak = float(np.max(np.abs(y)))
        if peak > 0.90:
            y = (y * (0.90 / peak)).astype(np.float32)
    return y


def compact_internal_pauses(
    mono: np.ndarray,
    wb: list[tuple[str, float, float]],
    lead_s: float,
    max_pause_s: float = 0.085,
    thresh_db: float = -42.0,
    sample_rate: int = SR,
) -> tuple[np.ndarray, list[tuple[str, float, float]]]:
    """
    Gently compact excessive internal neural comma pauses (> max_pause_s) using equal-power
    cosine crossfades while keeping voiced syllables 100% untouched and shifting WordBoundary
    offsets identically.
    """
    if len(mono) == 0:
        return mono, wb
    thr = float(np.max(np.abs(mono)) + 1e-12) * (10.0 ** (thresh_db / 20.0))
    win = max(1, int(0.010 * sample_rate))
    env = np.convolve(np.abs(mono), np.ones(win, dtype=np.float32) / win, mode="same")
    silent = env < thr
    keep_run = int(round(max_pause_s * sample_rate))
    fade = min(int(round(0.008 * sample_rate)), max(1, keep_run // 3))

    padded = np.concatenate(([False], silent, [False]))
    diffs = np.diff(padded.astype(np.int8))
    starts = np.where(diffs == 1)[0]
    ends = np.where(diffs == -1)[0]

    cuts: list[tuple[int, int]] = []
    for s, e in zip(starts, ends):
        if s <= fade or e >= len(mono) - fade:
            continue
        if (e - s) > keep_run:
            c0 = int(s + keep_run // 2)
            c1 = int(e - (keep_run - keep_run // 2))
            if c1 > c0:
                cuts.append((c0, c1))
    if not cuts:
        return mono, wb

    parts: list[np.ndarray] = []
    shift_pts: list[tuple[float, float]] = []
    removed_s = 0.0
    cur = 0
    for c0, c1 in cuts:
        seg = mono[cur:c0].copy()
        if fade > 0 and len(seg) >= fade and (len(mono) - c1) >= fade:
            t = np.linspace(0.0, math.pi / 2.0, fade, dtype=np.float32)
            seg[-fade:] = mono[c0 - fade : c0] * np.cos(t) + mono[c1 : c1 + fade] * np.sin(t)
            parts.append(seg)
            used_end = c1 + fade
        else:
            parts.append(seg)
            used_end = c1
        removed_s += (used_end - c0) / float(sample_rate)
        shift_pts.append((c0 / float(sample_rate), removed_s))
        cur = used_end
    parts.append(mono[cur:])
    out = np.concatenate(parts).astype(np.float32)

    def _map_trim_t(t_trim: float) -> float:
        sh = 0.0
        for pt_t, cum_rem in shift_pts:
            if t_trim >= pt_t:
                sh = cum_rem
            else:
                break
        return max(0.0, t_trim - sh)

    new_wb: list[tuple[str, float, float]] = []
    for tok, off_s, dur_s in wb:
        t0_tr = max(0.0, off_s - lead_s)
        t1_tr = max(t0_tr + 0.010, (off_s + dur_s) - lead_s)
        m0 = _map_trim_t(t0_tr) + lead_s
        m1 = max(m0 + 0.010, _map_trim_t(t1_tr) + lead_s)
        new_wb.append((tok, m0, m1 - m0))
    return out, new_wb


def write_pcm16_wav(path: Path, stereo: np.ndarray, sample_rate: int = SR) -> None:
    """Write standard 16-bit PCM stereo WAV using stdlib `wave`."""
    clipped = np.clip(stereo, -1.0, 1.0)
    pcm16 = np.round(clipped * 32767.0).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())


def write_voice_outputs(
    voice_stem_path: Path,
    manifest_path: Path,
    stem_audio: np.ndarray,
    lines: list[dict[str, Any]],
    *,
    episode: str,
    title: str,
    audio_version: str,
    duration_s: float,
    voice: str,
    pitch: str,
    sample_rate: int = SR,
    fps: int = 60,
) -> dict[str, Any]:
    """Verify exact stereo sample count, write PCM16 WAV + manifest JSON, and return manifest."""
    total_samples = int(round(duration_s * sample_rate))
    if stem_audio.shape != (total_samples, CHANNELS):
        raise RuntimeError(f"Unexpected voice stem shape {stem_audio.shape} != {(total_samples, CHANNELS)}")

    write_pcm16_wav(voice_stem_path, stem_audio, sample_rate=sample_rate)

    with wave.open(str(voice_stem_path), "rb") as wf:
        if wf.getframerate() != sample_rate:
            raise RuntimeError(f"Bad sample rate: {wf.getframerate()} != {sample_rate}")
        if wf.getnchannels() != CHANNELS:
            raise RuntimeError(f"Bad channel count: {wf.getnchannels()} != {CHANNELS}")
        if wf.getnframes() != total_samples:
            raise RuntimeError(f"Bad frame count: {wf.getnframes()} != {total_samples}")

    manifest: dict[str, Any] = {
        "episode": episode,
        "title": title,
        "audioVersion": audio_version,
        "duration_s": duration_s,
        "voice": voice,
        "pitch": pitch,
        "sampleRate": sample_rate,
        "fps": fps,
        "totalSamples": total_samples,
        "truncatedWords": 0,
        "lines": lines,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest
