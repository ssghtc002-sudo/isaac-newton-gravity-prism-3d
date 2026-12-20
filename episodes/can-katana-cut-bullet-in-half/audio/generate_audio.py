#!/usr/bin/env python3
"""generate_audio.py — S3-03 Master Audio Orchestrator using `studio_sfx_engine.master_zackd_mix` (<= 95 lines)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parent
OUT_DIR = AUDIO_DIR / "output"
MASTER_WAV = OUT_DIR / "master_audio.wav"

for p in (str(AUDIO_DIR), str(AUDIO_DIR.parent / "src"), str(AUDIO_DIR.parents[2] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import gen_bgm  # noqa: E402
import gen_sfx  # noqa: E402
import gen_subtitles  # noqa: E402
import gen_voice  # noqa: E402
import katana_contract as C  # noqa: E402
from studio_audio_dsp import audit_voice_manifest_overlaps  # noqa: E402
from studio_sfx_engine import audit_sfx_script, master_zackd_mix  # noqa: E402


def master_mix(keep_stems: bool = False) -> dict[str, float]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sfx_audit = audit_sfx_script(AUDIO_DIR / "gen_sfx.py")
    if not sfx_audit["passed"]:
        raise RuntimeError(f"SFX real-Foley audit failed: {sfx_audit['issues']}")

    m = master_zackd_mix(
        voice=gen_voice.VOICE_WAV,
        sfx=gen_sfx.SFX_WAV,
        bgm=gen_bgm.BGM_WAV,
        ev_dict=C.EV,
        fps=C.FPS,
        duration_s=C.DURATION_S,
        out_wav=MASTER_WAV,
        sfx_gain=0.55,
        bgm_gain=0.22,
        voice_gain=1.15,
        sfx_speech_duck_db=-7.5,
    )
    audit = audit_voice_manifest_overlaps(gen_voice.MANIFEST_JSON, ev_dict=C.EV, fps=C.FPS, max_atempo=1.08)
    if not audit["passed"]:
        raise RuntimeError(f"Voice manifest audit failed: {audit['issues']}")
    if abs(m["duration_s"] - C.DURATION_S) > 0.01:
        raise RuntimeError(f"Master duration mismatch: {m['duration_s']:.3f}s != {C.DURATION_S:.2f}s")
    if m.get("vo_sfx_snr_db", 0.0) < 6.5:
        raise RuntimeError(f"VO-over-SFX SNR below +6.5 dB spec: {m.get('vo_sfx_snr_db', 0.0):.2f} dB")

    print(
        f"[Master] {MASTER_WAV.name}: dur={m['duration_s']:.2f}s, I={m['input_i']:.2f} LUFS (target -14.0 +/- 0.15), "
        f"TP={m['input_tp']:.2f} dBFS (<= -1.5), vo_sfx_snr_db={m['vo_sfx_snr_db']:+.2f} dB (>= +6.5), "
        f"bgm_sil_pk={m['bgm_silence_peak']:.6f} ({m['bgm_silence_ms']:.0f}ms)",
        flush=True,
    )
    if not keep_stems:
        for stem in OUT_DIR.glob("*_stem.wav"):
            stem.unlink(missing_ok=True)
    return m


def main() -> None:
    ap = argparse.ArgumentParser(description="Build audio stems, subtitles, and mastered 48kHz WAV.")
    ap.add_argument("--rebuild-all", action="store_true", help="Rebuild voice, subtitles, sfx, bgm, and master WAV.")
    ap.add_argument("--sfx-only", action="store_true", help="Rebuild SFX stem only (preserves approved voice & BGM).")
    ap.add_argument("--mix-only", action="store_true", help="Skip stem generation and run master mix only.")
    ap.add_argument("--keep-stems", action="store_true", help="Keep temporary *_stem.wav files after mastering.")
    args = ap.parse_args()
    if args.sfx_only:
        gen_sfx.generate_sfx()
        if not gen_voice.VOICE_WAV.is_file():
            saved = gen_voice.MANIFEST_JSON.read_bytes() if gen_voice.MANIFEST_JSON.is_file() else None
            gen_voice.generate_voice()
            if saved is not None:
                gen_voice.MANIFEST_JSON.write_bytes(saved)
        if not gen_bgm.BGM_WAV.is_file():
            gen_bgm.generate_bgm()
    elif not args.mix_only:
        gen_voice.generate_voice()
        gen_subtitles.generate_subtitles()
        gen_sfx.generate_sfx()
        gen_bgm.generate_bgm(force_render=args.rebuild_all or not gen_bgm.CACHE_OGG.is_file())
    master_mix(keep_stems=args.keep_stems)


if __name__ == "__main__":
    main()
