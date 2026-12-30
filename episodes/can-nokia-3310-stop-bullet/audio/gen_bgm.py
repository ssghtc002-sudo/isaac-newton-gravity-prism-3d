"""gen_bgm.py — S3-21 V7 Pro YouTube Mixkit BGM (`Cyberpunk City`, 23.60s, 300ms silence + 22.39s hard-cut, <= 120L)."""
from __future__ import annotations

import sys
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p21_contract as C  # noqa: E402
from studio_pro_bgm import SR, build_pro_youtube_bgm  # noqa: E402

BGM_HARD_CUT_S = float(C.EV["headshot_fire"]) / float(C.FPS) - 0.010  # Exact 22.3900s abrupt guillotine!
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_nokia_v7.ogg"


def generate_bgm(force_rebuild: bool = False) -> Path:
    """Build S3-21 V7 Pro YouTube Mixkit BGM WAV + cached OGG with exact 0.00000 silences."""
    del force_rebuild
    t_sil_start = float(C.EV["bgm_silence_start"]) / float(C.FPS)  # 18.3000s
    t_sil_end = float(C.EV["bgm_resume"]) / float(C.FPS)           # 18.6000s
    info = build_pro_youtube_bgm(
        slug=C.SLUG,
        duration_s=C.DURATION_S,
        out_wav=BGM_WAV,
        cache_ogg=CACHE_OGG,
        t_cold_open_s=0.46,
        t_sil_start_s=t_sil_start,
        t_sil_end_s=t_sil_end,
        t_hard_cut_s=BGM_HARD_CUT_S,
        sr=SR,
    )
    assert info["cold_open_peak"] == 0.0, f"BGM cold-open non-zero: {info['cold_open_peak']:.6f}"
    assert info["climax_sil_peak"] == 0.0, f"BGM climax silence non-zero: {info['climax_sil_peak']:.6f}"
    assert info["hard_cut_peak"] == 0.0, f"BGM hard-cut non-zero: {info['hard_cut_peak']:.6f}"
    print(
        f"[gen_bgm] S3-21 V7 Pro Mixkit #{info['track_id']} '{info['title']}' ({info['duration_s']:.2f}s, "
        f"RMS={info['active_rms_dbfs']:.2f} dBFS, pk={info['peak_dbfs']:.2f} dBFS, "
        f"sil={(t_sil_end - t_sil_start) * 1000.0:.0f}ms/0.00000, cut@{BGM_HARD_CUT_S:.2f}s/0.00000) "
        f"-> {BGM_WAV.name} + {CACHE_OGG.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
