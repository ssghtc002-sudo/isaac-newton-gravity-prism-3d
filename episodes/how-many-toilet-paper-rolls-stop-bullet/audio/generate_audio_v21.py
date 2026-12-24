#!/usr/bin/env python3
"""generate_audio_v21.py — S3-11 V21 Master Audio Orchestrator (`master_zackd_mix`, exact 24.0000s, <= 340 lines)."""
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
MASTER_WAV = OUT_DIR / "master_audio_v21.wav"

for _p in (str(AUDIO_DIR), str(AUDIO_DIR.parent / "src"), str(AUDIO_DIR.parents[2] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_bgm_v21  # noqa: E402
import gen_sfx_v21  # noqa: E402
import gen_subtitles_v21  # noqa: E402
import gen_voice_v21 as V  # noqa: E402
from studio_audio_dsp import audit_voice_manifest_overlaps  # noqa: E402
from studio_sfx_engine import SR, audit_sfx_script, master_zackd_mix  # noqa: E402


def _measure_loudness(wav_path: Path) -> dict[str, float]:
    res = subprocess.run(
        ["ffmpeg", "-i", str(wav_path), "-af", "loudnorm=I=-14.0:TP=-1.6:LRA=9.0:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    hit = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.S)
    if not hit:
        raise RuntimeError(f"Could not parse loudnorm JSON:\n{res.stderr[-300:]}")
    d = json.loads(hit.group(0))
    return {k: float(d[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}


def _finalize_master_windows(wav_path: Path) -> dict[str, float]:
    """Enforce exact 24.0000s length, 0.00000 silence across f1005..1023 (16.75..17.05s) & clean outro fade."""
    n_tot = int(round(V.DURATION_S * SR))
    with wave.open(str(wav_path), "rb") as wf:
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    stereo = raw.reshape(-1, 2)
    if len(stereo) < n_tot:
        stereo = np.pad(stereo, ((0, n_tot - len(stereo)), (0, 0)), mode="constant")
    else:
        stereo = stereo[:n_tot].copy()

    # Enforce absolute 0.000000 silence across 16.7500..17.0500s (f1005..1023)
    s0 = int(round((V.EV_V21["bgm_silence_start"] / float(V.FPS)) * SR))
    s1 = int(round((V.EV_V21["bgm_resume"] / float(V.FPS)) * SR))
    ramp = int(round(0.004 * SR))
    if s0 > ramp:
        stereo[s0 - ramp : s0] *= np.linspace(1.0, 0.0, ramp, dtype=np.float32)[:, None]
    stereo[s0:s1] = 0.0

    # Clean 95ms outro fade after 23.80..23.85s comedic sting
    n_fo = int(round(0.095 * SR))
    stereo[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]

    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    sil_pk = float(np.max(np.abs(stereo[s0:s1])))
    h0, h1 = int(round(0.01 * SR)), int(round(0.42 * SR))
    hook_rms = float(np.sqrt(np.mean(stereo[h0:h1] ** 2) + 1e-12))
    hook_pk = float(np.max(np.abs(stereo[h0:h1])))
    g2_t = float(V.EV_V21["shot2_fire"]) / float(V.FPS)
    g0, g1 = int(round(g2_t * SR)), int(round((g2_t + 0.22) * SR))
    gun2_rms = float(np.sqrt(np.mean(stereo[g0:g1] ** 2) + 1e-12))
    hb0, hb1 = s1, min(n_tot, s1 + int(round(0.24 * SR)))
    hb_pk = float(np.max(np.abs(stereo[hb0:hb1])))
    cb0, cb1 = int(round(20.80 * SR)), int(round(21.12 * SR))
    cb_pk = float(np.max(np.abs(stereo[cb0:cb1])))
    return {
        "duration_s": len(stereo) / float(SR),
        "master_silence_peak": sil_pk,
        "hook_rms_db": round(float(20.0 * np.log10(hook_rms)), 2),
        "hook_peak_db": round(float(20.0 * np.log10(hook_pk + 1e-12)), 2),
        "gun2_rms_db": round(float(20.0 * np.log10(gun2_rms)), 2),
        "heartbeat_peak_db": round(float(20.0 * np.log10(hb_pk + 1e-12)), 2),
        "cardboard_peak_db": round(float(20.0 * np.log10(cb_pk + 1e-12)), 2),
    }


def master_mix(keep_stems: bool = False) -> dict[str, float]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sfx_audit = audit_sfx_script(AUDIO_DIR / "gen_sfx_v21.py")
    if not sfx_audit["passed"]:
        raise RuntimeError(f"V21 SFX real-Foley audit failed: {sfx_audit['issues']}")

    m = master_zackd_mix(
        voice=V.VOICE_WAV,
        sfx=gen_sfx_v21.SFX_WAV,
        bgm=gen_bgm_v21.BGM_WAV,
        ev_dict=V.EV_V21,
        fps=V.FPS,
        duration_s=V.DURATION_S,
        out_wav=MASTER_WAV,
        sfx_gain=0.90,
        bgm_gain=0.20,
        voice_gain=1.15,
        sfx_speech_duck_db=-7.5,
    )
    win = _finalize_master_windows(MASTER_WAV)
    loud = _measure_loudness(MASTER_WAV)
    m.update(win)
    m.update(loud)

    v_audit = audit_voice_manifest_overlaps(V.MANIFEST_JSON, min_gap_ms=40.0, max_atempo=1.18)
    if not v_audit["passed"]:
        raise RuntimeError(f"V21 voice manifest audit failed: {v_audit['issues']}")
    if abs(m["duration_s"] - V.DURATION_S) > 1e-4:
        raise RuntimeError(f"Master duration mismatch: {m['duration_s']:.6f}s != {V.DURATION_S:.4f}s")
    if abs(m["input_i"] - (-14.0)) > 0.15 or m["input_tp"] > -1.5:
        raise RuntimeError(f"Master loudness out of spec: I={m['input_i']:.2f} LUFS, TP={m['input_tp']:.2f} dBFS")
    if m["master_silence_peak"] != 0.0:
        raise RuntimeError(f"Master silence window non-zero: {m['master_silence_peak']:.6f}")
    if m.get("vo_sfx_snr_db", 0.0) < 6.0:
        raise RuntimeError(f"VO-over-SFX SNR below +6.0 dB spec: {m.get('vo_sfx_snr_db', 0.0):.2f} dB")

    print(
        f"[MasterV21] {MASTER_WAV.name}: dur={m['duration_s']:.4f}s, "
        f"I={m['input_i']:.2f} LUFS (-14.0+/-0.15), TP={m['input_tp']:.2f} dBFS (<=-1.5), "
        f"VO_SNR={m['vo_sfx_snr_db']:+.2f} dB (>=+6.0), "
        f"hook={m['hook_rms_db']:+.2f} dBFS (pk={m['hook_peak_db']:+.2f}), "
        f"gun2={m['gun2_rms_db']:+.2f} dBFS, hb_pk={m['heartbeat_peak_db']:+.2f} dBFS, "
        f"cardboard_pk={m['cardboard_peak_db']:+.2f} dBFS, "
        f"sil_pk={m['master_silence_peak']:.6f} ({m['bgm_silence_ms']:.0f}ms)",
        flush=True,
    )
    if not keep_stems:
        for stem in OUT_DIR.glob("*_stem.wav"):
            stem.unlink(missing_ok=True)
    return m


def main() -> None:
    ap = argparse.ArgumentParser(description="Build S3-11 V21 audio stems, subtitles_v21.ass & mastered 48kHz WAV.")
    ap.add_argument("--rebuild-all", action="store_true", help="Force rebuild BGM OGG + all stems + master WAV.")
    ap.add_argument("--sfx-only", action="store_true", help="Rebuild SFX stem only (preserves voice & BGM).")
    ap.add_argument("--mix-only", action="store_true", help="Skip stem generation and run master mix only.")
    ap.add_argument("--keep-stems", action="store_true", help="Keep temporary *_stem.wav files after mastering.")
    args = ap.parse_args()
    if args.sfx_only:
        gen_sfx_v21.generate_sfx()
        if not V.VOICE_WAV.is_file():
            saved = V.MANIFEST_JSON.read_bytes() if V.MANIFEST_JSON.is_file() else None
            V.generate_voice()
            if saved is not None:
                V.MANIFEST_JSON.write_bytes(saved)
        if not gen_bgm_v21.BGM_WAV.is_file():
            gen_bgm_v21.generate_bgm()
    elif not args.mix_only:
        V.generate_voice()
        gen_subtitles_v21.generate_subtitles()
        gen_sfx_v21.generate_sfx()
        gen_bgm_v21.generate_bgm(force_rebuild=args.rebuild_all)
    master_mix(keep_stems=args.keep_stems)


if __name__ == "__main__":
    main()
