"""gen_sfx.py — Real Studio Foley for S2-26 Parachute Deployment (`studio_sfx_engine`, ZERO synth, <= 220 lines)."""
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

import parachute_contract as C  # noqa: E402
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
    n_fi, n_fo = int(round(0.012 * SR)), int(round(0.18 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.92:
        buf = buf * (0.92 / pk)
    buf = (np.tanh(buf * 1.08) / np.tanh(1.08)).astype(np.float32)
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

    # Continuous 120-mph high-altitude wind rush -> calm sunlit 4-G glide air bed
    t_bloom = _t("canopy_bloom_wide")
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_bloom + 0.35, gain=0.14, lo=75.0, hi=3200.0, fade_s=0.35, rate=1.08)
    place_bed(buf, "fabric_whip_flapping.wav", 0.0, _t("slider_macro_lock") + 0.2, gain=0.055, lo=160.0, hi=2600.0, fade_s=0.35, rate=1.24)
    place_bed(buf, "wind_rush_freefall.wav", t_bloom - 0.10, C.DURATION_S, gain=0.075, lo=65.0, hi=1400.0, fade_s=0.45, rate=0.72)

    # Opening dive into 120-mph freefall slipstream
    place_foley(buf, "cinema_whoosh_fast.wav", 0.04, gain=0.42, pan=-0.16, rate=0.96, hp=85.0, lp=4200.0, dur=1.20, reverb=0.14)

    # Beat 1A: Ripcord pull (f=150)
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 1.08, "hp": 220.0},
        {"name": "spring_release.wav", "offset_ms": 14.0, "gain": 0.60, "rate": 1.18, "hp": 180.0, "dur": 0.78},
        {"name": "cable_snap_whip.wav", "offset_ms": 22.0, "gain": 0.28, "rate": 1.35, "bp": (600.0, 5200.0), "dur": 0.34},
    ], _t("ripcord_pull"), master_gain=0.92, pan=-0.18, reverb=0.10)

    # Beat 1B: Curved pin pop + 28" spring pilot chute launch (f=296)
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.24, "hp": 300.0},
        {"name": "spring_release.wav", "offset_ms": 8.0, "gain": 0.86, "rate": 1.12, "dur": 0.92},
        {"name": "pneumatic_release.wav", "offset_ms": 24.0, "gain": 0.34, "rate": 1.25, "hp": 180.0, "lp": 4200.0, "dur": 0.55},
    ], _t("curved_pin_pop"), master_gain=0.92, pan=0.12, reverb=0.12)

    # Pilot chute catches 120-mph roaring airflow (f=357)
    place_layered(buf, [
        {"name": "parachute_canopy_snap.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 1.14, "hp": 75.0, "sub_hz": 56.0, "sub_gain": 0.36},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 26.0, "gain": 0.74, "rate": 1.10, "dur": 1.35, "pan": 0.20},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 12.0, "gain": 0.46, "rate": 1.08, "dur": 1.05, "pan": -0.20},
    ], _t("pilot_chute_catch"), master_gain=0.94, pan=0.0, reverb=0.15)

    # Bridle yanks main deployment bag off pack (f=439)
    place_layered(buf, [
        {"name": "parachute_canopy_snap.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.94, "sub_hz": 50.0, "sub_gain": 0.44},
        {"name": "cable_snap_whip.wav", "offset_ms": 18.0, "gain": 0.48, "rate": 1.06, "hp": 160.0, "dur": 0.65},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 38.0, "gain": 0.78, "rate": 0.96, "dur": 1.55},
    ], _t("main_bag_yank"), master_gain=0.95, pan=0.0, reverb=0.16)

    # Beat 2A cutaway whip + 20-G lethal opening shock warning (f=565, f=651, f=717)
    place_foley(buf, "cinema_whoosh_fast.wav", 565.0 / C.FPS, gain=0.40, pan=-0.22, rate=1.16, hp=120.0, dur=0.82, reverb=0.14)
    place_layered(buf, [
        {"name": "cable_snap_whip.wav", "offset_ms": 0.0, "gain": 0.80, "rate": 0.92, "sub_hz": 44.0, "sub_gain": 0.60},
        {"name": "cinema_sub_drop.wav", "offset_ms": 8.0, "gain": 0.74, "rate": 0.95, "lp": 420.0, "dur": 1.35},
        {"name": "metal_clank_heavy.wav", "offset_ms": 16.0, "gain": 0.56, "rate": 0.86, "hp": 140.0, "dur": 0.80},
    ], _t("twenty_g_shock_warn"), master_gain=0.96, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "cable_snap_whip.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.18, "hp": 240.0, "dur": 0.55},
        {"name": "wood_creak_snap.wav", "offset_ms": 14.0, "gain": 0.84, "rate": 0.94, "hp": 180.0},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 22.0, "gain": 0.64, "rate": 1.32, "dur": 0.85},
    ], _t("fabric_rip_snap"), master_gain=0.90, pan=0.12, reverb=0.14)

    # Beat 2B: Macro lock onto cloth slider & 4 brass grommets (f=799 cut, f=915 lock)
    place_foley(buf, "cinema_whoosh_fast.wav", 799.0 / C.FPS, gain=0.38, pan=0.20, rate=1.22, hp=160.0, dur=0.72, reverb=0.12)
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 1.06, "hp": 240.0, "pan": -0.14},
        {"name": "metal_scrape_slide.wav", "offset_ms": 24.0, "gain": 0.46, "rate": 1.24, "bp": (450.0, 5200.0), "dur": 0.68, "pan": 0.14},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 34.0, "gain": 0.50, "rate": 1.15, "dur": 0.85},
    ], _t("slider_macro_lock"), master_gain=0.88, pan=0.0, reverb=0.10)

    # Beat 3A: Upward wind pins slider high & 9 cells fill center-outward (f=1048, f=1121)
    place_layered(buf, [
        {"name": "parachute_canopy_snap.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 1.18, "hp": 120.0, "dur": 0.95},
        {"name": "pneumatic_release.wav", "offset_ms": 18.0, "gain": 0.36, "rate": 0.92, "bp": (180.0, 3400.0), "dur": 0.95},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 30.0, "gain": 0.58, "rate": 1.02, "dur": 1.25},
    ], _t("wind_pins_slider"), master_gain=0.90, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.52, "rate": 1.18, "hp": 90.0, "lp": 3800.0, "dur": 1.32, "fade_in": 0.06, "fade_out": 0.06},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 60.0, "gain": 0.56, "rate": 0.88, "dur": 1.25, "pan": -0.18},
        {"name": "parachute_canopy_snap.wav", "offset_ms": 140.0, "gain": 0.44, "rate": 0.86, "hp": 90.0, "dur": 0.95, "pan": 0.18},
    ], _t("cells_fill_slowly"), master_gain=0.90, pan=0.0, reverb=0.15)

    # Beat 3B: Right after 300ms BGM silence (f=1203..1221), slider slides down 4 line groups (f=1222, f=1313)
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 0.96, "hp": 220.0},
        {"name": "metal_scrape_slide.wav", "offset_ms": 18.0, "gain": 0.60, "rate": 1.08, "bp": (380.0, 4800.0), "dur": 1.45, "pan": -0.16},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 32.0, "gain": 0.64, "rate": 0.94, "dur": 1.50, "pan": 0.16},
    ], _t("slider_descent_start"), master_gain=0.92, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.18, "bp": (420.0, 5600.0), "dur": 1.65, "pan": 0.18},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 24.0, "gain": 0.76, "rate": 0.90, "dur": 1.75, "pan": -0.18},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 120.0, "gain": 0.48, "rate": 0.88, "hp": 80.0, "dur": 1.35},
    ], _t("slider_slides_down"), master_gain=0.94, pan=0.0, reverb=0.16)

    # Beat 4A: HERO MONEY-SHOT — full 9-cell canopy blooms wide overhead (f=1470)
    place_layered(buf, [
        {"name": "parachute_canopy_snap.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 0.82, "sub_hz": 45.0, "sub_gain": 0.62},
        {"name": "cinema_sub_drop.wav", "offset_ms": 8.0, "gain": 0.64, "rate": 0.88, "lp": 360.0, "dur": 1.45},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 18.0, "gain": 0.78, "rate": 0.76, "hp": 65.0, "dur": 1.55, "pan": -0.20},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 42.0, "gain": 0.82, "rate": 0.78, "dur": 1.80, "pan": 0.20},
    ], t_bloom, master_gain=1.00, pan=0.0, reverb=0.20)

    # Beat 4B: Serene 4-G sunlit glide settle (f=1539)
    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.42, "rate": 0.72, "lp": 1800.0, "dur": 1.60, "fade_in": 0.06, "fade_out": 0.25},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 30.0, "gain": 0.32, "rate": 0.68, "lp": 1600.0, "dur": 1.45, "fade_in": 0.08, "fade_out": 0.30},
    ], _t("gentle_glide_settle"), master_gain=0.84, pan=0.0, reverb=0.18)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Parachute -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
