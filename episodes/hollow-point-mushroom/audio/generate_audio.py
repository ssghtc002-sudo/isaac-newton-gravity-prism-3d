#!/usr/bin/env python3
"""generate_audio.py — Master Audio & Subtitle Orchestrator (`-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`, <= 185 lines)."""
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

import hollowpoint_contract as C  # noqa: E402
import gen_bgm  # noqa: E402
import gen_sfx  # noqa: E402
import gen_subtitles  # noqa: E402
import gen_voice  # noqa: E402


def _read_stereo(path: Path, n_tot: int) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 1:
        arr = np.stack([arr, arr], axis=1)
    else:
        arr = arr.reshape(-1, ch)[:, :2]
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

    # Verify & preserve exact 0.000000 digital BGM silence across bgm_silence_start..bgm_resume
    s0 = int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))
    s1 = int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))
    bgm_sil_pk = float(np.max(np.abs(bgm[s0:s1])))
    if bgm_sil_pk > 0.0:
        raise RuntimeError(f"BGM silence window {C.EV['bgm_silence_start']}..{C.EV['bgm_resume']} not silent: peak={bgm_sil_pk:.6f}")

    bgm_eq = _vocal_pocket_eq(bgm, depth=0.34)
    bgm_eq[s0:s1, :] = 0.0

    voice_mono = 0.5 * (voice[:, 0] + voice[:, 1])
    duck_bgm = _sidechain_duck(voice_mono, depth_db=-9.5)[:, None]
    duck_sfx = _sidechain_duck(voice_mono, depth_db=-3.2)[:, None]
    sfx_eq = _vocal_pocket_eq(sfx, depth=0.16)

    mix = voice * 1.00 + sfx_eq * 0.56 * duck_sfx + bgm_eq * 0.30 * duck_bgm
    mix = (np.tanh(mix * 1.16) / np.tanh(1.16)).astype(np.float32)
    pk = float(np.max(np.abs(mix))) or 1.0
    if pk > 0.88:
        mix *= 0.88 / pk
    if not np.isfinite(mix).all():
        raise RuntimeError("Non-finite values detected in master mix buffer")
    return _loudnorm_to_master(mix, bgm_sil_pk=bgm_sil_pk)


def _loudnorm_to_master(mix: np.ndarray, bgm_sil_pk: float = 0.0) -> dict[str, float]:
    pre_wav = OUT_DIR / "_pre_master.wav"
    _write_wav(pre_wav, mix)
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
    print(
        f"[Master] {MASTER_WAV.name}: dur={dur_s:.4f}s, I={m2['input_i']:.2f} LUFS (target -14.0 ± 0.15), "
        f"TP={m2['input_tp']:.2f} dBFS (<= -1.5), bgm_sil_pk={bgm_sil_pk:.6f}",
        flush=True,
    )
    if abs(dur_s - C.DURATION_S) > 0.001:
        raise RuntimeError(f"Master duration mismatch: {dur_s:.4f}s != {C.DURATION_S:.4f}s")
    if abs(m2["input_i"] - (-14.0)) > 0.15 or m2["input_tp"] > -1.5:
        raise RuntimeError(f"Master loudness out of spec: I={m2['input_i']:.2f} LUFS, TP={m2['input_tp']:.2f} dBFS")
    return m2


def master_mix_sfx_only() -> dict[str, float]:
    """Rebuild SFX stem & layer ragdoll floor-thud onto existing approved master without touching voiceover/manifest."""
    gen_sfx.generate_sfx()
    if gen_voice.VOICE_WAV.is_file():
        if not gen_bgm.BGM_WAV.is_file():
            gen_bgm.generate_bgm()
        return master_mix()
    n_tot = int(round(C.DURATION_S * SR))
    base = _read_stereo(MASTER_WAV, n_tot)
    thud = gen_sfx._ragdoll_floor_thud(np.random.default_rng(2026915))
    thud_buf = np.zeros((n_tot, 2), dtype=np.float32)
    t_s = C.EV["ragdoll_floor_thud"] / float(C.FPS)
    i0 = int(round(t_s * SR))
    m = min(len(thud), n_tot - i0)
    if m > 0:
        thud_buf[i0 : i0 + m] = (thud[:m] * 0.44).astype(np.float32)
    thud_eq = _vocal_pocket_eq(thud_buf, depth=0.18)
    mix = np.clip(base + thud_eq, -0.98, 0.98).astype(np.float32)
    print(f"[SFX-Only] Synced ragdoll floor-thud at f={C.EV['ragdoll_floor_thud']} ({t_s:.3f}s) preserving approved VO.", flush=True)
    return _loudnorm_to_master(mix, bgm_sil_pk=0.0)


def main() -> None:
    ap = argparse.ArgumentParser(description="Build all audio stems, subtitles, and mastered 48kHz WAV.")
    ap.add_argument("--rebuild-all", action="store_true", help="Rebuild voice, subtitles, sfx, bgm, and master WAV.")
    ap.add_argument("--mix-only", action="store_true", help="Skip stem generation and run master mix only.")
    ap.add_argument("--sfx-only", action="store_true", help="Rebuild ONLY SFX + master mix (preserve approved VO).")
    args = ap.parse_args()
    if args.sfx_only:
        master_mix_sfx_only()
        return
    if not args.mix_only:
        gen_voice.generate_voice()
        gen_subtitles.generate_subtitles()
        gen_sfx.generate_sfx()
        gen_bgm.generate_bgm()
    master_mix()


if __name__ == "__main__":
    main()
