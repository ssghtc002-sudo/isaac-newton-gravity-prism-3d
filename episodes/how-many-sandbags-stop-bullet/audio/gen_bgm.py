"""gen_bgm.py — S3-17 V7 Pro YouTube Mixkit BGM (`Epical Drums 03`, 21.80s, <= 120L)."""
from __future__ import annotations

import sys
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p17_contract as C  # noqa: E402
from studio_pro_bgm import SR, build_pro_youtube_bgm  # noqa: E402

SLUG = "how-many-sandbags-stop-bullet"
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_sandbags_v7.ogg"
T_HARD_CUT_S = 20.660  # Exact pre-headshot guillotine hard-cut right before EV["headshot_fire"] = 1240 (20.667s)


def generate_bgm(force_rebuild: bool = False) -> Path:
    """Build S3-17 V7 Pro YouTube BGM WAV + OGG cache with exact cold-open, climax silence & pre-headshot hard-cut."""
    _ = force_rebuild
    t_sil_start_s = float(C.EV["bgm_silence_start"]) / float(C.FPS)  # 15.4000s
    t_sil_end_s = float(C.EV["bgm_resume"]) / float(C.FPS)           # 15.7000s

    info = build_pro_youtube_bgm(
        slug=SLUG,
        duration_s=float(C.DURATION_S),
        out_wav=BGM_WAV,
        cache_ogg=CACHE_OGG,
        t_cold_open_s=0.46,
        t_sil_start_s=t_sil_start_s,
        t_sil_end_s=t_sil_end_s,
        t_hard_cut_s=T_HARD_CUT_S,
        sr=SR,
    )
    assert info["cold_open_peak"] == 0.0, f"BGM cold-open non-zero: {info['cold_open_peak']:.6f}"
    assert info["climax_sil_peak"] == 0.0, f"BGM climax silence non-zero: {info['climax_sil_peak']:.6f}"
    assert info["hard_cut_peak"] == 0.0, f"BGM post-headshot hard-cut non-zero: {info['hard_cut_peak']:.6f}"
    print(
        f"[gen_bgm] S3-17 V7 Pro Mixkit #{info['track_id']} '{info['title']}' ({info['duration_s']:.2f}s) -> "
        f"{BGM_WAV.name} + {CACHE_OGG.name} (rms={info['active_rms_dbfs']:.2f}dBFS pk={info['peak_dbfs']:.2f}dBFS "
        f"sil_pk={info['climax_sil_peak']:.5f} cut@{T_HARD_CUT_S:.2f}s pk={info['hard_cut_peak']:.5f})",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
