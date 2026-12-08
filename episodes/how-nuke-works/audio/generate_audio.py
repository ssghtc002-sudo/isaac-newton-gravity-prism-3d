#!/usr/bin/env python3
"""generate_audio.py — Master Audio & Subtitle Orchestrator (`-14.0 ± 0.15 LUFS`, `<= -1.5 dBFS`, <= 150 lines)."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import wave
from pathlib import Path
import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
OUT_DIR = AUDIO_DIR / "output"
MASTER_WAV = OUT_DIR / "master_audio.wav"
SR = 48000

for p in (str(AUDIO_DIR), str(AUDIO_DIR.parent / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import gen_bgm  # noqa: E402
import gen_sfx  # noqa: E402
import gen_subtitles  # noqa: E402
import gen_voice  # noqa: E402
import nuke_contract as C  # noqa: E402


def _read_stereo(path: Path, n_tot: int) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    arr = arr.reshape(-1, 2)
    out = np.zeros((n_tot, 2), dtype=np.float32)
    n = min(n_tot, arr.shape[0])
    out[:n] = arr[:n]
    return out


def _sidechain_duck(voice_mono: np.ndarray, depth_db: float = -9.5) -> np.ndarray:
    win = int(0.090 * SR)
    kern = np.ones(win, dtype=np.float32) / win
    env = np.sqrt(np.convolve(voice_mono ** 2, kern, mode="same") + 1e-12)
    gate = np.clip((env - 0.012) / 0.045, 0.0, 1.0)
    gain_min = 10.0 ** (depth_db / 20.0)
    return (1.0 - gate * (1.0 - gain_min)).astype(np.float32)


def _measure_loudnorm(wav_path: Path) -> dict[str, float]:
    res = subprocess.run(
        ["ffmpeg", "-i", str(wav_path), "-af", "loudnorm=I=-14:TP=-1.6:LRA=9:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.S)
    if not m:
        raise RuntimeError(f"Could not parse loudnorm JSON:\n{res.stderr[-400:]}")
    d = json.loads(m.group(0))
    return {k: float(d[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}


def master_mix() -> dict[str, float]:
    n_tot = int(round(C.DURATION_S * SR))
    voice = _read_stereo(gen_voice.VOICE_WAV, n_tot)
    sfx = _read_stereo(gen_sfx.SFX_WAV, n_tot)
    bgm = _read_stereo(gen_bgm.BGM_WAV, n_tot)

    duck = _sidechain_duck(voice[:, 0], depth_db=-9.5)[:, None]
    mix = voice * 1.00 + sfx * 0.44 + bgm * 0.28 * duck
    pk = float(np.max(np.abs(mix))) or 1.0
    if pk > 0.90:
        mix *= 0.90 / pk

    pre_wav = OUT_DIR / "_pre_master.wav"
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(pre_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    # Two-pass EBU R128 loudness normalization to exact -14.0 LUFS / <= -1.6 dBFS true peak
    m1 = _measure_loudnorm(pre_wav)
    ln_filter = (
        f"loudnorm=I=-14.0:TP=-1.6:LRA=9.0:measured_I={m1['input_i']:.2f}:"
        f"measured_TP={m1['input_tp']:.2f}:measured_LRA={m1['input_lra']:.2f}:"
        f"measured_thresh={m1['input_thresh']:.2f}:offset={m1['target_offset']:.2f}:linear=true"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(pre_wav), "-af", ln_filter, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(MASTER_WAV), "-loglevel", "error"],
        check=True,
    )
    pre_wav.unlink(missing_ok=True)
    m2 = _measure_loudnorm(MASTER_WAV)
    print(f"[Master] {MASTER_WAV.name}: I={m2['input_i']:.2f} LUFS (target -14.0), TP={m2['input_tp']:.2f} dBFS (<= -1.5)", flush=True)
    return m2


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild-all", action="store_true")
    ap.parse_args()
    gen_voice.generate_voice()
    gen_subtitles.generate_subtitles()
    gen_sfx.generate_sfx()
    gen_bgm.generate_bgm()
    master_mix()


if __name__ == "__main__":
    main()
