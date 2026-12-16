#!/usr/bin/env python3
"""generate_audio.py — Master Audio Orchestrator using `studio_sfx_engine.master_zackd_mix` (<= 110 lines)."""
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

import cannon_contract as C  # noqa: E402
import gen_bgm  # noqa: E402
import gen_sfx  # noqa: E402
import gen_subtitles  # noqa: E402
import gen_voice  # noqa: E402
import studio_sfx_engine as SFX  # noqa: E402
from studio_audio_dsp import audit_voice_manifest_overlaps  # noqa: E402


def master_mix() -> dict[str, float]:
    """Master voice + real CC0 Foley + orchestral BGM via `@zackdfilms` forward mix (`-14.0 +/- 0.15 LUFS`)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sfx_audit = SFX.audit_sfx_script(AUDIO_DIR / "gen_sfx.py")
    if not sfx_audit["passed"]:
        raise RuntimeError(f"gen_sfx.py real-Foley audit failed: {sfx_audit['issues']}")

    # Rebuild cleaned stems deterministically if absent on disk without altering approved voice/subtitle code
    if not gen_voice.VOICE_WAV.is_file():
        gen_voice.generate_voice()
    if not gen_bgm.BGM_WAV.is_file():
        gen_bgm.generate_bgm()
    if not gen_sfx.SFX_WAV.is_file():
        gen_sfx.generate_sfx()

    res = SFX.master_zackd_mix(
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
    audit = audit_voice_manifest_overlaps(gen_voice.MANIFEST_JSON, ev_dict=C.EV, fps=C.FPS, max_atempo=1.06)
    if not audit["passed"]:
        raise RuntimeError(f"Voice manifest audit failed: {audit['issues']}")
    if abs(res["duration_s"] - C.DURATION_S) > 0.01:
        raise RuntimeError(f"Master duration mismatch: {res['duration_s']:.3f}s != {C.DURATION_S:.2f}s")
    if float(res.get("vo_sfx_snr_db", 0.0)) < 6.5:
        raise RuntimeError(f"VO/SFX SNR too low: {res.get('vo_sfx_snr_db')} dB < 6.5 dB")

    print(
        f"[Master] {MASTER_WAV.name}: dur={res['duration_s']:.2f}s, I={res['input_i']:.2f} LUFS "
        f"(target -14.0 +/- 0.15), TP={res['input_tp']:.2f} dBFS (<= -1.5), "
        f"vo_sfx_snr={res['vo_sfx_snr_db']:+.2f} dB (>= 6.5), "
        f"bgm_sil_pk={res['bgm_silence_peak']:.6f} ({res['bgm_silence_ms']:.0f}ms), "
        f"sfx_foley_calls={sfx_audit['foley_calls']} (0 synth violations)",
        flush=True,
    )
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description="Build audio stems & mastered 48kHz WAV via studio_sfx_engine.")
    ap.add_argument("--rebuild-all", action="store_true", help="Rebuild voice, subtitles, sfx, bgm, and master WAV.")
    ap.add_argument("--sfx-only", action="store_true", help="Rebuild SFX stem only (preserves approved voice & BGM).")
    ap.add_argument("--mix-only", action="store_true", help="Skip stem generation and run master mix only.")
    args = ap.parse_args()
    if args.sfx_only:
        gen_sfx.generate_sfx()
    elif not args.mix_only:
        gen_voice.generate_voice()
        gen_subtitles.generate_subtitles()
        gen_sfx.generate_sfx()
        gen_bgm.generate_bgm()
    master_mix()


if __name__ == "__main__":
    main()
