"""
generate_audio.py — Master 48 kHz Broadcast Audio Orchestrator for `impossible-ai-chip` (V17).
Runs `gen_voice`, `gen_subtitles`, `gen_sfx`, `gen_bgm`, applies -9.5 dB vocal-pocket sidechain
ducking on BGM, preserves the 320 ms climax silence drop, and masters to -14.0 ± 0.15 LUFS
(true peak <= -1.5 dBFS) -> `audio/output/master_audio.wav` (48 kHz stereo 16-bit PCM).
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

import chip_contract as C  # noqa: E402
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
        old_x = np.linspace(0.0, 1.0, data.shape[0])
        new_x = np.linspace(0.0, 1.0, int(round(data.shape[0] * SR / float(sr))))
        data = np.stack([np.interp(new_x, old_x, data[:, ch]) for ch in range(2)], axis=1).astype(np.float32)
    out = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    n = min(N_SAMPLES, data.shape[0])
    out[:n] = data[:n]
    return out


def _sidechain_gain(voice: np.ndarray, duck_db: float = -9.5) -> np.ndarray:
    mono = np.mean(np.abs(voice), axis=1).astype(np.float32)
    env = np.clip(sosfiltfilt(butter(2, 12.0, btype="low", fs=SR, output="sos"), mono), 0.0, None)
    act = np.clip((env - 0.008) / 0.035, 0.0, 1.0)
    act = np.clip(sosfiltfilt(butter(2, 5.5, btype="low", fs=SR, output="sos"), act), 0.0, 1.0)
    duck_lin = 10.0 ** (duck_db / 20.0)
    return (1.0 - act * (1.0 - duck_lin)).astype(np.float32)


def _measure_lufs(wav_path: Path) -> dict[str, float]:
    cmd = ["ffmpeg", "-hide_banner", "-i", str(wav_path), "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.DOTALL)
    if not m:
        raise RuntimeError(f"Failed to parse loudnorm JSON:\n{res.stderr[-500:]}")
    info = json.loads(m.group(0))
    return {"input_i": float(info["input_i"]), "input_tp": float(info["input_tp"])}


def _mix_and_master(voice_wav: Path, sfx_wav: Path, bgm_wav: Path, out_wav: Path) -> dict[str, float]:
    voice = _load_stereo_exact(voice_wav)
    sfx = _load_stereo_exact(sfx_wav)
    bgm = _load_stereo_exact(bgm_wav)

    bgm_ducked = bgm * _sidechain_gain(voice, duck_db=-9.5)[:, None]
    s0 = int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))
    s1 = int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))
    fade = int(round(0.010 * SR))
    if 0 < s0 < s1 < N_SAMPLES:
        bgm_ducked[s0:s1] = 0.0
        bgm_ducked[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
        bgm_ducked[s1 : s1 + fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]

    mix = 1.00 * voice + 0.84 * sfx + 0.34 * bgm_ducked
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
    af = f"volume={gain_db:+.2f}dB,alimiter=level=false:limit=-2.1dB:attack=3:release=50"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(pre_wav), "-af", af, "-ar", str(SR), "-ac", "2", "-t", f"{C.DURATION_S:.3f}", "-c:a", "pcm_s16le", str(out_wav)], check=True)
    final = _measure_lufs(out_wav)
    if abs(final["input_i"] - (-14.0)) > 0.12 or final["input_tp"] > -1.55:
        trim_db = -14.0 - final["input_i"]
        tmp = out_wav.with_name("_trim_master.wav")
        af2 = f"volume={trim_db:+.2f}dB,alimiter=level=false:limit=-2.2dB:attack=2:release=40"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out_wav), "-af", af2, "-ar", str(SR), "-ac", "2", "-t", f"{C.DURATION_S:.3f}", "-c:a", "pcm_s16le", str(tmp)], check=True)
        tmp.replace(out_wav)
        final = _measure_lufs(out_wav)
    pre_wav.unlink(missing_ok=True)
    print(f"[Master] {out_wav.name}: {final['input_i']:.2f} LUFS (target -14.0±0.15), TP={final['input_tp']:.2f} dBFS")
    return final


def _run_step(mod: Any, fn_name: str) -> None:
    fn = getattr(mod, fn_name, None) or getattr(mod, "main", None)
    if fn is None:
        raise RuntimeError(f"Module {mod.__name__} missing {fn_name}() / main()")
    fn()


def main() -> int:
    ap = argparse.ArgumentParser(description="Build 48 kHz master audio & subtitles for impossible-ai-chip.")
    ap.add_argument("--rebuild-all", action="store_true", help="Rebuild voice, subtitles, SFX, BGM & master WAV")
    ap.add_argument("--mix-only", action="store_true", help="Re-mix existing stems only")
    ap.add_argument("--keep-stems", action="store_true", help="Keep intermediate stem WAVs")
    args = ap.parse_args()

    out_dir = EP_DIR / "audio" / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_wav, sfx_wav, bgm_wav = out_dir / "voice_stem.wav", out_dir / "sfx_stem.wav", out_dir / "bgm_stem.wav"
    master_wav = out_dir / "master_audio.wav"

    if not args.mix_only:
        if args.rebuild_all or not voice_wav.exists():
            _run_step(gen_voice, "generate_voice")
        if args.rebuild_all or not (EP_DIR / "subtitles" / "subtitles.ass").exists():
            _run_step(gen_subtitles, "generate_subtitles")
        if args.rebuild_all or not sfx_wav.exists():
            gen_sfx.generate_sfx(sfx_wav)
        if args.rebuild_all or not bgm_wav.exists():
            gen_bgm.generate_bgm(bgm_wav)

    _mix_and_master(voice_wav, sfx_wav, bgm_wav, master_wav)
    if not args.keep_stems:
        for p in (voice_wav, sfx_wav, bgm_wav):
            p.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
