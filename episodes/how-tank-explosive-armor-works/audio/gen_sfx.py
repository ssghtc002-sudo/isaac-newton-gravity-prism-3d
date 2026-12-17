"""gen_sfx.py — Studio Real-Foley Engine for S2-24 `how-tank-explosive-armor-works` (0 synth, <= 350 lines).

100% genuine recorded CC0 1.0 studio WAVs via `src/studio_sfx_engine.py` locked +/-0f to `era_contract.EV`:
- Beat 1: Incoming RPG-7 rocket motor streak -> bare steel nose strike -> Mach-25 copper spear -> ordinary RHA rupture
- Beat 2: Bolted Kontakt-5 ERA bricks clank -> CNC sandwich cutaway slide -> metallic layer highlight snaps
- Beat 3: Outer flyer pierce zap -> MASSIVE C-4/RDX counter-detonation (f=999!) -> violent sideways steel plate shear & chop
- Beat 4: Broken copper fragments ricochet & splatter harmlessly off thick intact main hull + desert debris settle
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

AUDIO_DIR = Path(__file__).resolve().parent
EP_ROOT = AUDIO_DIR.parent
REPO_ROOT = EP_ROOT.parents[1]
for _p in (str(EP_ROOT / "src"), str(REPO_ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import era_contract as C  # noqa: E402
import studio_sfx_engine as SFX  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SAMPLES_DIR = AUDIO_DIR / "samples"
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _ev_s(key: str) -> float:
    return float(C.EV[key]) / float(C.FPS)


def _add_ambience(buf: np.ndarray) -> None:
    """Mode C sunlit arid proving ground wind bed ducking cleanly during enclosed CNC cutaway."""
    t_open, t_close = _ev_s("cutaway_open"), _ev_s("cutaway_close")
    SFX.place_bed(buf, "wind_rush_freefall.wav", 0.0, t_open + 0.15, gain=0.055, lo=110.0, hi=1400.0, fade_s=0.25)
    SFX.place_bed(buf, "ship_hull_groan.wav", t_open, t_close, gain=0.032, lo=45.0, hi=420.0, fade_s=0.22)
    SFX.place_bed(buf, "wind_rush_freefall.wav", t_close - 0.15, C.DURATION_S, gain=0.062, lo=110.0, hi=1450.0, fade_s=0.30)


def _beat1_rpg_and_ordinary_steel(buf: np.ndarray) -> None:
    """Beat 1 (f=1..478): Punchy RPG-7 rocket ignition & flyby -> crisp cheek impact -> Mach-25 spear -> RHA breach."""
    # Punchy RPG-7 ignition thump + streaking rocket whoosh sweeping L -> center (f=2 -> f=55)
    SFX.place_layered(
        buf,
        (
            {"name": "grenade_launcher_thump.wav", "offset_ms": 0.0, "gain": 0.88, "pan": -0.78, "rate": 1.05, "sub_hz": 58.0, "sub_gain": 0.55},
            {"name": "rpg_launch_whoosh.wav", "offset_ms": 15.0, "gain": 1.06, "pan": -0.62, "rate": 1.08, "dur": 0.92},
            {"name": "jet_afterburner_roar.wav", "offset_ms": 35.0, "gain": 0.68, "pan": -0.40, "bp": (320.0, 5200.0), "dur": 0.88},
            {"name": "bullet_whizz.wav", "offset_ms": 210.0, "gain": 0.95, "pan": -0.18, "rate": 0.96},
        ),
        t_s=0.03, master_gain=1.02, reverb=0.14,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "rpg_launch_whoosh.wav", "offset_ms": 0.0, "gain": 0.86, "pan": -0.16, "rate": 1.22, "hp": 260.0, "dur": 0.62},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 40.0, "gain": 0.72, "pan": -0.08, "rate": 1.18, "hp": 220.0, "dur": 0.52},
        ),
        t_s=_ev_s("rpg_incoming_whine"), master_gain=0.92, reverb=0.12,
    )

    # Crisp metallic PG-7VM piezo nose strike on sloped M1A2 turret cheek (f=55)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 1.16, "sub_hz": 58.0, "sub_gain": 0.72},
            {"name": "gunshot_heavy.wav", "offset_ms": 0.0, "gain": 0.82, "hp": 420.0, "rate": 1.20, "dur": 0.34},
            {"name": "explosion_crack_c4.wav", "offset_ms": 6.0, "gain": 0.94, "hp": 220.0, "dur": 0.58},
            {"name": "electric_spark_zap.wav", "offset_ms": 4.0, "gain": 0.78, "hp": 1200.0, "rate": 1.18, "dur": 0.32},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.76, "lp": 160.0, "dur": 0.52},
        ),
        t_s=_ev_s("rpg_nose_strike"), master_gain=1.14, pan=-0.05, reverb=0.16,
    )

    # Shaped-charge copper liner collapse & Mach-25 hypervelocity spear ignition (f=101)
    SFX.place_layered(
        buf,
        (
            {"name": "railgun_em_discharge.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.26, "hp": 380.0, "dur": 0.72},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 8.0, "gain": 1.02, "rate": 1.24, "hp": 240.0},
            {"name": "bullet_whizz.wav", "offset_ms": 14.0, "gain": 0.98, "rate": 1.32},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 22.0, "gain": 0.62, "bp": (1500.0, 9800.0), "dur": 1.55},
        ),
        t_s=_ev_s("copper_spear_fire"), master_gain=1.08, pan=0.05, reverb=0.14,
    )

    # Searing molten copper spear punching clean slag straight through ordinary 140mm RHA steel (f=326)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 1.22, "rate": 1.06, "sub_hz": 54.0, "sub_gain": 0.74},
            {"name": "car_crash_crunch.wav", "offset_ms": 6.0, "gain": 0.84, "hp": 260.0, "rate": 1.15, "dur": 0.68},
            {"name": "flamethrower_roar.wav", "offset_ms": 18.0, "gain": 0.82, "bp": (340.0, 6200.0), "dur": 1.35},
            {"name": "cannon_boom.wav", "offset_ms": 10.0, "gain": 0.78, "lp": 520.0, "dur": 1.15},
            {"name": "brass_casing_drop.wav", "offset_ms": 140.0, "gain": 0.62, "hp": 1100.0, "rate": 0.88, "dur": 0.85},
            {"name": "debris_fall_dirt.wav", "offset_ms": 190.0, "gain": 0.56, "hp": 580.0, "dur": 1.05},
        ),
        t_s=_ev_s("ordinary_armor_pierce"), master_gain=1.16, pan=0.08, reverb=0.18,
    )


def _beat2_era_reveal_and_cutaway(buf: np.ndarray) -> None:
    """Beat 2 (f=479..900): Bolted Kontakt-5 ERA bricks clank -> CNC sandwich cutaway -> sharp layer accents."""
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 0.94, "sub_hz": 56.0, "sub_gain": 0.62},
            {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.92, "rate": 1.04, "hp": 320.0},
            {"name": "metal_latch_snap.wav", "offset_ms": 54.0, "gain": 0.88, "rate": 1.12},
        ),
        t_s=_ev_s("era_bricks_reveal"), master_gain=1.08, pan=0.04, reverb=0.14,
    )

    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.10, "dur": 0.82},
            {"name": "pneumatic_release.wav", "offset_ms": 10.0, "gain": 0.64, "hp": 520.0, "dur": 0.62},
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.16},
        ),
        t_s=_ev_s("cutaway_open"), master_gain=0.98, reverb=0.12,
    )

    SFX.place_foley(buf, "gun_click_sear.wav", t_s=_ev_s("sandwich_layers_pulse"), gain=0.76, pan=-0.10, rate=1.24, hp=550.0)
    SFX.place_foley(buf, "metal_clank_heavy.wav", t_s=_ev_s("sandwich_layers_pulse") + 0.66, gain=0.70, pan=0.12, rate=1.24, hp=380.0, dur=0.42)


def _beat3_counter_detonation_and_flyer_chop(buf: np.ndarray) -> None:
    """Beat 3 (f=901..1524): Outer pierce -> SHARP directional ERA blast crack (f=999) -> steel shear & chop."""
    # Copper spear pierces outer steel flyer plate (f=951 -> cuts cleanly into 300ms BGM silence f=981..999!)
    SFX.place_layered(
        buf,
        (
            {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 1.36},
            {"name": "metal_impact_clang.wav", "offset_ms": 8.0, "gain": 1.08, "rate": 1.50, "hp": 450.0, "dur": 0.38},
            {"name": "electric_taser_arc.wav", "offset_ms": 12.0, "gain": 0.88, "rate": 1.28, "hp": 1100.0, "dur": 0.34},
            {"name": "railgun_em_discharge.wav", "offset_ms": 6.0, "gain": 0.72, "hp": 650.0, "dur": 0.30},
        ),
        t_s=_ev_s("outer_plate_pierce"), master_gain=1.12, pan=-0.06, reverb=0.14,
    )

    # SHARP directional ERA counter-detonation crack right on f=999 (exact BGM resume after 300ms silence!)
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.35, "rate": 1.04},
            {"name": "flashbang_bang.wav", "offset_ms": 0.0, "gain": 1.08, "hp": 520.0, "rate": 1.12, "dur": 0.52},
            {"name": "cannon_boom.wav", "offset_ms": 6.0, "gain": 1.15, "rate": 0.96, "sub_hz": 46.0, "sub_gain": 0.96},
            {"name": "explosion_deep_boom.wav", "offset_ms": 10.0, "gain": 1.18, "rate": 0.90},
            {"name": "explosion_concussion.wav", "offset_ms": 18.0, "gain": 1.05, "rate": 0.96},
            {"name": "metal_tear_rupture.wav", "offset_ms": 14.0, "gain": 0.92, "hp": 320.0, "rate": 1.14, "dur": 0.85},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 28.0, "gain": 0.82, "rate": 0.90, "dur": 1.45},
        ),
        t_s=_ev_s("era_detonate"), master_gain=1.32, pan=0.0, reverb=0.22,
    )

    # BOTH angled steel flyer plates rocketing violently sideways across the copper jet (f=1108)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 1.18, "pan": -0.36, "rate": 1.10},
            {"name": "steam_catapult_hiss.wav", "offset_ms": 8.0, "gain": 0.88, "pan": 0.24, "bp": (380.0, 5800.0), "dur": 1.35},
            {"name": "metal_scrape_slide.wav", "offset_ms": 16.0, "gain": 1.04, "pan": 0.36, "rate": 0.98, "dur": 1.75},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.92, "pan": -0.22, "rate": 1.18},
            {"name": "metal_clank_heavy.wav", "offset_ms": 40.0, "gain": 0.88, "pan": 0.22, "rate": 0.90},
        ),
        t_s=_ev_s("flyer_plates_launch"), master_gain=1.16, reverb=0.18,
    )

    # Continuous moving steel plate shear slicing & chopping the molten copper spear (f=1190..1505, peak f=1384)
    chop_t0 = _ev_s("copper_jet_chop")
    SFX.place_layered(
        buf,
        (
            {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 1.22, "dur": 1.28},
            {"name": "car_crash_crunch.wav", "offset_ms": 10.0, "gain": 0.86, "hp": 360.0, "rate": 1.26, "dur": 0.72},
            {"name": "bullet_ricochet.wav", "offset_ms": 14.0, "gain": 1.02, "pan": -0.40, "rate": 1.14},
            {"name": "electric_spark_zap.wav", "offset_ms": 26.0, "gain": 0.88, "pan": 0.34, "hp": 950.0},
            {"name": "metal_impact_clang.wav", "offset_ms": 58.0, "gain": 0.92, "pan": -0.18, "rate": 1.36, "dur": 0.50},
        ),
        t_s=chop_t0, master_gain=1.14, reverb=0.16,
    )
    for idx, dt_s in enumerate((-1.42, -0.90, -0.44, 0.22, 0.48, 0.76, 1.08, 1.42)):
        pan_i = -0.50 + 0.14 * idx
        clip_i = ("bullet_ricochet.wav", "metal_impact_clang.wav", "brass_casing_drop.wav")[idx % 3]
        SFX.place_foley(
            buf, clip_i, t_s=chop_t0 + dt_s, gain=0.76 * (0.96 ** idx), pan=pan_i,
            rate=1.04 + 0.12 * (idx % 3), hp=520.0, dur=0.42, reverb=0.12,
        )

    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.88},
            {"name": "concrete_crush.wav", "offset_ms": 32.0, "gain": 0.68, "bp": (180.0, 3200.0), "dur": 0.95},
            {"name": "debris_fall_dirt.wav", "offset_ms": 48.0, "gain": 0.74, "dur": 1.18},
        ),
        t_s=_ev_s("cutaway_close"), master_gain=0.96, reverb=0.16,
    )


def _beat4_intact_hull_splatter_payoff(buf: np.ndarray) -> None:
    """Beat 4 (f=1525..1800): Crisp broken copper fragment splatter off thick intact main hull + cooling vent."""
    t_spl = _ev_s("hull_fragment_splatter")
    SFX.place_layered(
        buf,
        (
            {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.22, "rate": 0.80, "sub_hz": 52.0, "sub_gain": 0.78},
            {"name": "metal_clank_heavy.wav", "offset_ms": 12.0, "gain": 1.02, "rate": 0.86},
            {"name": "bullet_ricochet.wav", "offset_ms": 18.0, "gain": 0.96, "pan": -0.38, "rate": 1.22},
            {"name": "brass_casing_drop.wav", "offset_ms": 42.0, "gain": 0.88, "pan": 0.34, "rate": 0.92, "hp": 900.0},
            {"name": "debris_fall_dirt.wav", "offset_ms": 88.0, "gain": 0.80, "dur": 1.75},
        ),
        t_s=t_spl, master_gain=1.18, pan=0.06, reverb=0.20,
    )
    for idx, dt_s in enumerate((0.10, 0.22, 0.35, 0.50, 0.68, 0.88)):
        SFX.place_foley(
            buf, "bullet_ricochet.wav" if idx % 2 == 0 else "brass_casing_drop.wav",
            t_s=t_spl + dt_s, gain=0.72 * (0.89 ** idx), pan=-0.52 + 0.20 * idx,
            rate=1.08 + 0.14 * (idx % 3), hp=680.0, dur=0.38, reverb=0.14,
        )
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.76, "lp": 160.0, "dur": 1.35},
            {"name": "smoke_hiss_vent.wav", "offset_ms": 25.0, "gain": 0.42, "bp": (900.0, 5600.0), "dur": 1.45},
            {"name": "debris_fall_dirt.wav", "offset_ms": 45.0, "gain": 0.56, "lp": 2400.0, "dur": 1.45},
        ),
        t_s=_ev_s("intact_hull_reveal"), master_gain=0.92, reverb=0.18,
    )


def build_sfx_stem(out_wav: Path) -> Path:
    SFX.set_episode_samples_dir(SAMPLES_DIR)
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    _add_ambience(buf)
    _beat1_rpg_and_ordinary_steel(buf)
    _beat2_era_reveal_and_cutaway(buf)
    _beat3_counter_detonation_and_flyer_chop(buf)
    _beat4_intact_hull_splatter_payoff(buf)

    # Gentle bus soft-clipping & peak safety ceiling (zero harsh digital clipping)
    buf = (np.tanh(buf * 1.15) / np.tanh(1.15)).astype(np.float32)
    peak = float(np.max(np.abs(buf)))
    if peak > 0.95:
        buf *= 0.95 / peak
        peak = 0.95
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(out_wav), SR, (np.clip(buf, -1.0, 1.0) * 32767.0).astype(np.int16))
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, real-Foley peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
