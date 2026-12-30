"""gen_bgm.py — S3-18 V7 Pro YouTube Mixkit BGM (`Pop 09`, 22.40s, hard-cut @ 21.06s, <= 120L)."""
from __future__ import annotations

import sys
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gen_voice as V  # noqa: E402
from studio_pro_bgm import SR, build_pro_youtube_bgm  # noqa: E402

SLUG = "how-many-soda-cans-stop-bullet"
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_sodacans_v7.ogg"
BGM_HARD_CUT_S = 21.06  # Abrupt record-stop at EV["headshot_fire"]=1264 (21.0667s)


def generate_bgm(force_rebuild: bool = False) -> Path:
    """Build S3-18 V7 Pro YouTube Mixkit BGM WAV & OGG cache with exact 0.00000 digital silences."""
    _ = force_rebuild
    t_sil0 = float(V.EV.get("bgm_silence_start", 1119)) / float(V.FPS)  # 18.6500s
    t_res = float(V.EV.get("bgm_resume", 1137)) / float(V.FPS)          # 18.9500s
    t_cut = min(BGM_HARD_CUT_S, float(V.EV.get("headshot_fire", 1264)) / float(V.FPS))

    info = build_pro_youtube_bgm(
        slug=SLUG,
        duration_s=V.DURATION_S,
        out_wav=BGM_WAV,
        cache_ogg=CACHE_OGG,
        t_cold_open_s=0.46,
        t_sil_start_s=t_sil0,
        t_sil_end_s=t_res,
        t_hard_cut_s=t_cut,
        sr=SR,
    )
    assert info["cold_open_peak"] == 0.0, f"BGM cold-open non-zero: {info['cold_open_peak']:.6f}"
    assert info["climax_sil_peak"] == 0.0, f"BGM climax silence non-zero: {info['climax_sil_peak']:.6f}"
    assert info["hard_cut_peak"] == 0.0, f"BGM hard-cut tail non-zero: {info['hard_cut_peak']:.6f}"
    print(
        f"[gen_bgm] S3-18 V7 Pro Mixkit #{info['track_id']} '{info['title']}' ({info['duration_s']:.2f}s) -> "
        f"{BGM_WAV.name} (RMS={info['active_rms_dbfs']:.2f}dBFS, pk={info['peak_dbfs']:.2f}dBFS, "
        f"sil={(t_res - t_sil0) * 1000:.0f}ms/{info['climax_sil_peak']:.5f}, cut@{t_cut:.2f}s/{info['hard_cut_peak']:.5f})",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
