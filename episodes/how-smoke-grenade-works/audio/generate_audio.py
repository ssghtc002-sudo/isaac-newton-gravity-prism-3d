#!/usr/bin/env python3
"""generate_audio.py — Master Audio & Subtitle Orchestrator (`master_zackd_mix`, -14.0 +/- 0.15 LUFS, <= 105 lines)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parent
OUT_DIR = AUDIO_DIR / "output"
MASTER_WAV = OUT_DIR / "master_audio.wav"

for _p in (str(AUDIO_DIR), str(AUDIO_DIR.parent / "src"), str(AUDIO_DIR.parents[2] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_bgm  # noqa: E402
import gen_sfx  # noqa: E402
import gen_subtitles  # noqa: E402
import gen_voice  # noqa: E402
import smoke_contract as C  # noqa: E402
import studio_sfx_engine as SFX  # noqa: E402
from studio_audio_dsp import audit_voice_manifest_overlaps  # noqa: E402


def master_mix(keep_stems: bool = False) -> dict[str, float]:
    """Run `@zackdfilms` broadcast master via `studio_sfx_engine.master_zackd_mix` + verify sync & specs."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sfx_audit = SFX.audit_sfx_script(AUDIO_DIR / "gen_sfx.py")
    if not sfx_audit["passed"]:
        raise RuntimeError(f"Real-Foley audit failed: {sfx_audit['issues']}")

    stats = SFX.master_zackd_mix(
        voice=gen_voice.VOICE_WAV,
        sfx=gen_sfx.SFX_WAV,
        bgm=gen_bgm.BGM_WAV,
        ev_dict=C.EV,
        fps=C.FPS,
        duration_s=C.DURATION_S,
        out_wav=MASTER_WAV,
        sfx_gain=0.48,
        bgm_gain=0.20,
        voice_gain=1.18,
        sfx_speech_duck_db=-8.5,
    )
    audit = audit_voice_manifest_overlaps(gen_voice.MANIFEST_JSON, ev_dict=C.EV, fps=C.FPS, max_atempo=1.08)
    if not audit["passed"]:
        raise RuntimeError(f"Voice manifest audit failed: {audit['issues']}")

    dur_s = float(stats["duration_s"])
    if abs(dur_s - C.DURATION_S) > 0.01:
        raise RuntimeError(f"Master duration mismatch: {dur_s:.3f}s != {C.DURATION_S:.2f}s")
    snr_db = float(stats.get("vo_sfx_snr_db", 0.0))
    if snr_db < 10.0:
        raise RuntimeError(f"VO/SFX SNR too low during speech: {snr_db:.2f} dB < +10.0 dB")
    print(
        f"[Master] {MASTER_WAV.name}: dur={dur_s:.2f}s, I={stats['input_i']:.2f} LUFS (target -14.0 +/- 0.15), "
        f"TP={stats['input_tp']:.2f} dBFS (<= -1.5), VO/SFX SNR=+{snr_db:.2f} dB (>= +10.0 dB), "
        f"bgm_sil_pk={stats['bgm_silence_peak']:.6f} ({stats['bgm_silence_ms']:.0f}ms), "
        f"sfx_foley_calls={sfx_audit['foley_calls']} (0 synth violations)",
        flush=True,
    )
    if not keep_stems:
        for stem in OUT_DIR.glob("*_stem.wav"):
            stem.unlink(missing_ok=True)
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description="Build all audio stems, subtitles, and mastered 48kHz WAV.")
    ap.add_argument("--rebuild-all", action="store_true", help="Rebuild voice, subtitles, sfx, bgm, and master WAV.")
    ap.add_argument("--sfx-only", action="store_true", help="Rebuild SFX stem only (preserves approved voice & BGM).")
    ap.add_argument("--mix-only", action="store_true", help="Skip stem generation and run master mix only.")
    ap.add_argument("--keep-stems", action="store_true", help="Keep temporary *_stem.wav files after mastering.")
    args = ap.parse_args()
    if args.sfx_only:
        gen_sfx.generate_sfx()
        if not gen_bgm.BGM_WAV.is_file():
            gen_bgm.generate_bgm()
        if not gen_voice.VOICE_WAV.is_file():
            saved = gen_voice.MANIFEST_JSON.read_bytes() if gen_voice.MANIFEST_JSON.is_file() else None
            gen_voice.generate_voice()
            if saved is not None:
                gen_voice.MANIFEST_JSON.write_bytes(saved)
    elif not args.mix_only:
        gen_voice.generate_voice()
        gen_subtitles.generate_subtitles()
        gen_sfx.generate_sfx()
        gen_bgm.generate_bgm()
    master_mix(keep_stems=args.keep_stems)


if __name__ == "__main__":
    main()
