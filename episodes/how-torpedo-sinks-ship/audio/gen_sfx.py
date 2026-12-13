"""gen_sfx.py — Cinema Real-Foley Subsea Torpedo, Sonar, Magnetic Fuse, Bubble Collapse & Keel-Snap SFX (<= 260 lines).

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
import torpedo_contract as C  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _ev_s(key: str) -> float:
    return float(C.EV[key]) / float(C.FPS)


def _place_subsea_and_wake_beds(buf: np.ndarray) -> None:
    """Continuous deep subsea ocean current, Mk-48 pump-jet drive wake & post-snap surface churn."""
    t_det = _ev_s("warhead_detonate")
    t_sil0 = _ev_s("bgm_silence_start")
    t_jet = _ev_s("water_hammer_jet")
    t_snap = _ev_s("keel_snap")

    # Deep pelagic subsea pressure bed across approach -> detonation -> bubble heave (drops cleanly into silence window)
    SFX.place_bed(buf, "underwater_rumble.wav", 0.0, t_sil0 - 0.04, gain=0.14, lo=28.0, hi=250.0, fade_s=0.22, rate=0.88)
    # Mk-48 pump-jet prop cavitation & bubble wake stopping sharply at warhead detonation
    SFX.place_bed(buf, "underwater_bubbles.wav", 0.0, t_det - 0.04, gain=0.11, lo=150.0, hi=1850.0, fade_s=0.14, rate=0.96)
    SFX.place_bed(buf, "machinery_servo.wav", 0.0, t_det - 0.04, gain=0.055, lo=42.0, hi=320.0, fade_s=0.18, rate=0.58)

    # Boiling post-detonation cavity ambience through bubble heave & collapse
    SFX.place_bed(buf, "underwater_bubbles.wav", t_det + 0.15, t_sil0 - 0.05, gain=0.15, lo=110.0, hi=2100.0, fade_s=0.16, rate=0.86)

    # Climax water-hammer & above-water sinking churn
    SFX.place_bed(buf, "underwater_rumble.wav", t_jet, C.DURATION_S, gain=0.13, lo=30.0, hi=290.0, fade_s=0.18, rate=0.92)
    SFX.place_bed(buf, "underwater_bubbles.wav", t_snap, C.DURATION_S, gain=0.14, lo=160.0, hi=2900.0, fade_s=0.18, rate=1.04)


def build_sfx_stem(out_wav: Path) -> Path:
    """Assemble full 32.0s multi-layered torpedo real-Foley stem locked +/- 1f to `torpedo_contract.EV`."""
    SFX.set_episode_samples_dir(AUDIO_DIR / "samples")
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)

    _place_subsea_and_wake_beds(buf)

    # ── BEAT 1: Mk-48 Approach, Active Sonar, Under-Keel Dive & CNC Magnetic Fuse Cutaway ──
    SFX.place_layered(
        buf,
        (
            {"name": "underwater_rumble.wav", "offset_ms": 0.0, "gain": 0.56, "lp": 320.0, "rate": 0.94, "dur": 1.65},
            {"name": "underwater_bubbles.wav", "offset_ms": 20.0, "gain": 0.52, "bp": (180.0, 2200.0), "rate": 1.04, "dur": 1.55},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 40.0, "gain": 0.36, "lp": 950.0, "rate": 0.86, "dur": 1.10},
        ),
        _ev_s("torpedo_approach"), master_gain=0.76, pan=-0.22, reverb=0.22,
    )
    SFX.place_foley(buf, "sonar_ping.wav", _ev_s("sonar_ping_1"), gain=0.74, pan=0.18, rate=1.00, reverb=0.48)
    SFX.place_foley(buf, "sonar_ping.wav", _ev_s("sonar_ping_1") + 0.34, gain=0.34, pan=-0.24, rate=0.99, lp=2600.0, reverb=0.58)

    SFX.place_layered(
        buf,
        (
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.68, "lp": 1150.0, "rate": 0.82, "dur": 1.45},
            {"name": "water_plunge_submerge.wav", "offset_ms": 30.0, "gain": 0.64, "lp": 1600.0, "rate": 0.92, "dur": 1.40},
            {"name": "underwater_bubbles.wav", "offset_ms": 45.0, "gain": 0.72, "bp": (180.0, 2400.0), "rate": 1.08, "dur": 1.65},
            {"name": "ship_hull_groan.wav", "offset_ms": 140.0, "gain": 0.36, "lp": 420.0, "rate": 0.86, "dur": 1.70},
        ),
        _ev_s("torpedo_dive"), master_gain=0.88, pan=0.06, reverb=0.24,
    )

    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.68, "bp": (260.0, 3800.0), "rate": 1.12, "dur": 0.72},
            {"name": "metal_latch_snap.wav", "offset_ms": 16.0, "gain": 0.64, "rate": 0.96},
            {"name": "machinery_servo.wav", "offset_ms": 28.0, "gain": 0.46, "bp": (220.0, 2600.0), "rate": 1.18, "dur": 0.75},
        ),
        _ev_s("nose_cutaway_open"), master_gain=0.84, pan=-0.08, reverb=0.14,
    )

    SFX.place_layered(
        buf,
        (
            {"name": "electric_spark_zap.wav", "offset_ms": 0.0, "gain": 0.78, "bp": (240.0, 4800.0), "rate": 0.94, "dur": 0.95},
            {"name": "electric_taser_arc.wav", "offset_ms": 45.0, "gain": 0.62, "bp": (180.0, 3200.0), "rate": 0.86, "dur": 1.85},
            {"name": "electric_spark_zap.wav", "offset_ms": 820.0, "gain": 0.66, "bp": (320.0, 5200.0), "rate": 1.14, "dur": 0.80},
            {"name": "ship_hull_groan.wav", "offset_ms": 120.0, "gain": 0.48, "lp": 460.0, "rate": 0.82, "dur": 2.20},
        ),
        _ev_s("magnetic_flux_lock"), master_gain=0.86, pan=0.04, reverb=0.22,
    )

    SFX.place_foley(buf, "sonar_ping.wav", _ev_s("sonar_ping_2"), gain=0.72, pan=-0.16, rate=1.10, reverb=0.44)
    SFX.place_foley(buf, "sonar_ping.wav", _ev_s("sonar_ping_2") + 0.28, gain=0.58, pan=0.18, rate=1.12, reverb=0.48)

    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.62, "lp": 2800.0, "rate": 0.92, "dur": 0.58},
            {"name": "metal_clank_heavy.wav", "offset_ms": 115.0, "gain": 0.72, "lp": 2200.0, "rate": 0.90, "dur": 0.60},
            {"name": "metal_latch_snap.wav", "offset_ms": 145.0, "gain": 0.58, "rate": 0.88},
        ),
        _ev_s("nose_cutaway_close"), master_gain=0.82, reverb=0.16,
    )

    # ── BEAT 2: Open-Water PBXN-103 Subsea Warhead Detonation & 23m Gas Bubble Heave ──
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_underwater.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 0.94, "sub_hz": 44.0, "sub_gain": 0.72},
            {"name": "explosion_deep_boom.wav", "offset_ms": 0.0, "gain": 1.12, "lp": 520.0, "rate": 0.90},
            {"name": "cinema_sub_drop.wav", "offset_ms": 8.0, "gain": 1.04, "lp": 165.0, "dur": 1.95},
            {"name": "explosion_concussion.wav", "offset_ms": 12.0, "gain": 0.92, "lp": 1450.0, "rate": 0.92},
            {"name": "metal_impact_clang.wav", "offset_ms": 34.0, "gain": 0.74, "bp": (140.0, 2400.0), "rate": 0.74},
            {"name": "water_splash_heavy.wav", "offset_ms": 65.0, "gain": 0.86, "lp": 2200.0, "rate": 0.88, "dur": 2.15},
        ),
        _ev_s("warhead_detonate"), master_gain=1.22, reverb=0.26,
    )

    SFX.place_layered(
        buf,
        (
            {"name": "underwater_bubbles.wav", "offset_ms": 0.0, "gain": 0.96, "lp": 2100.0, "rate": 0.82, "dur": 2.90},
            {"name": "underwater_rumble.wav", "offset_ms": 0.0, "gain": 0.92, "lp": 340.0, "rate": 0.84, "dur": 2.85},
            {"name": "ship_hull_groan.wav", "offset_ms": 80.0, "gain": 0.88, "lp": 820.0, "rate": 0.86, "dur": 2.75},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 50.0, "gain": 0.62, "bp": (180.0, 1800.0), "rate": 0.80, "dur": 2.50},
        ),
        _ev_s("bubble_expand"), master_gain=1.02, reverb=0.24,
    )

    SFX.place_layered(
        buf,
        (
            {"name": "ship_hull_groan.wav", "offset_ms": 0.0, "gain": 0.96, "lp": 940.0, "rate": 0.78, "dur": 2.35, "sub_hz": 48.0, "sub_gain": 0.56},
            {"name": "metal_scrape_slide.wav", "offset_ms": 55.0, "gain": 0.68, "bp": (180.0, 1950.0), "rate": 0.72, "dur": 1.80},
            {"name": "underwater_rumble.wav", "offset_ms": 20.0, "gain": 0.76, "lp": 280.0, "dur": 2.15},
        ),
        _ev_s("bubble_heave_peak"), master_gain=0.98, reverb=0.24,
    )

    # ── BEAT 3: Hydrostatic Vacuum Collapse -> 300ms Silence -> 130 m/s Water-Hammer Jet & Hull Whip ──
    crush_dur = max(0.90, _ev_s("bgm_silence_start") - _ev_s("hydrostatic_crush") - 0.04)
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.88, "lp": 2200.0, "rate": 0.94, "dur": crush_dur, "fade_out": 0.05},
            {"name": "underwater_rumble.wav", "offset_ms": 0.0, "gain": 0.94, "lp": 420.0, "rate": 1.12, "dur": crush_dur, "fade_out": 0.05},
            {"name": "water_plunge_submerge.wav", "offset_ms": 120.0, "gain": 0.84, "lp": 1600.0, "rate": 0.86, "dur": max(0.5, crush_dur - 0.14), "fade_out": 0.05},
            {"name": "ship_hull_groan.wav", "offset_ms": 240.0, "gain": 0.72, "lp": 680.0, "rate": 0.92, "dur": max(0.5, crush_dur - 0.26), "fade_out": 0.05},
        ),
        _ev_s("hydrostatic_crush"), master_gain=1.00, reverb=0.20,
    )

    SFX.place_layered(
        buf,
        (
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 1.18, "lp": 175.0, "dur": 1.90},
            {"name": "explosion_underwater.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.02, "dur": 2.05},
            {"name": "water_splash_heavy.wav", "offset_ms": 0.0, "gain": 1.16, "rate": 0.96, "dur": 2.10},
            {"name": "water_plunge_submerge.wav", "offset_ms": 14.0, "gain": 1.08, "rate": 0.84, "dur": 1.55},
            {"name": "metal_impact_clang.wav", "offset_ms": 22.0, "gain": 0.96, "rate": 0.72, "sub_hz": 50.0, "sub_gain": 0.68},
            {"name": "explosion_deep_boom.wav", "offset_ms": 28.0, "gain": 0.98, "lp": 480.0, "dur": 1.85},
        ),
        _ev_s("water_hammer_jet"), master_gain=1.24, reverb=0.24,
    )

    SFX.place_layered(
        buf,
        (
            {"name": "ship_hull_groan.wav", "offset_ms": 0.0, "gain": 1.02, "lp": 1150.0, "rate": 0.80, "dur": 2.30, "sub_hz": 46.0, "sub_gain": 0.60},
            {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.76},
            {"name": "metal_clank_heavy.wav", "offset_ms": 68.0, "gain": 0.78, "rate": 0.82},
            {"name": "water_splash_heavy.wav", "offset_ms": 40.0, "gain": 0.86, "lp": 3200.0, "rate": 1.08, "dur": 1.90},
        ),
        _ev_s("hull_whip_impact"), master_gain=1.08, reverb=0.22,
    )

    # ── BEAT 4: Steel Spine Yield, Catastrophic Keel Snap Clean in Half & Ocean V-Plunge ──
    SFX.place_layered(
        buf,
        (
            {"name": "ship_hull_groan.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.76, "dur": 1.55},
            {"name": "metal_tear_rupture.wav", "offset_ms": 65.0, "gain": 0.86, "bp": (160.0, 4200.0), "rate": 0.84, "dur": 1.45},
            {"name": "metal_scrape_slide.wav", "offset_ms": 120.0, "gain": 0.72, "bp": (220.0, 3200.0), "rate": 0.78, "dur": 1.25},
        ),
        _ev_s("keel_yield_groan"), master_gain=0.98, reverb=0.22,
    )

    SFX.place_layered(
        buf,
        (
            {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 1.22, "rate": 0.90, "sub_hz": 44.0, "sub_gain": 0.74},
            {"name": "explosion_deep_boom.wav", "offset_ms": 0.0, "gain": 1.14, "lp": 620.0, "rate": 0.86},
            {"name": "metal_impact_clang.wav", "offset_ms": 14.0, "gain": 1.08, "rate": 0.70},
            {"name": "cinema_sub_drop.wav", "offset_ms": 16.0, "gain": 1.06, "lp": 160.0, "dur": 1.95},
            {"name": "metal_tear_rupture.wav", "offset_ms": 92.0, "gain": 0.94, "bp": (280.0, 5800.0), "rate": 1.08},
            {"name": "ship_hull_groan.wav", "offset_ms": 135.0, "gain": 0.92, "lp": 900.0, "rate": 0.74, "dur": 2.20},
            {"name": "water_splash_heavy.wav", "offset_ms": 110.0, "gain": 0.96, "rate": 0.92, "dur": 2.10},
        ),
        _ev_s("keel_snap"), master_gain=1.26, reverb=0.26,
    )

    plunge_dur = max(1.0, C.DURATION_S - _ev_s("ocean_plunge"))
    SFX.place_layered(
        buf,
        (
            {"name": "water_plunge_submerge.wav", "offset_ms": 0.0, "gain": 1.06, "rate": 0.82, "dur": plunge_dur, "fade_out": 0.25},
            {"name": "water_splash_heavy.wav", "offset_ms": 20.0, "gain": 1.02, "rate": 0.90, "dur": plunge_dur, "fade_out": 0.25},
            {"name": "underwater_bubbles.wav", "offset_ms": 80.0, "gain": 0.92, "lp": 2400.0, "dur": plunge_dur, "fade_out": 0.28},
            {"name": "ship_hull_groan.wav", "offset_ms": 140.0, "gain": 0.74, "lp": 620.0, "rate": 0.72, "dur": plunge_dur, "fade_out": 0.30},
        ),
        _ev_s("ocean_plunge"), master_gain=1.02, reverb=0.24,
    )

    # Clean soft-knee bus glue & 35ms tail fade
    tail = int(round(0.035 * SR))
    buf[-tail:] *= np.linspace(1.0, 0.0, tail, dtype=np.float32)[:, None]
    buf = (np.tanh(buf * 1.14) / np.tanh(1.14)).astype(np.float32)
    peak = float(np.max(np.abs(buf))) or 1.0
    if peak > 0.94:
        buf *= 0.94 / peak
        peak = 0.94

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(buf * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_sfx] Real CC0 Foley -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
