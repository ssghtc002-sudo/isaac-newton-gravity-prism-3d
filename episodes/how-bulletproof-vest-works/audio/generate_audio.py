"""
generate_audio.py — Master 48 kHz Broadcast Audio Orchestrator for
`how-bulletproof-vest-works` ("How a Bulletproof Vest Works", 26.5 s @ 60 fps).

Orchestrates the 5-file modular audio pipeline:
  1. `gen_voice.py`     -> `audio/output/voice_stem.wav` + `audio/output/voice_manifest.json`
  2. `gen_subtitles.py` -> `subtitles/subtitles.ass` + `subtitles/subtitles.srt`
  3. `gen_sfx.py`       -> `audio/output/sfx_stem.wav` (3-layer cinema & comedy Foley synced ±1f to EV)
  4. `gen_bgm.py`       -> `audio/output/bgm_stem.wav` (Upbeat-curious D-major underscore + dual mutes)
  5. Master Mix         -> Dynamic vocal-pocket EQ (`240-3600 Hz`, `-3.8 dB`) + `-11.0 dB` sidechain
                           BGM ducking + transient-preserving `-3.2 dB` sustained mid SFX bed ducking
                           + climax & comedy mutes + EBU R128 mastering (`-14.0 ± 0.15 LUFS`, `<= -1.5 dBFS`) ->
                           `audio/output/master_audio.wav` (48000 Hz, 16-bit stereo, exact 26.500 s).

Usage:
    python3 episodes/how-bulletproof-vest-works/audio/generate_audio.py --rebuild-all
    python3 episodes/how-bulletproof-vest-works/audio/generate_audio.py --mix-only
    python3 episodes/how-bulletproof-vest-works/audio/generate_audio.py --verify-only
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_DIR = AUDIO_DIR.parent
SRC_DIR = EP_DIR / "src"
for _p in (str(AUDIO_DIR), str(SRC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import vest_contract as C  # noqa: E402
import gen_bgm  # noqa: E402
import gen_sfx  # noqa: E402
import gen_subtitles  # noqa: E402
import gen_voice  # noqa: E402

SR: int = 48000
CHANNELS: int = 2
DURATION_S: float = float(C.DURATION_S)
N_SAMPLES: int = int(round(DURATION_S * SR))

TARGET_LUFS: float = -14.0
LUFS_TOL: float = 0.15
MAX_TP_DBFS: float = -1.50

VOCAL_POCKET_HZ: tuple[float, float] = (240.0, 3600.0)
VOCAL_POCKET_DIP_DB: float = -3.8
BGM_DUCK_DB: float = -11.0
SFX_BED_MID_HZ: tuple[float, float] = (140.0, 3200.0)
SFX_BED_DUCK_DB: float = -3.2


def _load_stereo_exact(path: Path) -> np.ndarray:
    """Load WAV as float32 `(N_SAMPLES, 2)` @ 48 kHz with exact length."""
    if not path.is_file():
        raise FileNotFoundError(f"Missing stem file: {path}")
    data, sr = sf.read(str(path), dtype="float32", always_2d=True)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    elif data.shape[1] > 2:
        data = data[:, :2]
    if sr != SR:
        old_idx = np.linspace(0.0, 1.0, data.shape[0])
        new_len = int(round(data.shape[0] * SR / float(sr)))
        new_idx = np.linspace(0.0, 1.0, new_len)
        data = np.stack(
            [np.interp(new_idx, old_idx, data[:, ch]) for ch in range(2)],
            axis=1,
        ).astype(np.float32)
    out = np.zeros((N_SAMPLES, CHANNELS), dtype=np.float32)
    n = min(N_SAMPLES, data.shape[0])
    out[:n] = data[:n]
    return out


def _compute_voice_activity(voice: np.ndarray) -> np.ndarray:
    """Smooth `[0..1]` voice activity curve via dual-stage zero-phase low-pass detector."""
    mono = np.mean(np.abs(voice), axis=1).astype(np.float32)
    sos_fast = butter(2, 12.0, btype="low", fs=SR, output="sos")
    env = np.clip(sosfiltfilt(sos_fast, mono), 0.0, None)
    activity = np.clip((env - 0.008) / 0.035, 0.0, 1.0)
    sos_slow = butter(2, 5.5, btype="low", fs=SR, output="sos")
    return np.clip(sosfiltfilt(sos_slow, activity), 0.0, 1.0).astype(np.float32)


def _apply_vocal_pocket_eq(bgm: np.ndarray, activity: np.ndarray) -> np.ndarray:
    """Dynamic `-3.8 dB` vocal-pocket EQ carve across 240-3600 Hz whenever narration speaks."""
    sos_bp = butter(2, list(VOCAL_POCKET_HZ), btype="band", fs=SR, output="sos")
    mid_band = sosfilt(sos_bp, bgm, axis=0).astype(np.float32)
    dip_frac = 1.0 - (10.0 ** (VOCAL_POCKET_DIP_DB / 20.0))
    return (bgm - mid_band * (activity[:, None] * dip_frac)).astype(np.float32)


def _apply_sidechain_duck(bgm: np.ndarray, activity: np.ndarray, duck_db: float = BGM_DUCK_DB) -> np.ndarray:
    """Smooth `-11.0 dB` broadband sidechain ducking on BGM during narration."""
    duck_lin = 10.0 ** (duck_db / 20.0)
    gain = (1.0 - activity * (1.0 - duck_lin)).astype(np.float32)
    return (bgm * gain[:, None]).astype(np.float32)


def _duck_sfx_sustained_mid(sfx: np.ndarray, activity: np.ndarray, duck_db: float = SFX_BED_DUCK_DB) -> np.ndarray:
    """Duck sustained mid-range SFX rumble (`-3.2 dB`, 140-3200 Hz) under VO while keeping sharp transients untouched."""
    sos_mid = butter(2, list(SFX_BED_MID_HZ), btype="band", fs=SR, output="sos")
    sfx_mid = sosfilt(sos_mid, sfx, axis=0).astype(np.float32)
    sfx_abs = np.mean(np.abs(sfx), axis=1).astype(np.float32)
    env_fast = np.clip(sosfiltfilt(butter(2, 35.0, btype="low", fs=SR, output="sos"), sfx_abs), 0.0, None)
    env_slow = np.clip(sosfiltfilt(butter(2, 5.0, btype="low", fs=SR, output="sos"), sfx_abs), 0.0, None)
    transient = np.clip((env_fast - 1.35 * env_slow) / (env_slow + 0.018), 0.0, 1.0)
    sustained_mask = (1.0 - transient).astype(np.float32)
    dip_frac = 1.0 - (10.0 ** (duck_db / 20.0))
    return (sfx - sfx_mid * ((activity * sustained_mask)[:, None] * dip_frac)).astype(np.float32)


def _enforce_bgm_climax_mute(bgm: np.ndarray) -> np.ndarray:
    """Guarantee exact 0.0 digital silence across climax mute and 300ms pre-belly-blast comedy mute."""
    out = bgm.copy()
    fade = int(round(0.012 * SR))
    windows = [(C.ev_s("bgm_silence_start"), C.ev_s("bgm_resume"))]
    if "belly_blast" in C.EV:
        bb_s = C.ev_s("belly_blast")
        windows.append((bb_s - 0.300, bb_s))
    for t0, t1 in windows:
        s0, s1 = int(round(t0 * SR)), int(round(t1 * SR))
        if 0 < s0 < s1 < N_SAMPLES:
            out[s0:s1] = 0.0
            if s0 >= fade:
                ramp_dn = (0.5 + 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, fade))).astype(np.float32)
                out[s0 - fade : s0] *= ramp_dn[:, None]
            if s1 + fade <= N_SAMPLES:
                ramp_up = (0.5 - 0.5 * np.cos(math.pi * np.linspace(0.0, 1.0, fade))).astype(np.float32)
                out[s1 : s1 + fade] *= ramp_up[:, None]
    return out


def _measure_lufs(wav_path: Path) -> dict[str, float]:
    """Measure EBU R128 integrated loudness & true peak using FFmpeg loudnorm probe."""
    cmd = [
        "ffmpeg", "-hide_banner", "-i", str(wav_path),
        "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=9:print_format=json",
        "-f", "null", "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.DOTALL)
    if not m:
        raise RuntimeError(f"Failed parsing loudnorm JSON from ffmpeg:\n{res.stderr[-600:]}")
    info = json.loads(m.group(0))
    return {
        "input_i": float(info["input_i"]),
        "input_tp": float(info["input_tp"]),
        "input_lra": float(info["input_lra"]),
        "input_thresh": float(info["input_thresh"]),
        "target_offset": float(info["target_offset"]),
    }


def _verify_master(master_wav: Path) -> dict[str, Any]:
    """Audit master WAV specs (48 kHz, 2ch, exact frame count, LUFS, true peak)."""
    if not master_wav.is_file():
        raise FileNotFoundError(f"Master audio missing: {master_wav}")
    with wave.open(str(master_wav), "rb") as wf:
        sr, ch, nframes, sw = wf.getframerate(), wf.getnchannels(), wf.getnframes(), wf.getsampwidth()
    stats = _measure_lufs(master_wav)
    ok_fmt = (sr == SR) and (ch == CHANNELS) and (sw == 2) and (abs(nframes - N_SAMPLES) <= 2)
    ok_lufs = abs(stats["input_i"] - TARGET_LUFS) <= LUFS_TOL
    ok_tp = stats["input_tp"] <= MAX_TP_DBFS
    report = {
        "path": str(master_wav),
        "sample_rate": sr,
        "channels": ch,
        "samples": nframes,
        "duration_s": round(nframes / float(sr), 4),
        "integrated_lufs": round(stats["input_i"], 2),
        "true_peak_dbfs": round(stats["input_tp"], 2),
        "lra": round(stats["input_lra"], 2),
        "passed": bool(ok_fmt and ok_lufs and ok_tp),
    }
    print(
        f"[Master Audit] {master_wav.name}: {sr}Hz {ch}ch {nframes:,} samples "
        f"({report['duration_s']:.3f}s) | LUFS={report['integrated_lufs']:.2f} "
        f"(target -14.0 ±0.15) | TP={report['true_peak_dbfs']:.2f} dBFS (<= -1.50) "
        f"| PASSED={report['passed']}"
    )
    return report


def _mix_and_master(voice_wav: Path, sfx_wav: Path, bgm_wav: Path, out_wav: Path) -> dict[str, float]:
    """Blend front-and-center voice, transient-clear SFX, and ducked/EQ'd BGM to -14.0 LUFS / <= -1.5 dBFS."""
    voice = _load_stereo_exact(voice_wav)
    sfx = _load_stereo_exact(sfx_wav)
    bgm = _load_stereo_exact(bgm_wav)

    # 1. Vocal-pocket EQ carve (240-3600 Hz, -3.8 dB) + -11.0 dB BGM duck + -3.2 dB sustained mid SFX duck
    activity = _compute_voice_activity(voice)
    sfx_proc = _duck_sfx_sustained_mid(sfx, activity, duck_db=SFX_BED_DUCK_DB)
    bgm_proc = _apply_vocal_pocket_eq(bgm, activity)
    bgm_proc = _apply_sidechain_duck(bgm_proc, activity, duck_db=BGM_DUCK_DB)
    bgm_proc = _enforce_bgm_climax_mute(bgm_proc)

    # 2. Front-and-center viral studio Short stem blend (voice commands mix; crisp impact transients preserved)
    mix = 1.24 * voice + 0.68 * sfx_proc + 0.25 * bgm_proc

    # 3. 28 Hz sub-rumble safety high-pass + clean 15ms micro-edges
    sos_hp = butter(2, 28.0, btype="high", fs=SR, output="sos")
    mix = sosfilt(sos_hp, mix, axis=0).astype(np.float32)

    edge = int(round(0.015 * SR))
    mix[:edge] *= np.linspace(0.0, 1.0, edge, dtype=np.float32)[:, None]
    mix[-edge:] *= np.linspace(1.0, 0.0, edge, dtype=np.float32)[:, None]

    peak = float(np.max(np.abs(mix)))
    if peak > 0.92:
        mix *= 0.92 / peak

    # 4. Two-pass FFmpeg EBU R128 loudness & true-peak calibration
    pre_wav = out_wav.with_name("_premaster_mix.wav")
    sf.write(str(pre_wav), mix, SR, subtype="FLOAT")

    stats = _measure_lufs(pre_wav)
    gain_db = TARGET_LUFS - stats["input_i"]
    af_master = (
        "equalizer=f=62:t=q:w=1.2:g=1.8,"
        "equalizer=f=280:t=q:w=1.3:g=-1.6,"
        "equalizer=f=3200:t=q:w=1.1:g=1.6,"
        "treble=g=2.0:f=10000:t=q:w=0.8,"
        "acompressor=threshold=-16dB:ratio=1.5:attack=18:release=140:knee=6:makeup=0.5dB,"
        f"volume={gain_db:+.2f}dB,"
        "aresample=192000,"
        "alimiter=level=false:limit=0.776:attack=3:release=50:latency=true,"
        "aresample=48000"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(pre_wav),
            "-af", af_master, "-ar", str(SR), "-ac", str(CHANNELS),
            "-t", f"{DURATION_S:.3f}", "-c:a", "pcm_s16le", str(out_wav),
        ],
        check=True,
    )
    final_stats = _measure_lufs(out_wav)

    # Iterative precision trim if needed to lock within -14.0 ± 0.10 LUFS & TP <= -1.55 dBFS
    for attempt in range(3):
        if abs(final_stats["input_i"] - TARGET_LUFS) <= 0.10 and final_stats["input_tp"] <= -1.55:
            break
        trim_db = TARGET_LUFS - final_stats["input_i"]
        tp_lim = max(0.70, 0.776 - 0.025 * (attempt + 1))
        tmp_trim = out_wav.with_name("_trim_master.wav")
        af_trim = (
            f"volume={trim_db:+.2f}dB,"
            "aresample=192000,"
            f"alimiter=level=false:limit={tp_lim:.3f}:attack=2:release=40:latency=true,"
            "aresample=48000"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(out_wav),
                "-af", af_trim,
                "-ar", str(SR), "-ac", str(CHANNELS),
                "-t", f"{DURATION_S:.3f}", "-c:a", "pcm_s16le", str(tmp_trim),
            ],
            check=True,
        )
        tmp_trim.replace(out_wav)
        final_stats = _measure_lufs(out_wav)

    pre_wav.unlink(missing_ok=True)
    return final_stats


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Build 48 kHz broadcast master audio & pixel-locked subtitles for how-bulletproof-vest-works."
    )
    ap.add_argument("--rebuild-all", action="store_true", help="Rebuild voice, subtitles, SFX, BGM & master WAV")
    ap.add_argument("--mix-only", action="store_true", help="Re-mix existing stems without regenerating them")
    ap.add_argument("--keep-stems", action="store_true", help="Keep intermediate voice/sfx/bgm stem WAVs")
    ap.add_argument("--verify-only", action="store_true", help="Audit existing master_audio.wav without rebuilding")
    args = ap.parse_args()

    out_dir = EP_DIR / "audio" / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_wav = out_dir / "voice_stem.wav"
    sfx_wav = out_dir / "sfx_stem.wav"
    bgm_wav = out_dir / "bgm_stem.wav"
    master_wav = out_dir / "master_audio.wav"

    if args.verify_only:
        rep = _verify_master(master_wav)
        return 0 if rep["passed"] else 1

    manifest: dict[str, Any] | None = None
    need_build = args.rebuild_all or (not args.mix_only) or (not voice_wav.is_file())
    if need_build:
        print(f"[Audio 1/5] Synthesizing Studio Broadcast Voiceover ({gen_voice.DEFAULT_VOICE})...")
        manifest = gen_voice.build_voice_stem(EP_DIR)
        print("[Audio 2/5] Building Pixel-Locked @zackdfilms Subtitles (subtitles.ass / .srt)...")
        gen_subtitles.build_subtitles(manifest=manifest, ep_dir=EP_DIR)
        print("[Audio 3/5] Synthesizing 3-Layer Cinema Foley SFX synced ±1f to EV...")
        sfx_wav = gen_sfx.build_sfx_stem()
        print("[Audio 4/5] Composing Modern Upbeat-Curious Science Pulse BGM + Climax Mute...")
        bgm_wav = gen_bgm.build_bgm_stem()

    print(
        "[Audio 5/5] Mixing (VO 1.24x + Vocal-Pocket -3.8 dB + -11.0 dB BGM Duck + -3.2 dB SFX Bed Duck) "
        "& Mastering (-14.0 LUFS / <= -1.5 dBFS)..."
    )
    _mix_and_master(voice_wav, sfx_wav, bgm_wav, master_wav)
    report = _verify_master(master_wav)

    if not args.keep_stems:
        for stem in (voice_wav, sfx_wav, bgm_wav):
            stem.unlink(missing_ok=True)

    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
