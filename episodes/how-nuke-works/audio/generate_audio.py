#!/usr/bin/env python3
"""generate_audio.py — V5 Theatrical Master Audio Orchestrator (`-14.0 ± 0.15 LUFS`, `<= -1.5 dBFS`, <= 150 lines)."""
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
SUBS_ASS = AUDIO_DIR.parent / "subtitles" / "subtitles.ass"
SR = 48000

for p in (str(AUDIO_DIR), str(AUDIO_DIR.parent / "src"), str(AUDIO_DIR.parents[2] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import gen_bgm  # noqa: E402
import gen_sfx  # noqa: E402
import gen_subtitles  # noqa: E402
import gen_voice  # noqa: E402
import nuke_contract as C  # noqa: E402
from studio_audio_dsp import audit_voice_manifest_overlaps  # noqa: E402


def _read_stereo(path: Path, n_tot: int) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        arr = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)
    out = np.zeros((n_tot, 2), dtype=np.float32)
    out[: min(n_tot, arr.shape[0])] = arr[: min(n_tot, arr.shape[0])]
    return out


def _sidechain_duck(voice_mono: np.ndarray, depth_db: float = -6.2, atk_ms: float = 35.0, rel_ms: float = 220.0) -> np.ndarray:
    """Fast-attack / smooth-release RMS sidechain follower so orchestra blooms in every micro-pause."""
    hop = int(0.005 * SR)
    n_tot = voice_mono.size
    n_blk = (n_tot + hop - 1) // hop
    rms = np.sqrt(np.mean(np.pad(voice_mono, (0, n_blk * hop - n_tot)).reshape(n_blk, hop) ** 2, axis=1) + 1e-12)
    gate = np.clip((rms - 0.011) / 0.040, 0.0, 1.0)
    a_atk, a_rel = 1.0 - float(np.exp(-0.005 / max(1e-3, atk_ms * 1e-3))), 1.0 - float(np.exp(-0.005 / max(1e-3, rel_ms * 1e-3)))
    env, cur = np.empty(n_blk, dtype=np.float32), 0.0
    for i, g in enumerate(gate):
        cur += (float(g) - cur) * (a_atk if g > cur else a_rel)
        env[i] = cur
    full = np.interp(np.arange(n_tot, dtype=np.float32), np.arange(n_blk, dtype=np.float32) * hop, env).astype(np.float32)
    return (1.0 - full * (1.0 - 10.0 ** (depth_db / 20.0))).astype(np.float32)


def _duck_sfx_midband(sfx: np.ndarray, voice_mono: np.ndarray, depth_db: float = -2.5) -> np.ndarray:
    """Duck only 900–3500 Hz vocal midband in SFX during speech; keep full sub-bass & impact punch."""
    b, a = butter(2, [900.0 / (SR * 0.5), 3500.0 / (SR * 0.5)], btype="band")
    duck_mid = _sidechain_duck(voice_mono, depth_db=depth_db, atk_ms=30.0, rel_ms=180.0)[:, None]
    mid = np.stack([filtfilt(b, a, sfx[:, 0]), filtfilt(b, a, sfx[:, 1])], axis=1).astype(np.float32)
    return (sfx - mid + mid * duck_mid).astype(np.float32)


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
    voice, sfx, bgm = _read_stereo(gen_voice.VOICE_WAV, n_tot), _read_stereo(gen_sfx.SFX_WAV, n_tot), _read_stereo(gen_bgm.BGM_WAV, n_tot)

    # Verify exact 350ms BGM climax vacuum silence before mixing
    s0, s1 = int(round(C.EV["bgm_silence_start"] / C.FPS * SR)), int(round(C.EV["bgm_resume"] / C.FPS * SR))
    sil_pk = float(np.max(np.abs(bgm[s0:s1])))
    if sil_pk > 1e-4:
        raise RuntimeError(f"BGM 350ms silence violated: peak={sil_pk:.5f}")

    bgm_duck = _sidechain_duck(voice[:, 0], depth_db=-6.2, atk_ms=35.0, rel_ms=220.0)[:, None]
    sfx_shaped = _duck_sfx_midband(sfx, voice[:, 0], depth_db=-2.5)
    mix = voice * 1.00 + sfx_shaped * 0.62 + bgm * 0.42 * bgm_duck
    abs_m = np.abs(mix)
    mix = np.where(abs_m <= 0.84, mix, np.sign(mix) * (0.84 + 0.14 * np.tanh((abs_m - 0.84) / 0.14))).astype(np.float32)

    pre_wav = OUT_DIR / "_pre_master.wav"
    with wave.open(str(pre_wav), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(mix * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    m1 = _measure_loudnorm(pre_wav)
    ln_af = (
        f"loudnorm=I=-14.0:TP=-1.6:LRA=9.0:measured_I={m1['input_i']:.2f}:measured_TP={m1['input_tp']:.2f}:"
        f"measured_LRA={m1['input_lra']:.2f}:measured_thresh={m1['input_thresh']:.2f}:offset={m1['target_offset']:.2f}:linear=true"
    )
    subprocess.run(["ffmpeg", "-y", "-i", str(pre_wav), "-af", ln_af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(MASTER_WAV), "-loglevel", "error"], check=True)
    m2 = _measure_loudnorm(MASTER_WAV)
    if abs(m2["input_i"] - (-14.0)) > 0.08 or m2["input_tp"] > -1.52:
        trim_db = -14.0 - m2["input_i"]
        af_trim = f"volume={trim_db:.2f}dB,alimiter=limit=-1.65dB:attack=1.5:release=35:level=false"
        subprocess.run(["ffmpeg", "-y", "-i", str(MASTER_WAV), "-af", af_trim, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(pre_wav), "-loglevel", "error"], check=True)
        pre_wav.replace(MASTER_WAV)
        m2 = _measure_loudnorm(MASTER_WAV)
    pre_wav.unlink(missing_ok=True)
    print(f"[Master V5] {MASTER_WAV.name}: I={m2['input_i']:.2f} LUFS (target -14.0), TP={m2['input_tp']:.2f} dBFS (<= -1.5), BGM_sil_pk={sil_pk:.5f}", flush=True)
    return m2


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild-all", action="store_true")
    ap.add_argument("--clean-stems", action="store_true")
    args = ap.parse_args()
    if not gen_voice.VOICE_WAV.is_file():
        orig_manifest = gen_voice.MANIFEST_JSON.read_bytes() if gen_voice.MANIFEST_JSON.is_file() else None
        gen_voice.generate_voice()
        if orig_manifest is not None:
            gen_voice.MANIFEST_JSON.write_bytes(orig_manifest)
    if not SUBS_ASS.is_file():
        gen_subtitles.generate_subtitles()
    audit = audit_voice_manifest_overlaps(gen_voice.MANIFEST_JSON, ev_dict=C.EV, fps=C.FPS, max_atempo=1.12)
    print(f"[Voice Audit] passed={audit['passed']} issues={audit.get('issues', [])}", flush=True)
    if not audit["passed"]:
        raise RuntimeError(f"Voice audit failed: {audit}")
    gen_sfx.generate_sfx()
    gen_bgm.generate_bgm()
    master_mix()
    if args.clean_stems:
        for stem in (gen_voice.VOICE_WAV, gen_sfx.SFX_WAV, gen_bgm.BGM_WAV):
            stem.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
