"""gen_sfx.py — 100% Real CC0 Studio Foley for S3-01 Dollar Bills vs 9mm (`studio_sfx_engine`, 0 synth, <= 175 lines)."""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
for p in (str(EP_ROOT / "src"), str(EP_ROOT.parents[1] / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)

import dollars_contract as C  # noqa: E402
from studio_sfx_engine import (  # noqa: E402
    SR,
    place_bed,
    place_foley,
    place_layered,
    set_episode_samples_dir,
)

SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _t(ev_key: str) -> float:
    return float(C.EV[ev_key]) / float(C.FPS)


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.18 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.92:
        buf = buf * (0.92 / pk)
    buf = (np.tanh(buf * 1.06) / np.tanh(1.06)).astype(np.float32)
    pk_out = float(np.max(np.abs(buf)))
    pcm = np.clip(buf * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return pk_out


def build_sfx_stem(out_wav: Path = SFX_WAV) -> Path:
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(C.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    # Subtle matte teal ballistics studio room tone
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.014, lo=90.0, hi=850.0, fade_s=0.35, rate=0.62)

    # Shot 1A (0..1.30s): 9mm pistol crack & tight supersonic Mach slipstream whiz
    place_layered(buf, [
        {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.05, "sub_hz": 50.0, "sub_gain": 0.48, "pan": -0.32},
        {"name": "metal_latch_snap.wav", "offset_ms": 12.0, "gain": 0.45, "rate": 1.22, "hp": 360.0, "pan": -0.24},
    ], _t("pistol_fire"), master_gain=0.90, pan=0.0, reverb=0.14)

    place_foley(buf, "bullet_whizz.wav", _t("bullet_whiz"), gain=0.88, pan=-0.10, rate=1.08, hp=220.0, dur=0.55, reverb=0.08)

    # Shot 1B (1.32..4.30s): 9mm slams straight into Bill #1 -> crisp cotton-linen thwack & front confetti burst
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.08, "sub_hz": 48.0, "sub_gain": 0.56},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 8.0, "gain": 0.86, "rate": 1.38, "hp": 320.0, "dur": 0.90, "pan": -0.14},
        {"name": "parachute_canopy_snap.wav", "offset_ms": 16.0, "gain": 0.72, "rate": 1.24, "bp": (260.0, 5200.0), "dur": 0.80, "pan": 0.16},
    ], _t("front_impact"), master_gain=0.96, pan=0.0, reverb=0.15)

    place_layered(buf, [
        {"name": "debris_fall_dirt.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 1.42, "hp": 850.0, "dur": 1.15, "pan": -0.18},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 40.0, "gain": 0.58, "rate": 1.52, "hp": 600.0, "dur": 0.85, "pan": 0.14},
    ], _t("front_confetti_1"), master_gain=0.86, pan=0.0, reverb=0.14)

    # Beat 2A (4.32..10.42s): In-place CNC cutaway glide + crisp cotton/linen textile tension cues
    place_foley(buf, "cinema_whoosh_fast.wav", _t("cutaway_open"), gain=0.46, rate=1.24, bp=(220.0, 4200.0), dur=0.42, reverb=0.10)
    place_foley(buf, "fabric_whip_flapping.wav", _t("hl_cotton"), gain=0.48, rate=1.18, bp=(320.0, 4600.0), dur=0.72, pan=-0.12, reverb=0.10)
    place_foley(buf, "cable_snap_whip.wav", _t("hl_linen"), gain=0.42, rate=1.14, bp=(420.0, 5200.0), dur=0.58, pan=0.14, reverb=0.10)
    place_foley(buf, "parachute_canopy_snap.wav", _t("hl_fabric"), gain=0.46, rate=1.08, bp=(280.0, 4400.0), dur=0.60, reverb=0.10)

    # Beat 2B (10.43..16.07s): Tough cotton-linen fibers wrapping around nose + copper jacket splitting/mushrooming
    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 0.96, "bp": (240.0, 4200.0), "dur": 1.40, "pan": -0.14},
        {"name": "cable_snap_whip.wav", "offset_ms": 35.0, "gain": 0.54, "rate": 0.92, "bp": (360.0, 4800.0), "dur": 0.85, "pan": 0.16},
        {"name": "wood_creak_snap.wav", "offset_ms": 80.0, "gain": 0.48, "rate": 1.18, "bp": (220.0, 3800.0), "dur": 0.75},
    ], _t("fiber_wrap_start"), master_gain=0.86, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 0.94, "bp": (200.0, 4600.0), "dur": 0.95},
        {"name": "metal_scrape_slide.wav", "offset_ms": 25.0, "gain": 0.52, "rate": 0.88, "bp": (300.0, 4200.0), "dur": 0.90, "pan": 0.12},
        {"name": "body_impact_thud.wav", "offset_ms": 40.0, "gain": 0.62, "rate": 0.86, "lp": 950.0, "dur": 0.70},
    ], _t("mushroom_mid"), master_gain=0.88, pan=0.0, reverb=0.14)

    # Beat 3A (16.08..18.67s): Front bills explode into fluttering confetti + tight stack grab
    place_layered(buf, [
        {"name": "parachute_canopy_snap.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.32, "hp": 280.0, "dur": 0.95, "pan": -0.18},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 18.0, "gain": 0.82, "rate": 1.46, "hp": 420.0, "dur": 1.25, "pan": 0.16},
        {"name": "debris_fall_dirt.wav", "offset_ms": 36.0, "gain": 0.64, "rate": 1.50, "hp": 900.0, "dur": 1.40, "pan": -0.10},
    ], _t("confetti_burst_2"), master_gain=0.92, pan=0.0, reverb=0.15)

    place_layered(buf, [
        {"name": "wood_creak_snap.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 0.88, "bp": (160.0, 3200.0), "dur": 1.20},
        {"name": "ship_hull_groan.wav", "offset_ms": 30.0, "gain": 0.44, "rate": 1.35, "bp": (140.0, 2200.0), "dur": 1.15},
        {"name": "cinema_riser_tension.wav", "offset_ms": 120.0, "gain": 0.42, "rate": 1.05, "hp": 90.0, "lp": 2400.0, "dur": 2.95, "fade_out": 0.04},
    ], _t("stack_grip"), master_gain=0.88, pan=0.0, reverb=0.14)

    # Beat 3B Climax (22.10s): Dead stop right inside 300ms digital BGM silence + crisp confetti settle
    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.76, "sub_hz": 44.0, "sub_gain": 0.70},
        {"name": "punch_hit_heavy.wav", "offset_ms": 5.0, "gain": 0.74, "rate": 0.82, "lp": 1650.0},
        {"name": "cinema_sub_drop.wav", "offset_ms": 12.0, "gain": 0.80, "rate": 0.90, "lp": 320.0, "dur": 1.25},
        {"name": "debris_fall_dirt.wav", "offset_ms": 110.0, "gain": 0.40, "rate": 1.35, "hp": 950.0, "dur": 1.30, "pan": 0.14},
    ], _t("bullet_dead_stop"), master_gain=0.98, pan=0.0, reverb=0.18)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Dollar Bills vs 9mm -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
