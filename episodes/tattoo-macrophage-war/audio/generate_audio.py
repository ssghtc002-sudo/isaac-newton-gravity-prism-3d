"""
generate_audio.py — Master 48 kHz Broadcast Audio Orchestrator for `tattoo-macrophage-war`.
Runs `gen_voice`, `gen_subtitles`, `gen_sfx`, `gen_bgm`, applies -3.5 dB vocal-pocket EQ
(1.2 kHz, Q=1.1) + smooth -9.5 dB RMS sidechain ducking on BGM, enforces climax mute, and
masters via 2-pass FFmpeg loudnorm (`I=-14.0:TP=-1.5:LRA=7.0`) -> `audio/output/master_audio.wav`.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter, sosfilt, sosfiltfilt

AUDIO_DIR = Path(__file__).resolve().parent
EP_DIR = AUDIO_DIR.parent
for _p in (EP_DIR / "src", EP_DIR.parents[1] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_audio_dsp  # noqa: E402
import tmw_contract as C  # noqa: E402

SR = 48000
N_SAMPLES = int(round(float(C.DURATION_S) * SR))
TARGET_LUFS, LUFS_TOL, MAX_TP_DBFS = -14.0, 0.15, -1.50
LOUDNORM_BASE = "loudnorm=I=-14.0:TP=-1.5:LRA=7.0"


def _load_stereo_exact(path: Path) -> np.ndarray:
    if not path.is_file():
        raise FileNotFoundError(f"Missing audio stem: {path}")
    sr, raw = wavfile.read(str(path))
    if np.issubdtype(raw.dtype, np.integer):
        data = raw.astype(np.float32) / float(np.iinfo(raw.dtype).max)
    else:
        data = raw.astype(np.float32)
    if data.ndim == 1:
        data = data[:, None]
    data = np.repeat(data, 2, axis=1) if data.shape[1] == 1 else data[:, :2]
    if sr != SR:
        ox = np.linspace(0.0, 1.0, data.shape[0])
        nx = np.linspace(0.0, 1.0, int(round(data.shape[0] * SR / float(sr))))
        data = np.stack([np.interp(nx, ox, data[:, c]) for c in range(2)], axis=1).astype(np.float32)
    out = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    n = min(N_SAMPLES, data.shape[0])
    out[:n] = data[:n]
    return out


def _apply_peaking_eq(audio: np.ndarray, f0_hz: float = 1200.0, q: float = 1.1, gain_db: float = -3.5) -> np.ndarray:
    """RBJ peaking biquad (-3.5 dB vocal-pocket cut around 1.2 kHz, Q=1.1)."""
    a_amp = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * f0_hz / float(SR)
    alpha, cw0 = math.sin(w0) / (2.0 * q), math.cos(w0)
    b = np.array([1.0 + alpha * a_amp, -2.0 * cw0, 1.0 - alpha * a_amp], dtype=np.float64)
    a = np.array([1.0 + alpha / a_amp, -2.0 * cw0, 1.0 - alpha / a_amp], dtype=np.float64)
    return lfilter(b / a[0], a / a[0], audio, axis=0).astype(np.float32)


def _rms_sidechain_gain(voice: np.ndarray, duck_db: float = -9.5) -> np.ndarray:
    """Smooth -9.5 dB RMS sidechain ducking gain curve driven by active narration."""
    mono = np.mean(voice, axis=1).astype(np.float32)
    sq_lp = np.maximum(sosfiltfilt(butter(2, 12.0, btype="low", fs=SR, output="sos"), mono * mono), 0.0)
    rms = np.sqrt(sq_lp).astype(np.float32)
    act = np.clip((rms - 0.008) / 0.038, 0.0, 1.0)
    act = np.clip(sosfiltfilt(butter(2, 5.5, btype="low", fs=SR, output="sos"), act), 0.0, 1.0)
    return (1.0 - act * (1.0 - 10.0 ** (duck_db / 20.0))).astype(np.float32)


def _measure_loudnorm(wav_path: Path) -> dict[str, float]:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(wav_path), "-af", f"{LOUDNORM_BASE}:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.DOTALL)
    if not m:
        raise RuntimeError(f"Failed to parse loudnorm JSON:\n{res.stderr[-500:]}")
    info = json.loads(m.group(0))
    return {k: float(info[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}


def _ffmpeg_filter(src: Path, dst: Path, af: str) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", af,
         "-ar", str(SR), "-ac", "2", "-t", f"{C.DURATION_S:.3f}", "-c:a", "pcm_s16le", str(dst)],
        check=True,
    )


def _mix_and_master(voice_wav: Path, sfx_wav: Path, bgm_wav: Path, out_wav: Path) -> dict[str, float]:
    voice, sfx, bgm = _load_stereo_exact(voice_wav), _load_stereo_exact(sfx_wav), _load_stereo_exact(bgm_wav)
    bgm_proc = _apply_peaking_eq(bgm, 1200.0, 1.1, -3.5) * _rms_sidechain_gain(voice, -9.5)[:, None]

    s0 = int(round((C.EV["bgm_silence_start"] / float(C.FPS)) * SR))
    s1 = int(round((C.EV["bgm_resume"] / float(C.FPS)) * SR))
    fade = int(round(0.010 * SR))
    if fade <= s0 < s1 <= N_SAMPLES - fade:
        bgm_proc[s0:s1] = 0.0
        bgm_proc[s0 - fade : s0] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
        bgm_proc[s1 : s1 + fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]

    mix = sosfilt(
        butter(2, 28.0, btype="high", fs=SR, output="sos"),
        1.15 * voice + 0.78 * sfx + 0.32 * bgm_proc,
        axis=0,
    ).astype(np.float32)
    edge = int(round(0.015 * SR))
    mix[:edge] *= np.linspace(0.0, 1.0, edge, dtype=np.float32)[:, None]
    mix[-edge:] *= np.linspace(1.0, 0.0, edge, dtype=np.float32)[:, None]
    if (peak := float(np.max(np.abs(mix)))) > 0.92:
        mix *= 0.92 / peak

    pre_wav = out_wav.with_name("_premaster_mix.wav")
    wavfile.write(str(pre_wav), SR, mix.astype(np.float32))

    # 2-pass FFmpeg loudnorm (I=-14.0:TP=-1.5:LRA=7.0)
    m1 = _measure_loudnorm(pre_wav)
    af_p2 = (
        f"{LOUDNORM_BASE}:measured_I={m1['input_i']:.2f}:measured_TP={m1['input_tp']:.2f}"
        f":measured_LRA={m1['input_lra']:.2f}:measured_thresh={m1['input_thresh']:.2f}"
        f":offset={m1['target_offset']:.2f}:linear=true:print_format=summary"
    )
    _ffmpeg_filter(pre_wav, out_wav, af_p2)
    final = _measure_loudnorm(out_wav)
    for attempt in range(2):
        if abs(final["input_i"] - TARGET_LUFS) <= 0.12 and final["input_tp"] <= MAX_TP_DBFS:
            break
        trim_db, lim = TARGET_LUFS - final["input_i"], max(0.74, 0.82 - 0.03 * attempt)
        tmp = out_wav.with_name("_trim_master.wav")
        _ffmpeg_filter(
            out_wav, tmp,
            f"volume={trim_db:+.2f}dB,aresample=192000,alimiter=level=false:limit={lim:.3f}:attack=2:release=45:latency=true,aresample=48000",
        )
        tmp.replace(out_wav)
        final = _measure_loudnorm(out_wav)
    pre_wav.unlink(missing_ok=True)
    return {"LUFS": final["input_i"], "true_peak_dbfs": final["input_tp"]}


def main() -> int:
    ap = argparse.ArgumentParser(description="Build 48 kHz broadcast master audio for tattoo-macrophage-war.")
    ap.add_argument("--rebuild-all", action="store_true", help="Rebuild voice, subtitles, SFX, BGM & master WAV")
    ap.add_argument("--mix-only", action="store_true", help="Mix & master existing stems only")
    ap.add_argument("--keep-stems", action="store_true", help="Keep intermediate stem WAV files")
    args = ap.parse_args()

    out_dir = EP_DIR / "audio" / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_wav, sfx_wav, bgm_wav = out_dir / "voice_stem.wav", out_dir / "sfx_stem.wav", out_dir / "bgm_stem.wav"
    master_wav, manifest_path = out_dir / "master_audio.wav", out_dir / "voice_manifest.json"
    if not args.mix_only:
        for script, target in (
            ("gen_voice.py", voice_wav), ("gen_subtitles.py", EP_DIR / "subtitles" / "subtitles.ass"),
            ("gen_sfx.py", sfx_wav), ("gen_bgm.py", bgm_wav),
        ):
            if args.rebuild_all or not target.is_file():
                subprocess.run([sys.executable, str(AUDIO_DIR / script)], cwd=str(EP_DIR), check=True)

    res = _mix_and_master(voice_wav, sfx_wav, bgm_wav, master_wav)
    ok_master = abs(res["LUFS"] - TARGET_LUFS) <= LUFS_TOL and res["true_peak_dbfs"] <= MAX_TP_DBFS
    print(f"[Master] {master_wav.name}: LUFS={res['LUFS']:.2f} (target -14.0±0.15), true_peak_dbfs={res['true_peak_dbfs']:.2f} dBFS")

    audit: dict[str, Any] = {"passed": True, "issues": [], "warnings": []}
    if manifest_path.is_file():
        audit = studio_audio_dsp.audit_voice_manifest_overlaps(manifest_path, ev_dict=C.EV, fps=C.FPS)
        print(f"[Manifest Audit] passed={audit['passed']} segments={audit['segment_count']} issues={len(audit['issues'])} warnings={len(audit['warnings'])}")
        for msg in audit["issues"] + audit["warnings"]:
            print(f"  - {msg}")

    if not args.keep_stems:
        for p in (voice_wav, sfx_wav, bgm_wav):
            p.unlink(missing_ok=True)
    return 0 if (ok_master and audit["passed"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
