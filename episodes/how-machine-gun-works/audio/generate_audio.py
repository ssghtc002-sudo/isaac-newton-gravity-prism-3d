#!/usr/bin/env python3
"""generate_audio.py — Master Audio & Subtitle Orchestrator (`-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`)."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, filtfilt

AUDIO_DIR = Path(__file__).resolve().parent
OUT_DIR = AUDIO_DIR / "output"
MASTER_WAV = OUT_DIR / "master_audio.wav"
SR = 48000

for p in (str(AUDIO_DIR), str(AUDIO_DIR.parent / "src"), str(AUDIO_DIR.parents[2] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import gen_bgm  # noqa: E402
import gen_sfx  # noqa: E402
import gen_subtitles  # noqa: E402
import gen_voice  # noqa: E402
import mg_contract as C  # noqa: E402
from studio_audio_dsp import audit_voice_manifest_overlaps  # noqa: E402


def _read_stereo(path: Path, n_tot: int) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    arr = np.stack([arr, arr], axis=1) if ch == 1 else arr.reshape(-1, ch)[:, :2]
    out = np.zeros((n_tot, 2), dtype=np.float32)
    n = min(n_tot, arr.shape[0])
    out[:n] = arr[:n]
    return out


def _vocal_pocket_eq(stereo: np.ndarray, depth: float = 0.34) -> np.ndarray:
    """Gentle 250-3500 Hz vocal-pocket carve on backing tracks for crystal-clear speech."""
    nyq = SR * 0.5
    b, a = butter(2, [250.0 / nyq, 3500.0 / nyq], btype="band")
    carved = np.empty_like(stereo)
    for c in range(2):
        band = filtfilt(b, a, stereo[:, c]).astype(np.float32)
        carved[:, c] = stereo[:, c] - band * float(depth)
    return carved


def _sidechain_duck(voice_mono: np.ndarray, depth_db: float = -9.5) -> np.ndarray:
    """Smooth 90 ms RMS voice sidechain envelope (`-9.5 dB` ducking)."""
    win = int(round(0.090 * SR))
    kern = np.ones(win, dtype=np.float32) / float(win)
    env = np.sqrt(np.convolve(voice_mono ** 2, kern, mode="same") + 1e-12)
    gate = np.clip((env - 0.012) / 0.045, 0.0, 1.0)
    gain_min = 10.0 ** (depth_db / 20.0)
    return (1.0 - gate * (1.0 - gain_min)).astype(np.float32)


def _measure_loudnorm(wav_path: Path) -> dict[str, float]:
    res = subprocess.run(
        ["ffmpeg", "-i", str(wav_path), "-af", "loudnorm=I=-14.0:TP=-1.6:LRA=9.0:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.S)
    if not m:
        raise RuntimeError(f"Could not parse loudnorm JSON:\n{res.stderr[-400:]}")
    d = json.loads(m.group(0))
    return {k: float(d[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}


def _write_wav(path: Path, stereo: np.ndarray) -> None:
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def master_mix() -> dict[str, float]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    n_tot = int(round(C.DURATION_S * SR))
    voice = _read_stereo(gen_voice.VOICE_WAV, n_tot)
    sfx = _read_stereo(gen_sfx.SFX_WAV, n_tot)
    bgm = _read_stereo(gen_bgm.BGM_WAV, n_tot)

    # Audit & preserve bit-exact 0.00000 digital silence across bgm_silence_start..bgm_resume
    s0 = int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))
    s1 = int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))
    bgm_sil_pk = float(np.max(np.abs(bgm[s0:s1])))
    if bgm_sil_pk != 0.0:
        raise RuntimeError(f"BGM stem silence breach ({s0}..{s1}): peak={bgm_sil_pk:.6f}")

    bgm_eq = _vocal_pocket_eq(bgm, depth=0.34)
    bgm_eq[s0:s1, :] = 0.0

    voice_mono = 0.5 * (voice[:, 0] + voice[:, 1])
    duck_bgm = _sidechain_duck(voice_mono, depth_db=-9.5)[:, None]
    duck_sfx = _sidechain_duck(voice_mono, depth_db=-4.2)[:, None]
    sfx_eq = _vocal_pocket_eq(sfx, depth=0.22)

    mix = voice * 1.00 + sfx_eq * 0.52 * duck_sfx + bgm_eq * 0.30 * duck_bgm
    mix = (np.tanh(mix * 1.15) / np.tanh(1.15)).astype(np.float32)
    pk = float(np.max(np.abs(mix))) or 1.0
    if pk > 0.88:
        mix *= 0.88 / pk
    if not np.isfinite(mix).all():
        raise RuntimeError("Non-finite values detected in master mix buffer")

    pre_wav = OUT_DIR / "_pre_master.wav"
    _write_wav(pre_wav, mix)

    # Two-pass EBU R128 loudnorm targeting exact -14.0 ± 0.15 LUFS, TP <= -1.5 dBFS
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
    if abs(m2["input_i"] - (-14.0)) > 0.10 or m2["input_tp"] > -1.55:
        tmp_wav = OUT_DIR / "_trim_master.wav"
        MASTER_WAV.replace(tmp_wav)
        ln2 = (
            f"loudnorm=I=-14.0:TP=-1.65:LRA=9.0:measured_I={m2['input_i']:.2f}:"
            f"measured_TP={m2['input_tp']:.2f}:measured_LRA={m2['input_lra']:.2f}:"
            f"measured_thresh={m2['input_thresh']:.2f}:offset={m2['target_offset']:.2f}:linear=true"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(tmp_wav), "-af", ln2, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(MASTER_WAV), "-loglevel", "error"],
            check=True,
        )
        tmp_wav.unlink(missing_ok=True)
        m2 = _measure_loudnorm(MASTER_WAV)

    with wave.open(str(MASTER_WAV), "rb") as wf:
        dur_s = wf.getnframes() / float(wf.getframerate())

    audit = audit_voice_manifest_overlaps(gen_voice.MANIFEST_JSON, ev_dict=C.EV, fps=C.FPS, max_atempo=1.06)
    if not audit["passed"]:
        raise RuntimeError(f"Voice manifest audit failed: {audit['issues']}")

    print(
        f"[Master] {MASTER_WAV.name}: dur={dur_s:.4f}s, I={m2['input_i']:.2f} LUFS (target -14.0 ± 0.15), "
        f"TP={m2['input_tp']:.2f} dBFS (<= -1.5), bgm_sil_pk={bgm_sil_pk:.6f}, audit=PASSED",
        flush=True,
    )
    if abs(dur_s - C.DURATION_S) > 0.005:
        raise RuntimeError(f"Master duration mismatch: {dur_s:.4f}s != {C.DURATION_S:.4f}s")
    if abs(m2["input_i"] - (-14.0)) > 0.15 or m2["input_tp"] > -1.5:
        raise RuntimeError(f"Master loudness out of spec: I={m2['input_i']:.2f} LUFS, TP={m2['input_tp']:.2f} dBFS")
    return m2


def main() -> None:
    ap = argparse.ArgumentParser(description="Build all audio stems, subtitles, and mastered 48kHz WAV.")
    ap.add_argument("--rebuild-all", action="store_true", help="Rebuild voice, subtitles, sfx, bgm, and master WAV.")
    ap.add_argument("--mix-only", action="store_true", help="Skip stem generation and run master mix only.")
    ap.add_argument("--sfx-only", action="store_true", help="Rebuild ONLY sfx_stem.wav + master_audio.wav, preserving approved voice/BGM/subtitles.")
    args = ap.parse_args()
    if args.sfx_only:
        if not gen_voice.VOICE_WAV.is_file():
            orig_man = gen_voice.MANIFEST_JSON.read_bytes() if gen_voice.MANIFEST_JSON.is_file() else None
            gen_voice.generate_voice()
            if orig_man is not None:
                gen_voice.MANIFEST_JSON.write_bytes(orig_man)
        if not gen_bgm.BGM_WAV.is_file():
            gen_bgm.generate_bgm()
        gen_sfx.generate_sfx()
    elif not args.mix_only:
        gen_voice.generate_voice()
        gen_subtitles.generate_subtitles()
        gen_sfx.generate_sfx()
        gen_bgm.generate_bgm()
    master_mix()


if __name__ == "__main__":
    main()
