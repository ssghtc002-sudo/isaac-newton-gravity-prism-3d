"""
generate_audio.py — V14 Broadcast Master Mix Engineer for Episode #17
"What Happens If You Pull an Airplane Exit Door Mid-Flight?" (30.0 s @ 60 fps = 1800 frames).

Mixes voice_stem.wav, sfx_stem.wav, and bgm_stem.wav into:
    episodes/airplane-door/audio/output/master_audio.wav
      - 48000 Hz, Stereo, PCM_16, exact 30.000 s (1,440,000 samples)
      - Smooth -9.5 dB sidechain ducking onto bgm_stem driven by voice envelope
      - Transient-preserving -3.0 dB vocal-pocket ducking on steady SFX beds while
        letting thunder, handle clanks, 5-SUV locks, latch snap & door-pop BOOM punch cleanly
      - 28 Hz HPF rumble protection
      - ITU-R BS.1770-4 gated loudness normalized to -14.0 +/- 0.15 LUFS
      - 4x oversampled True Peak brickwall limiter (<= -1.50 dBFS)
"""
from __future__ import annotations

import argparse
import importlib
import json
import math
import subprocess
import sys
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

import airplane_contract as C  # noqa: E402

TIMELINE_PATH = EPISODE_ROOT / "config" / "timeline.json"
OUTPUT_DIR = AUDIO_DIR / "output"
VOICE_STEM_PATH = OUTPUT_DIR / "voice_stem.wav"
SFX_STEM_PATH = OUTPUT_DIR / "sfx_stem.wav"
BGM_STEM_PATH = OUTPUT_DIR / "bgm_stem.wav"
MANIFEST_PATH = OUTPUT_DIR / "voice_manifest.json"
MASTER_PATH = OUTPUT_DIR / "master_audio.wav"

SR = 48000
CHANNELS = 2
DURATION_S = float(C.DURATION_S)
TOTAL_SAMPLES = int(round(DURATION_S * SR))

TARGET_LUFS = -14.0
LUFS_TOLERANCE = 0.15
LIMITER_CEILING_DBFS = -1.62
LIMITER_CEILING_LIN = 10.0 ** (LIMITER_CEILING_DBFS / 20.0)
MAX_TRUE_PEAK_DBFS = -1.50

VOICE_GAIN = 1.24
BGM_GAIN = 0.56
SFX_GAIN = 0.82

BGM_DUCK_DB = -9.5
SFX_BED_DUCK_DB = -3.0
SFX_REST_DUCK_DB = -1.4
SFX_MID_BAND_HZ = (250.0, 3800.0)
RUMBLE_HP_HZ = 28.0


def butter_filter(audio: np.ndarray, btype: str, cutoff: float | tuple[float, float], order: int = 2) -> np.ndarray:
    nyq = 0.5 * SR
    if isinstance(cutoff, tuple):
        wn: float | list[float] = [float(np.clip(c / nyq, 1e-4, 0.999)) for c in cutoff]
    else:
        wn = float(np.clip(cutoff / nyq, 1e-4, 0.999))
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, audio, axis=0).astype(np.float32)


def smooth_envelope(sig: np.ndarray, attack_ms: float, release_ms: float) -> np.ndarray:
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
    """ITU-R BS.1770-4 K-weighted gated integrated loudness (LUFS) at 48 kHz."""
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
    return -0.691 + 10.0 * math.log10(max(float(np.mean(p_arr[rm])), 1e-12))


def measure_true_peak_dbfs(stereo: np.ndarray) -> float:
    up = signal.resample_poly(stereo.astype(np.float64), 4, 1, axis=0)
    tp_lin = max(1e-9, float(np.max(np.abs(up))))
    return 20.0 * math.log10(tp_lin)


def brickwall_limiter(stereo: np.ndarray, ceiling: float = LIMITER_CEILING_LIN) -> np.ndarray:
    out = stereo.copy().astype(np.float32)
    for _ in range(3):
        up = signal.resample_poly(out.astype(np.float64), 4, 1, axis=0)
        pk = np.max(np.abs(up), axis=1).reshape(-1, 4).max(axis=1)[: len(out)].astype(np.float32)
        env = np.maximum(smooth_envelope(pk, 0.8, 45.0), pk)
        out *= np.where(env > ceiling, ceiling / np.maximum(env, 1e-6), 1.0).astype(np.float32)[:, None]
    tp = float(np.max(np.abs(signal.resample_poly(out.astype(np.float64), 4, 1, axis=0))))
    if tp > ceiling:
        out *= float(ceiling / tp)
    return out.astype(np.float32)


def load_verified_stem(path: Path, name: str) -> np.ndarray:
    if not path.is_file():
        raise FileNotFoundError(f"Missing {name} stem: {path}")
    info = sf.info(str(path))
    if info.samplerate != SR or info.channels != CHANNELS or info.frames != TOTAL_SAMPLES:
        raise ValueError(
            f"{name} stem format mismatch ({path}): expected {SR}Hz {CHANNELS}ch {TOTAL_SAMPLES} samples, "
            f"got {info.samplerate}Hz {info.channels}ch {info.frames} samples"
        )
    audio, _ = sf.read(str(path), dtype="float32")
    if audio.shape != (TOTAL_SAMPLES, CHANNELS) or not np.isfinite(audio).all():
        raise ValueError(f"{name} stem invalid shape or NaN/Inf")
    return audio.astype(np.float32)


def apply_smart_ducking(
    voice_stem: np.ndarray,
    bgm_stem: np.ndarray,
    sfx_stem: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    voice_env = smooth_envelope(voice_stem, attack_ms=14.0, release_ms=230.0)
    activity = np.clip(voice_env / 0.055, 0.0, 1.0).astype(np.float32)

    bgm_floor = 10.0 ** (BGM_DUCK_DB / 20.0)
    bgm_duck = np.clip(1.0 - activity * (1.0 - bgm_floor), bgm_floor, 1.0).astype(np.float32)
    bgm_ducked = (bgm_stem * bgm_duck[:, None]).astype(np.float32)

    sfx_fast = smooth_envelope(sfx_stem, attack_ms=1.2, release_ms=55.0)
    sfx_slow = smooth_envelope(sfx_stem, attack_ms=55.0, release_ms=280.0)
    raw_trans = np.clip((sfx_fast - 1.25 * sfx_slow) / 0.12, 0.0, 1.0).astype(np.float32)
    transient_guard = smooth_envelope(raw_trans, attack_ms=1.0, release_ms=85.0)
    bed_activity = np.clip(activity * (1.0 - 0.95 * transient_guard), 0.0, 1.0).astype(np.float32)

    nyq = 0.5 * SR
    bp_sos = signal.butter(2, [SFX_MID_BAND_HZ[0] / nyq, SFX_MID_BAND_HZ[1] / nyq], btype="band", output="sos")
    sfx_mid = signal.sosfiltfilt(bp_sos, sfx_stem.astype(np.float64), axis=0).astype(np.float32)
    sfx_rest = (sfx_stem - sfx_mid).astype(np.float32)

    sfx_mid_floor = 10.0 ** (SFX_BED_DUCK_DB / 20.0)
    sfx_rest_floor = 10.0 ** (SFX_REST_DUCK_DB / 20.0)
    sfx_mid_duck = np.clip(1.0 - bed_activity * (1.0 - sfx_mid_floor), sfx_mid_floor, 1.0).astype(np.float32)
    sfx_rest_duck = np.clip(1.0 - bed_activity * (1.0 - sfx_rest_floor), sfx_rest_floor, 1.0).astype(np.float32)
    sfx_ducked = (sfx_rest * sfx_rest_duck[:, None] + sfx_mid * sfx_mid_duck[:, None]).astype(np.float32)
    return bgm_ducked, sfx_ducked


def master_mix(voice_stem: np.ndarray, sfx_stem: np.ndarray, bgm_stem: np.ndarray) -> np.ndarray:
    bgm_ducked, sfx_ducked = apply_smart_ducking(voice_stem, bgm_stem, sfx_stem)
    summed = (voice_stem * VOICE_GAIN + bgm_ducked * BGM_GAIN + sfx_ducked * SFX_GAIN).astype(np.float32)
    summed = butter_filter(summed, "high", RUMBLE_HP_HZ, order=2)

    # Iterative LUFS normalization + 4x True Peak brickwall limiting
    cur = summed.copy()
    for _ in range(4):
        cur_lufs = measure_lufs_48k(cur)
        delta_db = TARGET_LUFS - cur_lufs
        cur = (cur * float(10.0 ** (delta_db / 20.0))).astype(np.float32)
        cur = brickwall_limiter(cur, ceiling=LIMITER_CEILING_LIN)

    # Smooth 8ms edge fade-in/out to prevent loop clicks
    fn = int(0.008 * SR)
    ramp = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, fn, dtype=np.float32)))
    cur[:fn] *= ramp[:, None]
    cur[-fn:] *= ramp[::-1, None]
    return cur.astype(np.float32)


def rebuild_all_stems() -> None:
    for mod_name, fn_name in (
        ("gen_voice", "main"),
        ("gen_sfx", "generate_sfx"),
        ("gen_bgm", "generate_bgm"),
        ("gen_subtitles", "generate_subtitles"),
    ):
        mod = importlib.import_module(mod_name)
        fn = getattr(mod, fn_name, None) or getattr(mod, "main")
        fn()


def verify_master_wav() -> dict[str, Any]:
    audio = load_verified_stem(MASTER_PATH, "master")
    lufs = measure_lufs_48k(audio)
    tp = measure_true_peak_dbfs(audio)
    if abs(lufs - TARGET_LUFS) > LUFS_TOLERANCE:
        raise AssertionError(f"Master LUFS out of tolerance: {lufs:.2f} (target {TARGET_LUFS} +/- {LUFS_TOLERANCE})")
    if tp > MAX_TRUE_PEAK_DBFS:
        raise AssertionError(f"Master True Peak too hot: {tp:.2f} dBFS (limit <= {MAX_TRUE_PEAK_DBFS})")
    # Optional FFmpeg ebur128 sanity check
    ebur_out = ""
    try:
        res = subprocess.run(
            ["ffmpeg", "-hide_banner", "-nostats", "-i", str(MASTER_PATH), "-af", "ebur128=peak=true", "-f", "null", "-"],
            capture_output=True, text=True, check=False,
        )
        for line in res.stderr.splitlines():
            if "I:" in line or "Peak:" in line:
                ebur_out += line.strip() + " | "
    except Exception:
        pass
    print(f"[generate_audio] VERIFIED {MASTER_PATH.name}: {lufs:.2f} LUFS, True Peak {tp:.2f} dBFS | {ebur_out}", flush=True)
    return {"lufs": lufs, "true_peak_dbfs": tp}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Episode #17 Airplane Door Master Mix Engineer")
    ap.add_argument("--rebuild-all", action="store_true", help="Regenerate voice, sfx, bgm, and subtitles first")
    ap.add_argument("--verify-only", action="store_true", help="Verify existing master_audio.wav without overwriting")
    args = ap.parse_args(argv)

    if args.verify_only:
        verify_master_wav()
        return 0

    if args.rebuild_all:
        rebuild_all_stems()

    voice = load_verified_stem(VOICE_STEM_PATH, "voice")
    sfx = load_verified_stem(SFX_STEM_PATH, "sfx")
    bgm = load_verified_stem(BGM_STEM_PATH, "bgm")

    # Verify BGM silence drop inside 21.28..21.58s
    s0, s1 = int(21.28 * SR), int(21.58 * SR)
    bgm_drop_pk = float(np.max(np.abs(bgm[s0:s1])))
    if bgm_drop_pk > 1e-4:
        print(f"[generate_audio] WARNING: BGM climax drop peak={bgm_drop_pk:.5f}", flush=True)
    else:
        print(f"[generate_audio] Climax BGM silence drop verified (21.28-21.58s peak={bgm_drop_pk:.6f})", flush=True)

    master = master_mix(voice, sfx, bgm)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    sf.write(str(MASTER_PATH), master, SR, subtype="PCM_16")

    # Refresh synced subtitles from exact voice_manifest.json if available
    if MANIFEST_PATH.is_file():
        import gen_subtitles
        gen_subtitles.generate_subtitles()

    verify_master_wav()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
