"""gen_sfx.py — Cinema Real-Foley Submarine Ballast, Vent, Sonar, Air-Blow & Ocean Breach SFX (<= 220 lines).

100% genuine recorded CC0 1.0 studio WAVs via `src/studio_sfx_engine.py` + `assets/sfx_library/`.
ZERO synthetic `np.sin()` / white-noise oscillators (`audit_sfx_script()` -> 0 violations).
"""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
REPO_ROOT = EP_ROOT.parents[1]
for _p in (str(EP_ROOT / "src"), str(REPO_ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import studio_sfx_engine as SFX  # noqa: E402
import sub_contract as C  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _ev_s(key: str) -> float:
    return float(C.EV[key]) / float(C.FPS)


def _place_ocean_and_abyss_beds(buf: np.ndarray) -> None:
    """Layer continuous North Atlantic ocean surface wash -> deep subsea pressure bed -> post-breach surge."""
    t_sub = _ev_s("submerge_slip")
    t_flood = _ev_s("seawater_flood")
    t_breach = _ev_s("surface_breach")

    # Mode C sunlit North Atlantic surface breeze, bow wake & deep hull swell
    SFX.place_bed(buf, "wind_rush_freefall.wav", 0.0, t_sub + 0.55, gain=0.055, lo=140.0, hi=1800.0, fade_s=0.22, rate=0.92)
    SFX.place_bed(buf, "underwater_bubbles.wav", 0.0, t_sub + 0.45, gain=0.065, lo=180.0, hi=1900.0, fade_s=0.22, rate=0.96)
    SFX.place_bed(buf, "underwater_rumble.wav", 0.0, t_sub + 0.35, gain=0.075, lo=32.0, hi=180.0, fade_s=0.25, rate=0.90)

    # Mode D deep pelagic subsea pressure bed & ambient hydrodynamic flow
    SFX.place_bed(buf, "underwater_rumble.wav", t_flood + 0.40, t_breach + 0.10, gain=0.145, lo=28.0, hi=260.0, fade_s=0.35, rate=0.84)
    SFX.place_bed(buf, "underwater_bubbles.wav", t_sub - 0.15, t_breach + 0.05, gain=0.075, lo=130.0, hi=1150.0, fade_s=0.30, rate=0.88)

    # Post-breach open Atlantic spray & turbulent whitewater bed
    SFX.place_bed(buf, "wind_rush_freefall.wav", t_breach - 0.05, C.DURATION_S, gain=0.11, lo=160.0, hi=3200.0, fade_s=0.15, rate=1.06)
    SFX.place_bed(buf, "underwater_bubbles.wav", t_breach, C.DURATION_S, gain=0.12, lo=180.0, hi=2800.0, fade_s=0.12, rate=1.08)


def build_sfx_stem(out_wav: Path) -> Path:
    """Assemble full 33.0s multi-layered submarine real-Foley stem locked +/- 1f to `sub_contract.EV`."""
    SFX.set_episode_samples_dir(AUDIO_DIR / "samples")
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)

    _place_ocean_and_abyss_beds(buf)

    # Beat 1: Surface Cruise, Active Sonar Ping & CNC Ballast Cutaway Reveal
    SFX.place_layered(
        buf,
        (
            {"name": "water_splash_heavy.wav", "offset_ms": 0.0, "gain": 0.38, "lp": 1350.0, "rate": 0.88, "dur": 1.4},
            {"name": "ship_hull_groan.wav", "offset_ms": 60.0, "gain": 0.28, "bp": (55.0, 480.0), "rate": 0.94, "dur": 1.8},
        ),
        _ev_s("surface_cruise"), master_gain=0.72, reverb=0.18,
    )
    SFX.place_foley(buf, "sonar_ping.wav", _ev_s("sonar_ping_1"), gain=0.66, pan=0.16, rate=1.00, reverb=0.46)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.48, "bp": (260.0, 3400.0), "rate": 1.10, "dur": 0.72},
            {"name": "metal_latch_snap.wav", "offset_ms": 18.0, "gain": 0.56, "rate": 0.94},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.32, "lp": 1400.0, "rate": 1.15, "dur": 0.65},
        ),
        _ev_s("cutaway_open_1"), master_gain=0.76, pan=-0.08, reverb=0.14,
    )

    # Beat 2: Dive Alert, Hydraulic Top Vents Open, Trapped Air Eruption & Bottom Seawater Flood
    SFX.place_layered(
        buf,
        (
            {"name": "ship_hull_groan.wav", "offset_ms": 0.0, "gain": 0.54, "bp": (240.0, 1750.0), "rate": 1.48, "dur": 0.55},
            {"name": "ship_hull_groan.wav", "offset_ms": 540.0, "gain": 0.48, "bp": (240.0, 1750.0), "rate": 1.44, "dur": 0.52},
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.45, "rate": 0.85},
            {"name": "cinema_sub_drop.wav", "offset_ms": 12.0, "gain": 0.50, "lp": 170.0, "dur": 0.85},
        ),
        _ev_s("dive_klaxon"), master_gain=0.72, reverb=0.22,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.94, "sub_hz": 54.0, "sub_gain": 0.48},
            {"name": "hydraulic_hiss.wav", "offset_ms": 18.0, "gain": 0.78, "bp": (280.0, 4400.0), "dur": 1.45},
            {"name": "metal_impact_clang.wav", "offset_ms": 65.0, "gain": 0.52, "rate": 0.88, "dur": 0.85},
            {"name": "pneumatic_release.wav", "offset_ms": 85.0, "gain": 0.64, "rate": 1.04},
        ),
        _ev_s("top_vents_open"), master_gain=0.92, reverb=0.16,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 0.96},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 22.0, "gain": 0.86, "bp": (260.0, 5400.0), "dur": 2.55},
            {"name": "underwater_bubbles.wav", "offset_ms": 40.0, "gain": 0.94, "bp": (180.0, 4600.0), "dur": 2.75},
            {"name": "water_splash_heavy.wav", "offset_ms": 95.0, "gain": 0.76, "bp": (240.0, 4800.0), "rate": 1.12, "dur": 1.95},
            {"name": "underwater_bubbles.wav", "offset_ms": 880.0, "gain": 0.72, "bp": (220.0, 4200.0), "rate": 1.16, "dur": 1.85},
        ),
        _ev_s("air_eruption"), master_gain=0.96, reverb=0.18,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "water_plunge_submerge.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.90, "sub_hz": 48.0, "sub_gain": 0.54},
            {"name": "underwater_bubbles.wav", "offset_ms": 50.0, "gain": 0.88, "lp": 2600.0, "dur": 2.95},
            {"name": "water_splash_heavy.wav", "offset_ms": 110.0, "gain": 0.78, "lp": 1900.0, "rate": 0.86, "dur": 2.10},
            {"name": "ship_hull_groan.wav", "offset_ms": 260.0, "gain": 0.56, "lp": 520.0, "rate": 0.88, "dur": 2.30},
            {"name": "water_plunge_submerge.wav", "offset_ms": 1120.0, "gain": 0.76, "rate": 0.82, "lp": 1650.0},
        ),
        _ev_s("seawater_flood"), master_gain=0.96, reverb=0.20,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.46, "lp": 2400.0, "rate": 0.92, "dur": 0.65},
            {"name": "metal_clank_heavy.wav", "offset_ms": 130.0, "gain": 0.64, "lp": 1800.0, "rate": 0.86, "dur": 0.75},
        ),
        _ev_s("cutaway_close_1"), master_gain=0.78, reverb=0.16,
    )

    # Beat 3: Submerge Beneath Waves, Hydraulic Forward Diving Planes Tilt & Deep Abyss Sonar
    SFX.place_layered(
        buf,
        (
            {"name": "water_plunge_submerge.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.78, "sub_hz": 46.0, "sub_gain": 0.56},
            {"name": "underwater_bubbles.wav", "offset_ms": 75.0, "gain": 0.80, "lp": 1850.0, "dur": 2.40},
            {"name": "underwater_rumble.wav", "offset_ms": 100.0, "gain": 0.72, "lp": 340.0, "dur": 2.20},
            {"name": "cinema_sub_drop.wav", "offset_ms": 20.0, "gain": 0.62, "lp": 145.0, "dur": 1.35},
        ),
        _ev_s("submerge_slip"), master_gain=0.92, reverb=0.24,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.74, "bp": (90.0, 2200.0), "rate": 0.78, "dur": 1.85},
            {"name": "hydraulic_hiss.wav", "offset_ms": 35.0, "gain": 0.76, "lp": 2400.0, "rate": 0.88, "dur": 1.80},
            {"name": "ship_hull_groan.wav", "offset_ms": 95.0, "gain": 0.68, "lp": 620.0, "rate": 0.84, "dur": 2.15},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 160.0, "gain": 0.66, "lp": 820.0, "rate": 0.78, "dur": 1.50},
        ),
        _ev_s("diving_planes_tilt"), master_gain=0.92, reverb=0.22,
    )
    SFX.place_foley(buf, "sonar_ping.wav", _ev_s("sonar_ping_2"), gain=0.62, pan=-0.18, rate=1.08, reverb=0.52)
    SFX.place_foley(buf, "sonar_ping.wav", _ev_s("sonar_ping_2") + 0.36, gain=0.40, pan=0.22, rate=1.08, reverb=0.56)

    # Beat 4: Vent Slam Shut, 4,500 PSI Compressed-Air Blow Climax, Buoyant Surge & Colossal Ocean Surface Breach
    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.44, "bp": (260.0, 3200.0), "rate": 1.12, "dur": 0.55},
            {"name": "metal_latch_snap.wav", "offset_ms": 15.0, "gain": 0.52, "rate": 1.02},
        ),
        _ev_s("cutaway_open_2"), master_gain=0.72, reverb=0.14,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.82, "sub_hz": 48.0, "sub_gain": 0.66},
            {"name": "metal_clank_heavy.wav", "offset_ms": 24.0, "gain": 0.90, "rate": 0.86},
            {"name": "hydraulic_hiss.wav", "offset_ms": 40.0, "gain": 0.68, "dur": 0.65, "rate": 1.15},
            {"name": "metal_latch_snap.wav", "offset_ms": 82.0, "gain": 0.62, "rate": 0.84},
        ),
        _ev_s("top_vents_slam"), master_gain=1.04, reverb=0.18,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 1.02, "lp": 190.0},
            {"name": "explosion_underwater.wav", "offset_ms": 0.0, "gain": 0.92, "lp": 2400.0, "rate": 0.96},
            {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 0.92},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 14.0, "gain": 1.04, "bp": (240.0, 6200.0), "dur": 2.45},
            {"name": "steam_catapult_hiss.wav", "offset_ms": 28.0, "gain": 0.90, "bp": (320.0, 5800.0), "dur": 2.25},
            {"name": "underwater_bubbles.wav", "offset_ms": 75.0, "gain": 0.96, "bp": (140.0, 3400.0), "dur": 2.50},
        ),
        _ev_s("air_blow_blast"), master_gain=1.18, reverb=0.22,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.56, "lp": 2000.0, "dur": 0.58},
            {"name": "metal_latch_snap.wav", "offset_ms": 28.0, "gain": 0.52},
        ),
        _ev_s("cutaway_close_2"), master_gain=0.72, reverb=0.14,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "underwater_rumble.wav", "offset_ms": 0.0, "gain": 0.88, "lp": 420.0, "rate": 1.10, "dur": 1.55},
            {"name": "underwater_bubbles.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.14, "dur": 1.55},
            {"name": "ship_hull_groan.wav", "offset_ms": 70.0, "gain": 0.64, "lp": 680.0, "rate": 1.08, "dur": 1.35},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 380.0, "gain": 0.78, "lp": 1600.0, "rate": 1.05, "dur": 1.15},
        ),
        _ev_s("buoyant_surge"), master_gain=0.96, reverb=0.20,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 1.12, "lp": 180.0, "dur": 1.85},
            {"name": "explosion_underwater.wav", "offset_ms": 0.0, "gain": 1.04, "rate": 0.88, "dur": 1.90},
            {"name": "water_splash_heavy.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 0.94, "dur": 1.90},
            {"name": "water_plunge_submerge.wav", "offset_ms": 14.0, "gain": 1.06, "rate": 0.78, "dur": 1.40},
            {"name": "underwater_bubbles.wav", "offset_ms": 80.0, "gain": 0.88, "bp": (180.0, 4200.0), "dur": 1.85},
            {"name": "water_splash_heavy.wav", "offset_ms": 170.0, "gain": 0.92, "rate": 1.14, "bp": (360.0, 6200.0), "dur": 1.70},
        ),
        _ev_s("surface_breach"), master_gain=1.24, reverb=0.24,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_deep_boom.wav", "offset_ms": 0.0, "gain": 0.96, "lp": 360.0, "dur": 0.88, "fade_out": 0.14},
            {"name": "water_splash_heavy.wav", "offset_ms": 0.0, "gain": 1.08, "rate": 0.86, "dur": 0.88, "fade_out": 0.14},
            {"name": "water_plunge_submerge.wav", "offset_ms": 28.0, "gain": 0.98, "rate": 0.82, "dur": 0.85, "fade_out": 0.14},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.86, "lp": 160.0, "dur": 0.82, "fade_out": 0.14},
        ),
        _ev_s("breach_splashdown"), master_gain=1.10, reverb=0.22,
    )

    # Clean soft-knee dynamic control & 30ms tail fade
    tail = int(round(0.03 * SR))
    buf[-tail:] *= np.linspace(1.0, 0.0, tail, dtype=np.float32)[:, None]
    buf = (np.tanh(buf * 1.14) / np.tanh(1.14)).astype(np.float32)
    peak = float(np.max(np.abs(buf))) or 1.0
    if peak > 0.94:
        buf *= 0.94 / peak
        peak = 0.94

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(np.clip(buf * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_sfx] Real CC0 Foley -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
