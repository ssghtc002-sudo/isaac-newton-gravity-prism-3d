"""gen_bgm.py — S3-13 V7 Pro YouTube Mixkit BGM ('Tech House vibes', 21.80s, hard-cut @ 20.62s, <= 120L)."""
from __future__ import annotations

import sys
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_voice as V  # noqa: E402
import studio_pro_bgm  # noqa: E402

SR = studio_pro_bgm.SR
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_laptops_v7.ogg"
T_COLD_OPEN_S = 0.46
T_HARD_CUT_S = 20.62  # Exact pre-headshot hard-cut right before headshot_fire (f1238 = 20.633s)


def generate_bgm(force_rebuild: bool = False) -> Path:
    """Build S3-13 V7 Pro YouTube Mixkit BGM WAV + OGG cache with exact digital silence locks."""
    t_sil0 = float(V.EV.get("bgm_silence_start", 1086)) / float(V.FPS)
    t_sil1 = float(V.EV.get("bgm_resume", 1104)) / float(V.FPS)
    info = studio_pro_bgm.build_pro_youtube_bgm(
        slug=V.EPISODE_SLUG,
        duration_s=V.DURATION_S,
        out_wav=BGM_WAV,
        cache_ogg=CACHE_OGG,
        t_cold_open_s=T_COLD_OPEN_S,
        t_sil_start_s=t_sil0,
        t_sil_end_s=t_sil1,
        t_hard_cut_s=T_HARD_CUT_S,
        sr=SR,
    )
    assert info["cold_open_peak"] == 0.0, f"BGM cold-open non-zero: {info['cold_open_peak']:.6f}"
    assert info["climax_sil_peak"] == 0.0, f"BGM climax silence non-zero: {info['climax_sil_peak']:.6f}"
    assert info["hard_cut_peak"] == 0.0, f"BGM post-{T_HARD_CUT_S:.2f}s hard-cut non-zero: {info['hard_cut_peak']:.6f}"
    sil_ms = (t_sil1 - t_sil0) * 1000.0
    print(
        f"[gen_bgm] S3-13 V7 Pro YouTube BGM (#{info['track_id']} '{info['title']}', {info['duration_s']:.2f}s, "
        f"cut@{T_HARD_CUT_S:.2f}s) -> {BGM_WAV.name} (rms={info['active_rms_dbfs']:.2f} dBFS, "
        f"pk={info['peak_dbfs']:.2f} dBFS, sil={sil_ms:.0f}ms/0.00000)",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
