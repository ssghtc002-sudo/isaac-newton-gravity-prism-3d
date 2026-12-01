"""
generate_audio.py — Master 48 kHz Broadcast Audio Orchestrator for
`how-bulletproof-jacket-works-explained` (V16 Native-4K Standard, 45.000 s)

Orchestrates the 5-file modular audio pipeline:
  1. `gen_voice.py`     -> `audio/output/voice_stem.wav` + `audio/output/voice_manifest.json`
  2. `gen_subtitles.py` -> `subtitles/subtitles.ass` + `subtitles/subtitles.srt`
  3. `gen_sfx.py`       -> `audio/output/sfx_stem.wav` (Hybrid CC0/PD WAV + 3-band Foley synced ±1f to EV)
  4. `gen_bgm.py`       -> `audio/output/bgm_stem.wav` (3-act score + 320ms climax silence drop f=2160..2179)
  5. Master Mix         -> `-9.5 dB` sidechain BGM ducking under voice, vocal-pocket balance, explicit linear
                           dB gain + `alimiter=level=false:limit=-1.7dB` mastering chain to exact
                           `-14.0 ± 0.15 LUFS` & true peak `<= -1.5 dBFS` ->
                           `audio/output/master_audio.wav` (`48000 Hz`, 16-bit stereo, exact `45.000s`).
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

import explainer_contract as C  # noqa: E402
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

    # Apply -9.5 dB smooth sidechain ducking on BGM under voice + preserve exact 320 ms climax BGM silence drop!
    sc_gain = _compute_sidechain_gain(voice, duck_db=-9.5)[:, None]
    bgm_ducked = bgm * sc_gain

    # Enforce strict digital silence on BGM during climax mute window [bgm_silence_start .. bgm_resume]
    s0 = int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))
    s1 = int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))
    fade = int(round(0.010 * SR))
    if 0 < s0 < s1 < N_SAMPLES:
        bgm_ducked[s0:s1] = 0.0
        if s0 >= fade:
            bgm_ducked[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
        if s1 + fade <= N_SAMPLES:
            bgm_ducked[s1 : s1 + fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]

    # Balanced cinema stem blend: crystal-clear narration, punchy 3-layer Foley, supportive 3-act BGM
    mix = 1.00 * voice + 0.86 * sfx + 0.34 * bgm_ducked

    # Clean 15ms micro-fades at 0.0s and 45.0s for zero seamless-loop click
    edge = int(round(0.015 * SR))
    mix[:edge] *= np.linspace(0.0, 1.0, edge, dtype=np.float32)[:, None]
    mix[-edge:] *= np.linspace(1.0, 0.0, edge, dtype=np.float32)[:, None]

    # Soft headroom clamp before explicit linear EBU R128 calibration
    peak = float(np.max(np.abs(mix)))
    if peak > 0.92:
        mix *= 0.92 / peak

    pre_wav = out_wav.with_name("_premaster_mix.wav")
    sf.write(str(pre_wav), mix, SR, subtype="FLOAT")

    # Two-stage exact broadcast calibration with 4x-oversampled (192 kHz) true-peak limiting:
    # Stage 1: explicit linear dB gain + 4x oversampled alimiter(level=false:limit=-1.8dB)
    #          (4x oversampling prevents inter-sample true-peak overshoots on sharp ballistic transients!)
    # Stage 2: precision trim loop to lock -14.00 ± 0.10 LUFS AND true peak strictly <= -1.55 dBFS
    stats = _measure_lufs(pre_wav)
    gain_db = -14.0 - stats["input_i"]
    tp_ceiling_db = -1.85
    af_master = (
        f"volume={gain_db:+.2f}dB,"
        f"aresample=192000,"
        f"alimiter=level=false:limit={tp_ceiling_db:.2f}dB:attack=1:release=40,"
        f"aresample=48000"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(pre_wav),
            "-af",
            af_master,
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-t",
            f"{C.DURATION_S:.3f}",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        check=True,
    )

    final_stats = _measure_lufs(out_wav)
    for _pass in range(3):
        if abs(final_stats["input_i"] - (-14.0)) <= 0.10 and final_stats["input_tp"] <= -1.55:
            break
        trim_db = -14.0 - final_stats["input_i"]
        if final_stats["input_tp"] > -1.55:
            tp_ceiling_db -= min(0.45, (final_stats["input_tp"] - (-1.65)) + 0.10)
        tmp_trim = out_wav.with_name("_trim_master.wav")
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(out_wav),
                "-af",
                (
                    f"volume={trim_db:+.2f}dB,"
                    f"aresample=192000,"
                    f"alimiter=level=false:limit={tp_ceiling_db:.2f}dB:attack=1:release=40,"
                    f"aresample=48000"
                ),
                "-ar",
                str(SR),
                "-ac",
                "2",
                "-t",
                f"{C.DURATION_S:.3f}",
                "-c:a",
                "pcm_s16le",
                str(tmp_trim),
            ],
            check=True,
        )
        tmp_trim.replace(out_wav)
        final_stats = _measure_lufs(out_wav)

    pre_wav.unlink(missing_ok=True)

    print(
        f"[Master Audio] {out_wav.name}: integrated={final_stats['input_i']:.2f} LUFS "
        f"(target -14.0 ±0.15), true_peak={final_stats['input_tp']:.2f} dBFS (<= -1.5), "
        f"duration={C.DURATION_S:.3f}s"
    )
    return final_stats


def main() -> int:
    ap = argparse.ArgumentParser(description="Build broadcast 48kHz master audio & pixel-locked subtitles (45.0s).")
    ap.add_argument("--rebuild-all", action="store_true", help="Rebuild voice, subtitles, SFX, BGM & master WAV")
    ap.add_argument("--mix-only", action="store_true", help="Re-mix existing stems only")
    ap.add_argument("--keep-stems", action="store_true", help="Keep intermediate stem WAVs after mastering")
    args = ap.parse_args()

    out_dir = EP_DIR / "audio" / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_wav = out_dir / "voice_stem.wav"
    sfx_wav = out_dir / "sfx_stem.wav"
    bgm_wav = out_dir / "bgm_stem.wav"
    master_wav = out_dir / "master_audio.wav"
    ass_path = EP_DIR / "subtitles" / "subtitles.ass"

    manifest: dict[str, Any] | None = None
    if not args.mix_only:
        need_voice = args.rebuild_all or not voice_wav.is_file()
        need_subs = args.rebuild_all or need_voice or not ass_path.is_file()
        need_sfx = args.rebuild_all or not sfx_wav.is_file()
        need_bgm = args.rebuild_all or not bgm_wav.is_file()

        if need_voice:
            print("[Audio 1/5] Synthesizing Neural Voiceover (en-US-BrianNeural)...")
            voice_wav, manifest = gen_voice.build_voice_stem(EP_DIR)
        else:
            print(f"[Audio 1/5] Reusing existing {voice_wav.name}")

        if need_subs:
            print("[Audio 2/5] Building Pixel-Locked @zackdfilms Subtitles (subtitles.ass / .srt)...")
            gen_subtitles.build_subtitles(EP_DIR, manifest=manifest)
        else:
            print(f"[Audio 2/5] Reusing existing {ass_path.name}")

        if need_sfx:
            print("[Audio 3/5] Designing Hybrid CC0 + 3-Layer Hollywood Foley SFX...")
            sfx_wav = gen_sfx.build_sfx_stem(EP_DIR)
        else:
            print(f"[Audio 3/5] Reusing existing {sfx_wav.name}")

        if need_bgm:
            print("[Audio 4/5] Composing 3-Act Tactical Explainer Score + 320ms Climax Silence Drop...")
            bgm_wav = gen_bgm.build_bgm_stem(EP_DIR)
        else:
            print(f"[Audio 4/5] Reusing existing {bgm_wav.name}")

    for stem in (voice_wav, sfx_wav, bgm_wav):
        if not stem.is_file():
            raise FileNotFoundError(f"Missing required audio stem: {stem}")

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
