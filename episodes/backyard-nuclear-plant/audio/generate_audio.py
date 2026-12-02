"""
Master Audio Mixer & Two-Pass FFmpeg Loudnorm Engine for Episode:
"How a Hole in Your Yard Becomes a Nuclear Power Plant" (15.0 s @ 60 fps = 900 frames).

Features:
  - `--rebuild-all`: Regenerates all modular audio & subtitle artifacts in order:
      1. `gen_voice.build_voice()`
      2. `gen_subtitles.build_subtitles()`
      3. `gen_sfx.build_sfx()`
      4. `gen_bgm.build_bgm()`
  - Mixes 48 kHz stereo stems (`voice_stem.wav`, `sfx_stem.wav`, `bgm_stem.wav`, exact 15.0 s =
    720,000 samples) with:
      * Dynamic `-3.0 dB` vocal-pocket EQ dip (`250-3500 Hz`) on BGM during speech
      * Smooth `-9.5 dB` sidechain ducking on BGM whenever voice is active
      * Transient-guarded SFX bus protecting key `nuclear_contract.EV` impacts
      * `28 Hz` high-pass rumble safety filter
  - Masters `audio/output/master_audio.wav` (`48 kHz`, 16-bit PCM stereo, exact `720,000` samples)
    via two-pass `ffmpeg` `loudnorm` (with verified `ebur128=peak=true` audit) targeting:
      * Integrated loudness: `-14.0 +/- 0.15 LUFS`
      * True Peak: `<= -1.5 dBFS`

Usage:
  python3 episodes/backyard-nuclear-plant/audio/generate_audio.py --rebuild-all
  python3 episodes/backyard-nuclear-plant/audio/generate_audio.py
  python3 episodes/backyard-nuclear-plant/audio/generate_audio.py --verify-only
"""
from __future__ import annotations

import argparse
import importlib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy import signal

AUDIO_DIR = Path(__file__).resolve().parent
EPISODE_ROOT = AUDIO_DIR.parent
SRC_DIR = EPISODE_ROOT / "src"

for _p in (AUDIO_DIR, SRC_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import nuclear_contract as C  # noqa: E402

OUTPUT_DIR = AUDIO_DIR / "output"
VOICE_STEM_PATH = OUTPUT_DIR / "voice_stem.wav"
SFX_STEM_PATH = OUTPUT_DIR / "sfx_stem.wav"
BGM_STEM_PATH = OUTPUT_DIR / "bgm_stem.wav"
MANIFEST_PATH = OUTPUT_DIR / "voice_manifest.json"
MASTER_PATH = OUTPUT_DIR / "master_audio.wav"

SR: int = 48000
CHANNELS: int = 2
DURATION_S: float = float(C.DURATION_S)
TOTAL_SAMPLES: int = int(round(DURATION_S * SR))  # 720,000 samples @ 48 kHz

TARGET_LUFS: float = -14.0
LUFS_TOLERANCE: float = 0.15
LOUDNORM_TP_DBFS: float = -1.80
MAX_TRUE_PEAK_DBFS: float = -1.50
LIMITER_CEILING_DBFS: float = -1.65
LIMITER_CEILING_LIN: float = 10.0 ** (LIMITER_CEILING_DBFS / 20.0)

VOICE_GAIN: float = 1.24
SFX_GAIN: float = 1.08
BGM_GAIN: float = 0.48

VOCAL_POCKET_DB: float = -3.0
VOCAL_POCKET_HZ: tuple[float, float] = (250.0, 3500.0)
BGM_DUCK_DB: float = -9.5
SFX_BED_DUCK_DB: float = -1.6
RUMBLE_HP_HZ: float = 28.0

TRANSIENT_GUARD_PRE_S: float = 0.035
TRANSIENT_GUARD_POST_S: float = 0.340

KEY_TRANSIENT_EVENTS: tuple[str, ...] = (
    "rod_lock",
    "pipe_burst_peak",
    "dome_slam",
    "pool_splash_glow",
    "cherenkov_peak",
    "tower_lock",
    "steam_plume_full",
    "pellet_glint",
    "power_pulse_launch",
    "town_power_on",
)


def _butter_filter(
    audio: np.ndarray,
    btype: str,
    cutoff: float | tuple[float, float],
    order: int = 2,
) -> np.ndarray:
    nyq = 0.5 * SR
    if isinstance(cutoff, tuple):
        wn: float | list[float] = [float(np.clip(c / nyq, 1e-4, 0.999)) for c in cutoff]
    else:
        wn = float(np.clip(cutoff / nyq, 1e-4, 0.999))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, audio, axis=0).astype(np.float32)


def smooth_envelope(sig: np.ndarray, attack_ms: float, release_ms: float) -> np.ndarray:
    """Fast block-wise peak envelope follower with asymmetric attack/release."""
    x = np.max(np.abs(sig), axis=1) if sig.ndim == 2 else np.abs(sig)
    x = x.astype(np.float32)
    step = 64
    n_blk = (len(x) + step - 1) // step
    blk = np.array(
        [float(np.max(x[i * step : min(len(x), (i + 1) * step)])) for i in range(n_blk)],
        dtype=np.float32,
    )
    att = math.exp(-step / max(1.0, attack_ms * 0.001 * SR))
    rel = math.exp(-step / max(1.0, release_ms * 0.001 * SR))
    env = np.zeros(n_blk, dtype=np.float32)
    cur = 0.0
    for i in range(n_blk):
        v = float(blk[i])
        cur = (att * cur + (1.0 - att) * v) if v > cur else (rel * cur + (1.0 - rel) * v)
        env[i] = cur
    return np.interp(
        np.linspace(0, n_blk - 1, len(x), dtype=np.float32),
        np.arange(n_blk, dtype=np.float32),
        env,
    ).astype(np.float32)


def measure_lufs_48k(stereo: np.ndarray) -> float:
    """Measure ITU-R BS.1770-4 K-weighted gated integrated loudness (LUFS) at 48 kHz."""
    b1 = np.array([1.53512485958697, -2.69169618940638, 1.19839281085285], dtype=np.float64)
    a1 = np.array([1.0, -1.69065929318241, 0.73248077421585], dtype=np.float64)
    b2 = np.array([1.0, -2.0, 1.0], dtype=np.float64)
    a2 = np.array([1.0, -1.99004745483398, 0.99007225036621], dtype=np.float64)
    y = signal.lfilter(b2, a2, signal.lfilter(b1, a1, stereo.astype(np.float64), axis=0), axis=0)
    bl, hl = int(0.400 * SR), int(0.100 * SR)
    p_arr = np.array(
        [
            float(np.mean(y[s : s + bl, 0] ** 2) + np.mean(y[s : s + bl, 1] ** 2))
            for s in range(0, len(y) - bl + 1, hl)
        ],
        dtype=np.float64,
    )
    lb = -0.691 + 10.0 * np.log10(np.maximum(p_arr, 1e-12))
    am = lb > -70.0
    if not np.any(am):
        return -70.0
    rt = -0.691 + 10.0 * math.log10(max(float(np.mean(p_arr[am])), 1e-12)) - 10.0
    rm = am & (lb > rt)
    if not np.any(rm):
        return -70.0
    return -0.691 + 10.0 * math.log10(max(float(np.mean(p_arr[rm])), 1e-12))


def measure_true_peak_dbfs(stereo: np.ndarray) -> float:
    """Measure 4x oversampled True Peak (dBFS)."""
    up = signal.resample_poly(stereo.astype(np.float64), 4, 1, axis=0)
    tp_lin = max(1e-9, float(np.max(np.abs(up))))
    return 20.0 * math.log10(tp_lin)


def lookahead_peak_limiter(stereo: np.ndarray, ceiling: float = LIMITER_CEILING_LIN) -> np.ndarray:
    """4x oversampled smooth lookahead True Peak limiter preventing clipping."""
    out = stereo.copy().astype(np.float32)
    lookahead_samples = int(round(0.0025 * SR))
    for _ in range(3):
        up = signal.resample_poly(out.astype(np.float64), 4, 1, axis=0)
        pk = np.max(np.abs(up), axis=1).reshape(-1, 4).max(axis=1)[: len(out)].astype(np.float32)
        padded = np.pad(pk, (0, lookahead_samples), mode="edge")
        la_pk = np.maximum.reduce([padded[k : k + len(pk)] for k in range(0, lookahead_samples + 1, 16)])
        env = np.maximum(smooth_envelope(la_pk, 0.8, 55.0), pk)
        gain_curve = np.where(env > ceiling, ceiling / np.maximum(env, 1e-6), 1.0).astype(np.float32)
        out *= gain_curve[:, None]
    tp = float(np.max(np.abs(signal.resample_poly(out.astype(np.float64), 4, 1, axis=0))))
    if tp > ceiling:
        out *= float(ceiling / tp)
    return out.astype(np.float32)


def _enforce_exact_length(stereo: np.ndarray, target_samples: int = TOTAL_SAMPLES) -> np.ndarray:
    """Guarantee exact `(target_samples, 2)` stereo float32 with click-free 3 ms edges."""
    if stereo.ndim == 1:
        stereo = np.stack([stereo, stereo], axis=1)
    elif stereo.shape[1] == 1:
        stereo = np.repeat(stereo, 2, axis=1)
    elif stereo.shape[1] > 2:
        stereo = stereo[:, :2]

    out = stereo.astype(np.float32, copy=True)
    n = len(out)
    if n < target_samples:
        pad = np.zeros((target_samples - n, CHANNELS), dtype=np.float32)
        out = np.concatenate([out, pad], axis=0)
    elif n > target_samples:
        out = out[:target_samples]

    fade = min(int(round(0.003 * SR)), target_samples // 10)
    if fade > 1:
        out[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
        out[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    return out


def load_stem(path: Path, name: str) -> np.ndarray:
    """Load a 48 kHz stereo stem and enforce exact `TOTAL_SAMPLES` length."""
    if not path.is_file():
        raise FileNotFoundError(f"Missing {name} stem: {path} (run with --rebuild-all first)")
    audio, sr = sf.read(str(path), dtype="float32", always_2d=True)
    if sr != SR:
        g = math.gcd(SR, sr)
        audio = signal.resample_poly(audio.astype(np.float64), SR // g, sr // g, axis=0).astype(np.float32)
    if not np.isfinite(audio).all():
        raise ValueError(f"{name} stem contains non-finite values: {path}")
    return _enforce_exact_length(audio, TOTAL_SAMPLES)


def mix_stems_with_sidechain(
    voice_stem: np.ndarray,
    sfx_stem: np.ndarray,
    bgm_stem: np.ndarray,
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """
    Combine voice, SFX, and BGM stems with:
      1. Dynamic `-3.0 dB` vocal-pocket EQ dip (`250-3500 Hz`) on BGM during speech
      2. Smooth `-9.5 dB` broadband sidechain ducking on BGM whenever voice is active
      3. Transient-guarded SFX mid-band pocket preserving key `nuclear_contract.EV` hits
      4. `28 Hz` high-pass rumble safety filter
    """
    voice_env = smooth_envelope(voice_stem, attack_ms=14.0, release_ms=230.0)
    activity = np.clip(voice_env / 0.055, 0.0, 1.0).astype(np.float32)

    nyq = 0.5 * SR
    bp_sos = signal.butter(
        2,
        [VOCAL_POCKET_HZ[0] / nyq, VOCAL_POCKET_HZ[1] / nyq],
        btype="band",
        output="sos",
    )

    # 1. Dynamic -3.0 dB vocal-pocket EQ dip (250-3500 Hz) on BGM during speech
    bgm_mid = signal.sosfiltfilt(bp_sos, bgm_stem.astype(np.float64), axis=0).astype(np.float32)
    bgm_rest = (bgm_stem - bgm_mid).astype(np.float32)
    pocket_floor = 10.0 ** (VOCAL_POCKET_DB / 20.0)
    pocket_gain = np.clip(1.0 - activity * (1.0 - pocket_floor), pocket_floor, 1.0).astype(np.float32)
    bgm_pocketed = (bgm_rest + bgm_mid * pocket_gain[:, None]).astype(np.float32)

    # 2. Smooth -9.5 dB sidechain ducking on BGM whenever voice is active
    bgm_duck_floor = 10.0 ** (BGM_DUCK_DB / 20.0)
    bgm_duck = np.clip(1.0 - activity * (1.0 - bgm_duck_floor), bgm_duck_floor, 1.0).astype(np.float32)
    bgm_ducked = (bgm_pocketed * bgm_duck[:, None]).astype(np.float32)

    # 3. Transient-guarded SFX bus
    sfx_fast = smooth_envelope(sfx_stem, attack_ms=1.2, release_ms=55.0)
    sfx_slow = smooth_envelope(sfx_stem, attack_ms=55.0, release_ms=280.0)
    raw_trans = np.clip((sfx_fast - 1.25 * sfx_slow) / 0.12, 0.0, 1.0).astype(np.float32)

    ev_guard = np.zeros(TOTAL_SAMPLES, dtype=np.float32)
    for ev_key in KEY_TRANSIENT_EVENTS:
        if ev_key not in C.EV:
            continue
        c_idx = int(round((float(C.EV[ev_key]) / float(C.FPS)) * SR))
        w0 = max(0, c_idx - int(round(TRANSIENT_GUARD_PRE_S * SR)))
        w1 = min(TOTAL_SAMPLES, c_idx + int(round(TRANSIENT_GUARD_POST_S * SR)))
        if w1 > w0:
            ev_guard[w0:w1] = 1.0
    ev_guard = smooth_envelope(ev_guard, attack_ms=4.0, release_ms=90.0)
    transient_guard = np.maximum(
        smooth_envelope(raw_trans, attack_ms=1.0, release_ms=80.0),
        ev_guard,
    ).astype(np.float32)

    sfx_bed_activity = np.clip(activity * (1.0 - 0.96 * transient_guard), 0.0, 1.0).astype(np.float32)
    sfx_mid = signal.sosfiltfilt(bp_sos, sfx_stem.astype(np.float64), axis=0).astype(np.float32)
    sfx_rest = (sfx_stem - sfx_mid).astype(np.float32)
    sfx_mid_floor = 10.0 ** (SFX_BED_DUCK_DB / 20.0)
    sfx_mid_duck = np.clip(1.0 - sfx_bed_activity * (1.0 - sfx_mid_floor), sfx_mid_floor, 1.0).astype(np.float32)
    sfx_ducked = (sfx_rest + sfx_mid * sfx_mid_duck[:, None]).astype(np.float32)

    # 4. Sum stems + 28 Hz high-pass rumble safety
    summed = (voice_stem * VOICE_GAIN + sfx_ducked * SFX_GAIN + bgm_ducked * BGM_GAIN).astype(np.float32)
    premix = _butter_filter(summed, "high", RUMBLE_HP_HZ, order=2)

    # Headroom normalize premix to ~0.85 peak so FFmpeg loudnorm receives clean unclipped float input
    peak = float(np.max(np.abs(premix)))
    if peak > 0.85:
        premix = (premix * (0.85 / peak)).astype(np.float32)
    premix = _enforce_exact_length(premix, TOTAL_SAMPLES)

    return premix, {
        "activity": activity,
        "pocket_gain": pocket_gain,
        "bgm_duck": bgm_duck,
        "transient_guard": transient_guard,
    }


def _extract_loudnorm_json(stderr_text: str) -> dict[str, Any]:
    """Extract the JSON stats block emitted by FFmpeg `loudnorm=print_format=json`."""
    matches = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr_text, flags=re.DOTALL)
    if not matches:
        raise RuntimeError(f"Failed to parse FFmpeg loudnorm JSON output:\n{stderr_text[-800:]}")
    return json.loads(matches[-1])


def measure_ffmpeg_ebur128(wav_path: Path) -> tuple[float, float]:
    """Measure integrated LUFS and True Peak (dBFS) using FFmpeg `ebur128=peak=true`."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg binary not found on PATH")
    res = subprocess.run(
        [
            ffmpeg_bin,
            "-hide_banner",
            "-nostats",
            "-i",
            str(wav_path),
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    stderr = res.stderr
    i_matches = re.findall(r"^\s*I:\s*([-+]?\d+(?:\.\d+)?)\s*LUFS", stderr, flags=re.MULTILINE)
    tp_matches = re.findall(r"^\s*Peak:\s*([-+]?\d+(?:\.\d+)?)\s*dBFS", stderr, flags=re.MULTILINE)
    if not i_matches or not tp_matches:
        raise RuntimeError(f"Could not parse FFmpeg ebur128 summary:\n{stderr[-600:]}")
    return float(i_matches[-1]), float(tp_matches[-1])


def master_with_ffmpeg_loudnorm(premix: np.ndarray, master_path: Path) -> dict[str, Any]:
    """
    Two-pass FFmpeg `loudnorm` master to `-14.0 +/- 0.15 LUFS`, True Peak `<= -1.5 dBFS`,
    48 kHz, 16-bit PCM stereo, exact `720,000` samples (`15.000 s`).
    """
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg is required for two-pass loudnorm mastering.")

    master_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="nuclear_loudnorm_") as tmpdir:
        tmp_dir = Path(tmpdir)
        premix_wav = tmp_dir / "premix_f32.wav"
        pass2_wav = tmp_dir / "master_pass2.wav"
        sf.write(str(premix_wav), premix, SR, subtype="FLOAT")

        # Pass 1: Measure loudness & true peak characteristics
        pass1_cmd = [
            ffmpeg_bin,
            "-hide_banner",
            "-nostats",
            "-i",
            str(premix_wav),
            "-af",
            f"loudnorm=I={TARGET_LUFS:.1f}:TP={LOUDNORM_TP_DBFS:.1f}:LRA=11:print_format=json",
            "-f",
            "null",
            "-",
        ]
        p1 = subprocess.run(pass1_cmd, capture_output=True, text=True, check=True)
        stats = _extract_loudnorm_json(p1.stderr)
        print(
            f"[Loudnorm Pass 1] input_I={stats['input_i']} LUFS, "
            f"input_TP={stats['input_tp']} dBFS, input_LRA={stats['input_lra']} LU, "
            f"offset={stats['target_offset']} dB"
        )

        # Pass 2: Apply linear two-pass loudnorm -> 48 kHz 16-bit PCM stereo
        af_pass2 = (
            f"loudnorm=I={TARGET_LUFS:.1f}:TP={LOUDNORM_TP_DBFS:.1f}:LRA=11:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}:linear=true:print_format=json"
        )
        pass2_cmd = [
            ffmpeg_bin,
            "-hide_banner",
            "-nostats",
            "-y",
            "-i",
            str(premix_wav),
            "-af",
            af_pass2,
            "-ar",
            str(SR),
            "-ac",
            str(CHANNELS),
            "-c:a",
            "pcm_s16le",
            str(pass2_wav),
        ]
        p2 = subprocess.run(pass2_cmd, capture_output=True, text=True, check=True)
        try:
            p2_stats = _extract_loudnorm_json(p2.stderr)
            print(
                f"[Loudnorm Pass 2] norm_type={p2_stats.get('normalization_type', 'unknown')}, "
                f"output_I={p2_stats.get('output_i', '?')} LUFS, "
                f"output_TP={p2_stats.get('output_tp', '?')} dBFS"
            )
        except Exception:  # noqa: BLE001
            pass

        # Enforce exact 720,000 samples (loudnorm internal 192 kHz resampler can vary by a few samples)
        audio, sr_out = sf.read(str(pass2_wav), dtype="float32", always_2d=True)
        if sr_out != SR:
            raise RuntimeError(f"Unexpected sample rate after loudnorm: {sr_out}")
        audio = _enforce_exact_length(audio, TOTAL_SAMPLES)
        sf.write(str(master_path), audio, SR, subtype="PCM_16")

    # Verify with FFmpeg ebur128=peak=true; if dynamic loudnorm drifted slightly, polish with lookahead limiter
    ff_lufs, ff_tp = measure_ffmpeg_ebur128(master_path)
    if abs(ff_lufs - TARGET_LUFS) > LUFS_TOLERANCE or ff_tp > MAX_TRUE_PEAK_DBFS:
        print(
            f"[Loudnorm Polish] Adjusting post-pass drift (ebur128 I={ff_lufs:.2f} LUFS, TP={ff_tp:.2f} dBFS)..."
        )
        audio, _ = sf.read(str(master_path), dtype="float32", always_2d=True)
        for _ in range(4):
            cur_lufs = measure_lufs_48k(audio)
            cur_tp = measure_true_peak_dbfs(audio)
            if abs(cur_lufs - TARGET_LUFS) <= 0.03 and cur_tp <= LIMITER_CEILING_DBFS + 0.03:
                break
            gain = 10.0 ** ((TARGET_LUFS - cur_lufs) / 20.0)
            audio = lookahead_peak_limiter((audio * gain).astype(np.float32), LIMITER_CEILING_LIN)
        audio = _enforce_exact_length(audio, TOTAL_SAMPLES)
        sf.write(str(master_path), audio, SR, subtype="PCM_16")

    return verify_master_output(master_path)


def verify_master_output(master_path: Path) -> dict[str, Any]:
    """Verify 48 kHz 16-bit PCM stereo, exact 720,000 samples, -14.0 +/- 0.15 LUFS, TP <= -1.5 dBFS."""
    if not master_path.is_file():
        raise FileNotFoundError(f"Master audio not found: {master_path}")

    info = sf.info(str(master_path))
    assert info.samplerate == SR, f"Expected {SR} Hz, got {info.samplerate}"
    assert info.channels == CHANNELS, f"Expected {CHANNELS} channels, got {info.channels}"
    assert info.frames == TOTAL_SAMPLES, f"Expected {TOTAL_SAMPLES} samples, got {info.frames}"
    assert info.subtype == "PCM_16", f"Expected PCM_16, got {info.subtype}"
    assert abs(info.duration - DURATION_S) < 1e-6, f"Expected {DURATION_S}s, got {info.duration}s"

    with wave.open(str(master_path), "rb") as wf:
        assert wf.getframerate() == SR
        assert wf.getnchannels() == CHANNELS
        assert wf.getsampwidth() == 2

    audio, _ = sf.read(str(master_path), dtype="float32", always_2d=True)
    assert audio.shape == (TOTAL_SAMPLES, CHANNELS) and np.isfinite(audio).all()

    py_lufs = measure_lufs_48k(audio)
    py_tp = measure_true_peak_dbfs(audio)
    ff_lufs, ff_tp = measure_ffmpeg_ebur128(master_path)

    print(
        f"[Master] {master_path} | {info.samplerate} Hz, {info.channels}ch {info.subtype}, "
        f"{info.frames:,} samples ({info.duration:.3f}s)"
    )
    print(
        f"[Master] Measured LUFS (FFmpeg ebur128): {ff_lufs:.2f} LUFS (target {TARGET_LUFS:.1f} +/- {LUFS_TOLERANCE:.2f}) | "
        f"True Peak: {ff_tp:.2f} dBFS (limit <= {MAX_TRUE_PEAK_DBFS:.2f} dBFS)"
    )
    print(f"[Master] Cross-check (Python BS.1770-4): {py_lufs:.3f} LUFS | True Peak: {py_tp:.3f} dBFS")

    assert abs(ff_lufs - TARGET_LUFS) <= LUFS_TOLERANCE, (
        f"FFmpeg ebur128 LUFS {ff_lufs:.2f} outside {TARGET_LUFS:.1f} +/- {LUFS_TOLERANCE:.2f}"
    )
    assert ff_tp <= MAX_TRUE_PEAK_DBFS, (
        f"FFmpeg ebur128 True Peak {ff_tp:.2f} dBFS exceeds {MAX_TRUE_PEAK_DBFS:.2f} dBFS"
    )

    return {
        "master_path": str(master_path),
        "samplerate": info.samplerate,
        "channels": info.channels,
        "subtype": info.subtype,
        "samples": info.frames,
        "duration_s": info.duration,
        "lufs_ffmpeg": ff_lufs,
        "true_peak_dbfs_ffmpeg": ff_tp,
        "lufs_python": py_lufs,
        "true_peak_dbfs_python": py_tp,
    }


def _invoke_builder(mod_name: str, func_name: str) -> Any:
    """Import sibling audio module and invoke `func_name()` (fallback to `main()` if absent)."""
    mod = importlib.import_module(mod_name)
    fn = getattr(mod, func_name, None)
    if callable(fn):
        print(f"[Rebuild] Calling {mod_name}.{func_name}()...", flush=True)
        return fn()
    main_fn = getattr(mod, "main", None)
    if callable(main_fn):
        print(f"[Rebuild] Calling {mod_name}.main()...", flush=True)
        return main_fn()
    raise AttributeError(f"Module '{mod_name}' defines neither '{func_name}' nor 'main'")


def rebuild_all_components() -> None:
    """Rebuild voice, subtitles, SFX, and BGM stems in dependency order."""
    _invoke_builder("gen_voice", "build_voice")
    _invoke_builder("gen_subtitles", "build_subtitles")
    _invoke_builder("gen_sfx", "build_sfx")
    _invoke_builder("gen_bgm", "build_bgm")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            f"Master audio mixer for '{C.EPISODE_TITLE}' "
            f"({DURATION_S:.1f}s @ {SR} Hz stereo PCM_16, -14.0 LUFS, TP <= -1.5 dBFS)."
        )
    )
    parser.add_argument(
        "--rebuild-all",
        action="store_true",
        help="Regenerate voice, subtitles, SFX, and BGM before mastering.",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Verify existing master_audio.wav loudness and format without re-mixing.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> dict[str, Any]:
    args = parse_args(argv)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.rebuild_all:
        rebuild_all_components()

    if args.verify_only:
        return verify_master_output(MASTER_PATH)

    print(f"[1/3] Loading 48 kHz stereo stems ({TOTAL_SAMPLES:,} samples / {DURATION_S:.1f}s)...", flush=True)
    voice_stem = load_stem(VOICE_STEM_PATH, "voice")
    sfx_stem = load_stem(SFX_STEM_PATH, "sfx")
    bgm_stem = load_stem(BGM_STEM_PATH, "bgm")

    print(
        f"[2/3] Mixing stems (vocal-pocket EQ {VOCAL_POCKET_DB:+.1f} dB @ {int(VOCAL_POCKET_HZ[0])}-{int(VOCAL_POCKET_HZ[1])} Hz, "
        f"BGM sidechain {BGM_DUCK_DB:+.1f} dB, transient-guarded SFX)...",
        flush=True,
    )
    premix, _telemetry = mix_stems_with_sidechain(voice_stem, sfx_stem, bgm_stem)

    print(f"[3/3] Mastering {MASTER_PATH.name} via two-pass FFmpeg loudnorm (-14.0 LUFS, TP <= -1.5 dBFS)...", flush=True)
    return master_with_ffmpeg_loudnorm(premix, MASTER_PATH)


if __name__ == "__main__":
    main()
