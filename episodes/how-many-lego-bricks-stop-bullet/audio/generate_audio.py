#!/usr/bin/env python3
"""generate_audio.py — S3-23 V7 Broadcast 4-Bus Cinema Audio Orchestrator & <2s QA Gate (21.60s, <= 140L)."""
from __future__ import annotations

import argparse, json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

AUDIO_DIR = Path(__file__).resolve().parent
OUT_DIR = AUDIO_DIR / "output"
MASTER_WAV = OUT_DIR / "master_audio.wav"
for _p in (str(AUDIO_DIR), str(AUDIO_DIR.parent / "src"), str(AUDIO_DIR.parents[2] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_bgm, gen_sfx, gen_subtitles, gen_voice as V  # noqa: E402
from studio_audio_dsp import audit_master_audio, audit_voice_manifest_overlaps, measure_ebur128  # noqa: E402
from studio_sfx_engine import SR, audit_sfx_script, master_zackd_mix  # noqa: E402
from studio_spatial_audio import zero_silence_window  # noqa: E402

try:
    import p23_contract as _C  # type: ignore[import-not-found]  # noqa: E402
except ImportError:
    _C = None  # type: ignore[assignment]

FPS = int(getattr(_C, "FPS", V.FPS))
TOTAL_FRAMES = int(getattr(_C, "TOTAL_FRAMES", V.TOTAL_FRAMES))
DURATION_S = float(getattr(_C, "DURATION_S", V.DURATION_S))
AUDIO_VERSION = str(getattr(_C, "AUDIO_VERSION", V.AUDIO_VERSION))
EV = {**V.EV, **dict(getattr(_C, "EV", {}))}


def _polish_vo_stem_v7(vo_wav: Path, t_sil0: float, t_res: float) -> np.ndarray:
    n_tot = int(round(DURATION_S * SR))
    af = (
        "highpass=f=80:p=2,equalizer=f=185:t=q:w=1.1:g=1.8,equalizer=f=300:t=q:w=1.8:g=-2.6,"
        "equalizer=f=3400:t=q:w=1.3:g=2.4,deesser=i=0.25:m=0.40:f=0.55:s=o,"
        "highshelf=f=10000:t=s:w=0.7:g=1.8,lowpass=f=11600:p=2,"
        "acompressor=threshold=-16dB:ratio=1.8:attack=20:release=140:knee=6dB:detection=rms:makeup=0.6dB,"
        "alimiter=limit=-1.5dB:attack=1.5:release=40:level=false"
    )
    with tempfile.TemporaryDirectory() as td:
        pol_p = Path(td) / "vo_pol_f32.wav"
        subprocess.run(["ffmpeg", "-y", "-i", str(vo_wav), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(pol_p), "-loglevel", "error"], check=True)
        _, arr = wavfile.read(str(pol_p))
    st = np.asarray(arr, dtype=np.float32)[:n_tot].copy()
    if len(st) < n_tot:
        st = np.pad(st, ((0, n_tot - len(st)), (0, 0)), mode="constant")
    bp = sosfilt(butter(2, [250.0, 4500.0], btype="bandpass", fs=SR, output="sos"), st, axis=0).astype(np.float32)
    er = np.zeros_like(st)
    for ms_l, ms_r, g in ((6.2, 7.8, 0.45), (11.4, 13.6, 0.30), (17.9, 20.4, 0.18), (24.8, 27.9, 0.10)):
        dl, dr = int(round(ms_l * 1e-3 * SR)), int(round(ms_r * 1e-3 * SR))
        if dl < n_tot: er[dl:, 0] += bp[: n_tot - dl, 0] * g
        if dr < n_tot: er[dr:, 1] += bp[: n_tot - dr, 1] * g
    out = (st + 0.038 * er).astype(np.float32)
    t_grid = np.arange(n_tot, dtype=np.float32) / float(SR)
    t_hs = float(EV["headshot_fire"]) / float(FPS)
    pts_t = np.array([0.0, 6.2, 9.2, 10.0, 15.5, 16.0, t_sil0, t_res, t_res + 0.8, t_hs, DURATION_S], dtype=np.float32)
    pts_db = np.array([1.4, 1.1, 1.2, -5.6, -5.4, 0.8, 1.4, 2.2, -2.6, -3.6, -3.6], dtype=np.float32)
    out *= (10.0 ** (np.interp(t_grid, pts_t, pts_db) / 20.0)).astype(np.float32)[:, None]
    zero_silence_window(out, 0.0, 0.475, fade_out_ms=0.0, fade_in_ms=4.0, sr=SR)
    zero_silence_window(out, t_sil0, t_res, fade_out_ms=4.0, fade_in_ms=4.0, sr=SR)
    zero_silence_window(out, t_hs - 0.010, DURATION_S, fade_out_ms=4.0, fade_in_ms=0.0, sr=SR)
    return out


def _manifest_current() -> bool:
    if not V.MANIFEST_JSON.is_file(): return False
    try:
        m = json.loads(V.MANIFEST_JSON.read_text(encoding="utf-8"))
        return int(m.get("total_frames", -1)) == TOTAL_FRAMES and abs(float(m.get("duration_s", -1.0)) - DURATION_S) < 1e-3 and str(m.get("audio_version", "")) == AUDIO_VERSION
    except Exception: return False

def _ensure_voice() -> Path:
    fresh = _manifest_current()
    if V.VOICE_WAV.is_file() and fresh: return V.VOICE_WAV
    saved = V.MANIFEST_JSON.read_bytes() if fresh else None
    V.generate_voice()
    if saved is not None: V.MANIFEST_JSON.write_bytes(saved)
    else: gen_subtitles.generate_subtitles()
    return V.VOICE_WAV

def _post_aac_tp(wav_path: Path) -> float:
    with tempfile.TemporaryDirectory() as td:
        aac_p = Path(td) / "check_320k.m4a"
        subprocess.run(["ffmpeg", "-y", "-i", str(wav_path), "-c:a", "aac", "-b:a", "320k", "-ar", str(SR), str(aac_p), "-loglevel", "error"], check=True)
        return round(float(measure_ebur128(aac_p)[1]), 2)


def master_mix(keep_stems: bool = False) -> dict[str, float]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sfx_audit = audit_sfx_script(AUDIO_DIR / "gen_sfx.py")
    if not sfx_audit["passed"]:
        raise RuntimeError(f"S3-23 V7 SFX audit failed: {sfx_audit['issues']}")
    t_sil0, t_hit, t_res = EV["bgm_silence_start"] / float(FPS), EV["bullet_stop"] / float(FPS), EV["bgm_resume"] / float(FPS)
    sil_win = (t_sil0, t_hit - 0.006)
    vo_pol = _polish_vo_stem_v7(_ensure_voice(), t_sil0, t_res)
    m = master_zackd_mix(
        voice=vo_pol, sfx=gen_sfx.SFX_WAV, bgm=gen_bgm.BGM_WAV, ev_dict=EV, fps=FPS,
        duration_s=DURATION_S, out_wav=MASTER_WAV, sfx_gain=0.64, bgm_gain=0.38, voice_gain=1.15,
        amb_bed=None, foley=gen_sfx.FOLEY_WAV, climax_sil=sil_win,
    )
    qa = audit_master_audio(MASTER_WAV, sfx_script_path=AUDIO_DIR / "gen_sfx.py", silence_window=sil_win, vo_stem=vo_pol, sfx_stem=gen_sfx.SFX_WAV, expected_duration_s=DURATION_S)
    tp_aac = _post_aac_tp(MASTER_WAV)
    v_aud = audit_voice_manifest_overlaps(V.MANIFEST_JSON, min_gap_ms=40.0, max_atempo=1.18)
    if not v_aud["passed"]: raise RuntimeError(f"S3-23 voice audit failed: {v_aud['issues']}")
    if not qa["passed"]: raise RuntimeError(f"S3-23 master QA failed: {qa['issues']} | {qa}")
    if tp_aac > -1.50: raise RuntimeError(f"Post-AAC TP out of spec: {tp_aac:.2f} dBTP")
    if m.get("bgm_silence_peak", 1.0) != 0.0: raise RuntimeError(f"BGM 300ms silence non-zero: {m['bgm_silence_peak']:.6f}")
    m.update(qa); m["tp_aac_dbtp"] = tp_aac
    print(f"[MasterP23-V7] {MASTER_WAV.name}: dur={qa['duration_s']:.2f}s | LUFS={qa['lufs']:.2f} | TP={qa['tp_dbtp']:.2f} (AAC={tp_aac:.2f}) | LRA={qa['lra_lu']:.2f} | Sil={qa['silence_max']:.5f} | SNR={m['vo_sfx_snr_db']:+.1f}dB | Synth={qa['synth_violations']}", flush=True)
    if not keep_stems:
        for stem in OUT_DIR.glob("*_stem.wav"): stem.unlink(missing_ok=True)
    return m


def main() -> None:
    ap = argparse.ArgumentParser(description="Build S3-23 V7 Pro Mixkit cinema audio & mastered 48kHz WAV.")
    ap.add_argument("--rebuild-all", action="store_true"); ap.add_argument("--sfx-only", action="store_true")
    ap.add_argument("--resynth-voice", action="store_true"); ap.add_argument("--mix-only", action="store_true")
    ap.add_argument("--keep-stems", action="store_true")
    args = ap.parse_args()
    if args.sfx_only:
        gen_sfx.generate_sfx(); _ensure_voice()
        if not gen_bgm.BGM_WAV.is_file() or not gen_bgm.CACHE_OGG.is_file(): gen_bgm.generate_bgm()
    elif not args.mix_only:
        if args.resynth_voice or not _manifest_current(): V.generate_voice(); gen_subtitles.generate_subtitles()
        else: _ensure_voice()
        gen_sfx.generate_sfx(); gen_bgm.generate_bgm(force_rebuild=args.rebuild_all)
    master_mix(keep_stems=args.keep_stems)


if __name__ == "__main__":
    main()
