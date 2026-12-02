"""
generate_audio.py — Master 48 kHz Broadcast Audio Orchestrator for `bulletproof-jacket-v17` (V17)

Orchestrates the 5-file modular audio pipeline:
  1. `gen_voice.py`     -> `audio/output/voice_stem.wav` + `audio/output/voice_manifest.json`
  2. `gen_subtitles.py` -> `subtitles/subtitles.ass` + `subtitles/subtitles.srt`
  3. `gen_sfx.py`       -> `audio/output/sfx_stem.wav` (Hybrid CC0/PD WAV + 3-layer Foley synced ±1f to EV)
  4. `gen_bgm.py`       -> `audio/output/bgm_stem.wav` (F-minor 3-act score + 350ms climax silence drop)
  5. Master Mix         -> `-9.5 dB` sidechain BGM ducking under voice, vocal-pocket balance, exact EBU R128
                           calibration to `-14.0 ± 0.15 LUFS` & true peak `<= -1.5 dBFS` ->
                           `audio/output/master_audio.wav` (`48000 Hz`, 16-bit stereo, exact `38.000s`).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_DIR = AUDIO_DIR.parent
SRC_DIR = EP_DIR / "src"
for _p in (str(AUDIO_DIR), str(SRC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bpj_contract as C  # noqa: E402
import gen_bgm  # noqa: E402
import gen_sfx  # noqa: E402
import gen_subtitles  # noqa: E402
import gen_voice  # noqa: E402

SR = 48000
N_SAMPLES = int(round(C.DURATION_S * SR))


def _load_stereo_exact(path: Path) -> np.ndarray:
    data, sr = sf.read(str(path), dtype="float32", always_2d=True)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    elif data.shape[1] > 2:
        data = data[:, :2]
    if sr != SR:
        old_idx = np.linspace(0.0, 1.0, data.shape[0])
        new_len = int(round(data.shape[0] * SR / float(sr)))
        new_idx = np.linspace(0.0, 1.0, new_len)
        data = np.stack([np.interp(new_idx, old_idx, data[:, ch]) for ch in range(2)], axis=1).astype(np.float32)
    out = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    n = min(N_SAMPLES, data.shape[0])
    out[:n] = data[:n]
    return out


def _compute_sidechain_gain(voice: np.ndarray, duck_db: float = -9.5) -> np.ndarray:
    """Smooth RMS envelope detector ducking BGM by `-9.5 dB` cleanly whenever narration speaks."""
    mono = np.mean(np.abs(voice), axis=1).astype(np.float32)
    sos = butter(2, 12.0, btype="low", fs=SR, output="sos")
    env = np.clip(sosfiltfilt(sos, mono), 0.0, None)
    activity = np.clip((env - 0.008) / 0.035, 0.0, 1.0)
    sos_slow = butter(2, 5.5, btype="low", fs=SR, output="sos")
    activity = np.clip(sosfiltfilt(sos_slow, activity), 0.0, 1.0)
    duck_lin = 10.0 ** (duck_db / 20.0)
    return (1.0 - activity * (1.0 - duck_lin)).astype(np.float32)


def _measure_lufs(wav_path: Path) -> dict[str, float]:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(wav_path),
        "-af",
        "loudnorm=I=-14.0:TP=-1.5:LRA=9:print_format=json",
        "-f",
        "null",
        "-",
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


def _mix_and_master(voice_wav: Path, sfx_wav: Path, bgm_wav: Path, out_wav: Path) -> dict[str, Any]:
    voice = _load_stereo_exact(voice_wav)
    sfx = _load_stereo_exact(sfx_wav)
    bgm = _load_stereo_exact(bgm_wav)

    # Apply -9.5 dB smooth sidechain ducking on BGM under voice + preserve exact 350ms climax silence drop!
    sc_gain = _compute_sidechain_gain(voice, duck_db=-9.5)[:, None]
    bgm_ducked = bgm * sc_gain

    s0 = int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))
    s1 = int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))
    fade = int(round(0.012 * SR))
    if 0 < s0 < s1 < N_SAMPLES:
        bgm_ducked[s0:s1] = 0.0
        if s0 >= fade:
            bgm_ducked[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
        if s1 + fade <= N_SAMPLES:
            bgm_ducked[s1 : s1 + fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]

    # Balanced cinema stem blend: crystal-clear US narration, punchy 3-layer Foley, supportive F-minor BGM
    mix = 1.00 * voice + 0.86 * sfx + 0.34 * bgm_ducked

    # Clean 15ms micro-fades at 0.0s and 38.0s for zero loop click
    edge = int(round(0.015 * SR))
    mix[:edge] *= np.linspace(0.0, 1.0, edge, dtype=np.float32)[:, None]
    mix[-edge:] *= np.linspace(1.0, 0.0, edge, dtype=np.float32)[:, None]

    peak = float(np.max(np.abs(mix)))
    if peak > 0.92:
        mix *= 0.92 / peak

    pre_wav = out_wav.with_name("_premaster_mix.wav")
    sf.write(str(pre_wav), mix, SR, subtype="FLOAT")

    stats = _measure_lufs(pre_wav)
    gain_db = -14.0 - stats["input_i"]
    af_master = f"volume={gain_db:+.2f}dB,alimiter=level=false:limit=-2.1dB:attack=3:release=50"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(pre_wav),
            "-af", af_master, "-ar", str(SR), "-ac", "2",
            "-t", f"{C.DURATION_S:.3f}", "-c:a", "pcm_s16le", str(out_wav),
        ],
        check=True,
    )
    final_stats = _measure_lufs(out_wav)
    if abs(final_stats["input_i"] - (-14.0)) > 0.10 or final_stats["input_tp"] > -1.55:
        trim_db = -14.0 - final_stats["input_i"]
        tmp_trim = out_wav.with_name("_trim_master.wav")
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(out_wav),
                "-af", f"volume={trim_db:+.2f}dB,alimiter=level=false:limit=-2.2dB:attack=2:release=40",
                "-ar", str(SR), "-ac", "2",
                "-t", f"{C.DURATION_S:.3f}", "-c:a", "pcm_s16le", str(tmp_trim),
            ],
            check=True,
        )
        tmp_trim.replace(out_wav)
        final_stats = _measure_lufs(out_wav)
    pre_wav.unlink(missing_ok=True)

    print(
        f"[Master Audio] {out_wav.name}: integrated={final_stats['input_i']:.2f} LUFS "
        f"(target -14.0 ±0.15), true_peak={final_stats['input_tp']:.2f} dBFS (<= -1.5)"
    )
    return final_stats


def main() -> int:
    ap = argparse.ArgumentParser(description="Build broadcast 48kHz master audio & pixel-locked subtitles.")
    ap.add_argument("--rebuild-all", action="store_true", help="Rebuild voice, subtitles, SFX, BGM & master WAV")
    ap.add_argument("--mix-only", action="store_true", help="Re-mix existing stems only")
    ap.add_argument("--keep-stems", action="store_true", help="Keep intermediate stem WAVs for inspection")
    args = ap.parse_args()

    out_dir = EP_DIR / "audio" / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_wav = out_dir / "voice_stem.wav"
    sfx_wav = out_dir / "sfx_stem.wav"
    bgm_wav = out_dir / "bgm_stem.wav"
    master_wav = out_dir / "master_audio.wav"

    manifest: dict[str, Any] | None = None
    if args.rebuild_all or not args.mix_only or not voice_wav.is_file():
        print("[Audio 1/5] Synthesizing Native US Voiceover (en-US-BrianNeural)...")
        manifest = gen_voice.build_voice_stem(EP_DIR)
        print("[Audio 2/5] Building Pixel-Locked @zackdfilms Subtitles (subtitles.ass / .srt)...")
        gen_subtitles.build_subtitles(manifest=manifest)
        print("[Audio 3/5] Designing Hybrid CC0 + 3-Layer Hollywood Foley SFX...")
        sfx_wav = gen_sfx.build_sfx_stem()
        print("[Audio 4/5] Composing F-Minor 3-Act Tactical Score + 350ms Climax Silence Drop...")
        bgm_wav = gen_bgm.build_bgm_stem()

    print("[Audio 5/5] Mixing (-9.5 dB sidechain) & Mastering (-14.0 LUFS / <= -1.5 dBFS)...")
    final_stats = _mix_and_master(voice_wav, sfx_wav, bgm_wav, master_wav)

    if not args.keep_stems:
        for stem in (voice_wav, sfx_wav, bgm_wav):
            stem.unlink(missing_ok=True)

    ok_lufs = abs(final_stats["input_i"] - (-14.0)) <= 0.15
    ok_tp = final_stats["input_tp"] <= -1.50
    if not (ok_lufs and ok_tp):
        print(f"[WARN] Loudness margin check: {final_stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
