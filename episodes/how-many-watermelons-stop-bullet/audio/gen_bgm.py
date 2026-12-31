"""gen_bgm.py — S3-25 V7 Pro YouTube Mixkit BGM (22.00s, 300ms silence + 20.72s hard-cut, <= 80L)."""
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
from studio_pro_bgm import SR, get_pro_bgm_spec  # noqa: E402

try:
    import p25_contract as _C  # type: ignore[import-not-found]  # noqa: E402
except ImportError:
    _C = None  # type: ignore[assignment]

SLUG = str(getattr(_C, "SLUG", V.EPISODE_SLUG))
FPS = int(getattr(_C, "FPS", V.FPS))
DURATION_S = float(getattr(_C, "DURATION_S", V.DURATION_S))
EV = {**V.EV, **dict(getattr(_C, "EV", {}))}
BGM_HARD_CUT_S = float(EV["headshot_fire"]) / float(FPS) - 0.010
BGM_WAV = AUDIO_DIR / "output" / "bgm_stem.wav"
CACHE_OGG = AUDIO_DIR / "samples" / "bgm_watermelons_v7.ogg"


def generate_bgm(force_rebuild: bool = False) -> Path:
    """Build S3-25 V7 Pro YouTube Mixkit BGM WAV + cached OGG with exact 0.00000 silences."""
    del force_rebuild
    get_pro_bgm_spec(SLUG)
    t_sil_start = float(EV["bgm_silence_start"]) / float(FPS)
    t_sil_end = float(EV["bgm_resume"]) / float(FPS)
    build_fn = getattr(studio_pro_bgm, "build_episode_pro_bgm", studio_pro_bgm.build_pro_youtube_bgm)
    info = build_fn(
        slug=SLUG, duration_s=DURATION_S, out_wav=BGM_WAV, cache_ogg=CACHE_OGG,
        t_cold_open_s=0.48, t_sil_start_s=t_sil_start, t_sil_end_s=t_sil_end,
        t_hard_cut_s=BGM_HARD_CUT_S, sr=SR,
    )
    assert info["cold_open_peak"] == 0.0, f"BGM cold-open non-zero: {info['cold_open_peak']:.6f}"
    assert info["climax_sil_peak"] == 0.0, f"BGM climax silence non-zero: {info['climax_sil_peak']:.6f}"
    assert info["hard_cut_peak"] == 0.0, f"BGM hard-cut non-zero: {info['hard_cut_peak']:.6f}"
    print(
        f"[gen_bgm] S3-25 V7 Mixkit #{info['track_id']} '{info['title']}' ({info['duration_s']:.2f}s, "
        f"RMS={info['active_rms_dbfs']:.2f} dBFS, sil={(t_sil_end - t_sil_start) * 1000.0:.0f}ms/0.00000, "
        f"cut@{BGM_HARD_CUT_S:.2f}s/0.00000) -> {BGM_WAV.name}",
        flush=True,
    )
    return BGM_WAV


if __name__ == "__main__":
    generate_bgm(force_rebuild=True)
