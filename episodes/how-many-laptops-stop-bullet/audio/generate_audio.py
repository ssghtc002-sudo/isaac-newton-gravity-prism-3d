#!/usr/bin/env python3
"""generate_audio.py — S3-13 V6 Broadcast 4-Bus Cinema Audio Orchestrator & <2s QA Gate (<= 220 lines)."""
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

import gen_bgm  # noqa: E402
import gen_sfx  # noqa: E402
import gen_subtitles  # noqa: E402
import gen_voice as V  # noqa: E402
from studio_audio_dsp import audit_master_audio, audit_voice_manifest_overlaps  # noqa: E402
from studio_sfx_engine import SR, audit_sfx_script, master_zackd_mix  # noqa: E402
from studio_spatial_audio import zero_silence_window  # noqa: E402


def _polish_vo_stem_v6(vo_wav: Path, t_sil0: float, t_res: float) -> np.ndarray:
    """Non-destructive V6 broadcast VO polish + 5-act cinema contour (ZERO timestamp shift!)."""
    n_tot = int(round(V.DURATION_S * SR))
    af = (
        "highpass=f=80:p=2,"
        "equalizer=f=185:t=q:w=1.1:g=1.8,"
        "equalizer=f=300:t=q:w=1.8:g=-2.6,"
        "equalizer=f=3400:t=q:w=1.3:g=2.4,"
        "deesser=i=0.25:m=0.40:f=0.55:s=o,"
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

    # 3.8% dry 4-tap decorrelated studio ER (250-4500Hz BPF) for warm cinema glue
    bp = sosfilt(butter(2, [250.0, 4500.0], btype="bandpass", fs=SR, output="sos"), st, axis=0).astype(np.float32)
    er = np.zeros_like(st)
    for ms_l, ms_r, g in ((6.2, 7.8, 0.45), (11.4, 13.6, 0.30), (17.9, 20.4, 0.18), (24.8, 27.9, 0.10)):
        dl, dr = int(round(ms_l * 1e-3 * SR)), int(round(ms_r * 1e-3 * SR))
        if dl < n_tot: er[dl:, 0] += bp[: n_tot - dl, 0] * g
        if dr < n_tot: er[dr:, 1] += bp[: n_tot - dr, 1] * g
    out = (st + 0.038 * er).astype(np.float32)

    # Smooth V6 cinema dynamic contour: punchy hook/fire/climax, hushed X-ray (-7.2dB), quiet relief (-5.0dB) -> shocking headshot!
    t_grid = np.arange(n_tot, dtype=np.float32) / float(SR)
    pts_t = np.array([0.0, 3.2, 5.3, 7.8, 10.6, 10.9, 13.0, 13.45, 16.40, 17.50, 18.05, 18.42, 19.75, 20.00, 20.60, 21.80], dtype=np.float32)
    pts_db = np.array([2.4, 1.8, 0.8, 2.4, 2.2, -0.8, -0.8, -7.2, -7.0, -4.2, -0.8, 2.6, 2.2, -4.8, -5.2, -5.2], dtype=np.float32)
    out *= (10.0 ** (np.interp(t_grid, pts_t, pts_db) / 20.0)).astype(np.float32)[:, None]

    # Preserve exact speech-free zones (0..0.455s cold-open gunshot, 300ms climax silence, headshot_fire..end)
    t_hs = float(V.EV.get("headshot_fire", 1238)) / float(V.FPS)
    zero_silence_window(out, 0.0, 0.455, fade_out_ms=0.0, fade_in_ms=4.0, sr=SR)
    zero_silence_window(out, t_sil0, t_res, fade_out_ms=4.0, fade_in_ms=4.0, sr=SR)
    zero_silence_window(out, t_hs, V.DURATION_S, fade_out_ms=4.0, fade_in_ms=0.0, sr=SR)
    return out


def _manifest_matches_v6() -> bool:
    """Return True only when cached `voice_manifest.json` matches current V6 duration, frames & segment IDs."""
    if not V.MANIFEST_JSON.is_file():
        return False
    try:
        m = json.loads(V.MANIFEST_JSON.read_text(encoding="utf-8"))
        ids = [str(ln.get("id")) for ln in m.get("lines", [])]
        want = [str(seg["id"]) for seg in V.VOICE_SEGMENTS]
        return (
            abs(float(m.get("duration_s", 0.0)) - float(V.DURATION_S)) < 1e-3
            and int(m.get("total_frames", 0)) == int(V.TOTAL_FRAMES)
            and ids == want
        )
    except Exception:
        return False


def _ensure_voice_current() -> Path:
    """Ensure `voice_stem.wav` + `voice_manifest.json` match V6 21.80s (NEVER reuse stale 24s manifest!)."""
    if _manifest_matches_v6():
        if V.VOICE_WAV.is_file():
            return V.VOICE_WAV
        saved = V.MANIFEST_JSON.read_bytes()
        V.generate_voice()
        V.MANIFEST_JSON.write_bytes(saved)
        return V.VOICE_WAV
    V.generate_voice()
    gen_subtitles.generate_subtitles()
    return V.VOICE_WAV


def master_mix(keep_stems: bool = False) -> dict[str, float]:
    """Run V6 4-bus cinema master + <2s `audit_master_audio()` broadcast QA gate."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sfx_audit = audit_sfx_script(AUDIO_DIR / "gen_sfx.py")
    if not sfx_audit["passed"]:
        raise RuntimeError(f"S3-13 V6 SFX real-Foley audit failed: {sfx_audit['issues']}")

    t_sil0 = float(V.EV.get("bgm_silence_start", 1086)) / float(V.FPS)
    t_hit = float(V.EV.get("bullet_stop", 1098)) / float(V.FPS)
    t_res = float(V.EV.get("bgm_resume", 1104)) / float(V.FPS)
    sil_win = (t_sil0, t_hit - 0.006)  # 18.1000..18.2940s pure master breath right into f1098!

    vo_pol = _polish_vo_stem_v6(_ensure_voice_current(), t_sil0, t_res)
    m = master_zackd_mix(
        voice=vo_pol,
        sfx=gen_sfx.SFX_WAV,
        bgm=gen_bgm.BGM_WAV,
        ev_dict=V.EV,
        fps=V.FPS,
        duration_s=V.DURATION_S,
        out_wav=MASTER_WAV,
        sfx_gain=0.86,
        bgm_gain=0.22,
        voice_gain=1.15,
        amb_bed=gen_sfx.AMB_WAV,
        foley=gen_sfx.FOLEY_WAV,
        climax_sil=sil_win,
    )

    # Zero post-master PCM edits — run <2s broadcast audio QA directly on MASTER_WAV!
    qa = audit_master_audio(
        MASTER_WAV,
        sfx_script_path=AUDIO_DIR / "gen_sfx.py",
        silence_window=sil_win,
        vo_stem=vo_pol,
        sfx_stem=gen_sfx.SFX_WAV,
        expected_duration_s=V.DURATION_S,
    )
    v_audit = audit_voice_manifest_overlaps(V.MANIFEST_JSON, min_gap_ms=40.0, max_atempo=1.18)
    if not v_audit["passed"]:
        raise RuntimeError(f"S3-13 V6 voice manifest audit failed: {v_audit['issues']}")
    if not qa["passed"]:
        raise RuntimeError(f"S3-13 V6 master audio QA failed: {qa['issues']} | metrics={qa}")
    if m.get("bgm_silence_peak", 1.0) != 0.0:
        raise RuntimeError(f"BGM 300ms silence window non-zero: {m.get('bgm_silence_peak'):.6f}")

    m.update(qa)
    print(
        f"[MasterP13-V6] {MASTER_WAV.name}: dur={qa['duration_s']:.4f}s | "
        f"LUFS={qa['lufs']:.2f} | TP={qa['tp_dbtp']:.2f} dBTP | LRA={qa['lra_lu']:.2f} LU | "
        f"DC={qa['dc_offset']:.2e} | Corr={qa['stereo_corr']:+.3f} (min200ms={qa['min_corr_200ms']:+.3f}) | "
        f"SilMax={qa['silence_max']:.5f} (BGM={m['bgm_silence_ms']:.0f}ms/{m['bgm_silence_peak']:.5f}) | "
        f"VO_SNR={m['vo_sfx_snr_db']:+.2f} dB (raw={qa['vo_sfx_snr_db']:+.2f}) | "
        f"Synth={qa['synth_violations']} ({sfx_audit['foley_calls']} calls)",
        flush=True,
    )
    if not keep_stems:
        for stem in OUT_DIR.glob("*_stem.wav"):
            stem.unlink(missing_ok=True)
    return m


def main() -> None:
    ap = argparse.ArgumentParser(description="Build S3-13 V6 cinema audio stems & mastered 48kHz WAV.")
    ap.add_argument("--rebuild-all", action="store_true", help="Force rebuild BGM OGG + SFX + master (rebuilds VO if stale).")
    ap.add_argument("--sfx-only", action="store_true", help="Rebuild SFX/Foley/Ambience stems only (preserves current V6 VO & BGM).")
    ap.add_argument("--resynth-voice", action="store_true", help="Explicitly re-synthesize VO & regenerate voice_manifest.json + subtitles.")
    ap.add_argument("--mix-only", action="store_true", help="Skip stem generation and run master mix only.")
    ap.add_argument("--keep-stems", action="store_true", help="Keep temporary *_stem.wav files after mastering.")
    args = ap.parse_args()

    if args.sfx_only:
        gen_sfx.generate_sfx()
        _ensure_voice_current()
        if not gen_bgm.BGM_WAV.is_file():
            gen_bgm.generate_bgm()
    elif not args.mix_only:
        if args.resynth_voice:
            V.generate_voice()
            gen_subtitles.generate_subtitles()
        else:
            _ensure_voice_current()
        gen_sfx.generate_sfx()
        gen_bgm.generate_bgm(force_rebuild=args.rebuild_all)
    master_mix(keep_stems=args.keep_stems)


if __name__ == "__main__":
    main()
