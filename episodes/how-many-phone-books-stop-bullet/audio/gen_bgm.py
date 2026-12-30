"""gen_bgm.py — S3-14 V7 Pro YouTube Mixkit BGM (`Classical vibes 4`, 22.40s, hard-cut @ 21.12s, <= 120L)."""
from __future__ import annotations

import sys
from pathlib import Path

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for _p in (str(AUDIO_DIR), str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p14_contract as C  # noqa: E402
from studio_pro_bgm import SR, build_pro_youtube_bgm  # noqa: E402

BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_phonebooks_v7.ogg"
BGM_COLD_OPEN_S = 0.46
BGM_HARD_CUT_S = 21.12  # Abrupt pre-headshot hard-cut right before EV["headshot_fire"]=1268 (21.133s)


def generate_bgm(force_rebuild: bool = False) -> Path:
    """Build S3-14 V7 Pro YouTube Mixkit BGM (`bgm_stem.wav` + `bgm_phonebooks_v7.ogg`) with 0.00000 silences."""
    _ = force_rebuild
    t_sil_start_s = float(C.EV["bgm_silence_start"]) / float(C.FPS)
    t_sil_end_s = float(C.EV["bgm_resume"]) / float(C.FPS)
    info = build_pro_youtube_bgm(
        slug=C.EPISODE_SLUG,
        duration_s=C.DURATION_S,
        out_wav=BGM_WAV,
        cache_ogg=CACHE_OGG,
        t_cold_open_s=BGM_COLD_OPEN_S,
        t_sil_start_s=t_sil_start_s,
        t_sil_end_s=t_sil_end_s,
        t_hard_cut_s=BGM_HARD_CUT_S,
        sr=SR,
    )
    assert info["cold_open_peak"] == 0.0, f"BGM cold-open non-zero: {info['cold_open_peak']:.6f}"
    assert info["climax_sil_peak"] == 0.0, f"BGM climax silence non-zero: {info['climax_sil_peak']:.6f}"
    assert info["hard_cut_peak"] == 0.0, f"BGM post-{BGM_HARD_CUT_S:.2f}s hard-cut non-zero: {info['hard_cut_peak']:.6f}"
    sil_ms = (t_sil_end_s - t_sil_start_s) * 1000.0
    print(
        f"[gen_bgm] S3-14 V7 Pro Mixkit #{info['track_id']} '{info['title']}' ({info['duration_s']:.2f}s) -> "
        f"{BGM_WAV.name} + {CACHE_OGG.name} (rms={info['active_rms_dbfs']:.2f}dBFS, pk={info['peak_dbfs']:.2f}dBFS, "
        f"sil={sil_ms:.0f}ms/{info['climax_sil_peak']:.5f}, cut@{BGM_HARD_CUT_S:.2f}s/{info['hard_cut_peak']:.5f})",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
