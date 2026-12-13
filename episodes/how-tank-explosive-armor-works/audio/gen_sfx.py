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
    """Beat 1 (f=1..478): 4.83m streaking RPG-7 -> bare M1A2 strike -> Mach-25 copper spear -> RHA molten breach."""
    # Incoming RPG-7 rocket motor launch & streaking pass-by sweeping L -> center (f=2 -> f=55)
    SFX.place_layered(
        buf,
        (
            {"name": "rpg_launch_whoosh.wav", "offset_ms": 0.0, "gain": 0.92, "pan": -0.68, "rate": 1.06, "dur": 0.95},
            {"name": "rocket_engine_roar.wav", "offset_ms": 40.0, "gain": 0.62, "pan": -0.45, "bp": (260.0, 4600.0), "dur": 0.92},
            {"name": "bullet_whizz.wav", "offset_ms": 220.0, "gain": 0.85, "pan": -0.22, "rate": 0.92},
        ),
        t_s=0.04, master_gain=0.95, reverb=0.14,
    )
    SFX.place_foley(
        buf, "rpg_launch_whoosh.wav", t_s=_ev_s("rpg_incoming_whine"),
        gain=0.78, pan=-0.18, rate=1.18, hp=240.0, dur=0.75, reverb=0.12,
    )

    # PG-7V piezo nose strike on bare M1A2 steel armor (f=55)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 1.12, "sub_hz": 58.0, "sub_gain": 0.65},
            {"name": "explosion_crack_c4.wav", "offset_ms": 6.0, "gain": 0.88, "hp": 180.0, "dur": 0.65},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.72, "lp": 160.0, "dur": 0.55},
        ),
        t_s=_ev_s("rpg_nose_strike"), master_gain=1.08, pan=-0.06, reverb=0.16,
    )

    # Shaped-charge copper cone collapse & Mach-25 hypervelocity copper spear ignition (f=101)
    SFX.place_layered(
        buf,
        (
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.24, "hp": 220.0},
            {"name": "bullet_whizz.wav", "offset_ms": 14.0, "gain": 0.92, "rate": 1.28},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 20.0, "gain": 0.58, "bp": (1400.0, 9800.0), "dur": 1.65},
            {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 0.64, "bp": (420.0, 6200.0), "dur": 0.48},
        ),
        t_s=_ev_s("copper_spear_fire"), master_gain=1.02, pan=0.05, reverb=0.14,
    )

    # Searing molten copper spear punching clean molten slag straight through ordinary 120mm RHA steel (f=326)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.04, "sub_hz": 54.0, "sub_gain": 0.68},
            {"name": "metal_impact_clang.wav", "offset_ms": 8.0, "gain": 0.88, "rate": 0.86},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 22.0, "gain": 0.94, "rate": 0.96, "dur": 1.45},
            {"name": "explosion_deep_boom.wav", "offset_ms": 12.0, "gain": 0.72, "lp": 650.0, "dur": 1.30},
            {"name": "debris_fall_dirt.wav", "offset_ms": 180.0, "gain": 0.52, "hp": 600.0, "dur": 1.15},
        ),
        t_s=_ev_s("ordinary_armor_pierce"), master_gain=1.12, pan=0.08, reverb=0.18,
    )


def _beat2_era_reveal_and_cutaway(buf: np.ndarray) -> None:
    """Beat 2 (f=479..900): Bolted Kontakt-5 ERA bricks reveal -> CNC sandwich cutaway -> sequential highlight ticks."""
    # Heavy bolted angled steel ERA brick array lock-in (f=513)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 1.06, "rate": 0.92, "sub_hz": 56.0, "sub_gain": 0.58},
            {"name": "metal_latch_snap.wav", "offset_ms": 26.0, "gain": 0.86, "rate": 1.08},
            {"name": "metal_impact_clang.wav", "offset_ms": 58.0, "gain": 0.56, "rate": 1.18, "hp": 320.0, "dur": 0.45},
        ),
        t_s=_ev_s("era_bricks_reveal"), master_gain=1.04, pan=0.04, reverb=0.14,
    )

    # Crisp CNC cutaway cover sliding open to expose Steel-Explosive-Steel sandwich (f=691)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.08, "dur": 0.85},
            {"name": "pneumatic_release.wav", "offset_ms": 12.0, "gain": 0.52, "hp": 520.0, "dur": 0.65},
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.24},
        ),
        t_s=_ev_s("cutaway_open"), master_gain=0.92, reverb=0.12,
    )

    # Sequential layer highlight accents on Golden C-4/RDX & two flat steel plates (f=796 & f=840)
    SFX.place_foley(buf, "metal_latch_snap.wav", t_s=_ev_s("sandwich_layers_pulse"), gain=0.66, pan=-0.10, rate=1.34, hp=600.0)
    SFX.place_foley(buf, "metal_clank_heavy.wav", t_s=_ev_s("sandwich_layers_pulse") + 0.68, gain=0.62, pan=0.12, rate=1.22, hp=350.0, dur=0.45)


def _beat3_counter_detonation_and_flyer_chop(buf: np.ndarray) -> None:
    """Beat 3 (f=901..1524): Outer plate pierce -> MASSIVE ERA counter-blast -> violent sideways flyer shear & chop."""
    # Copper spear pierces outer steel flyer plate (f=951, rings cleanly into 300ms BGM silence f=981..999!)
    SFX.place_layered(
        buf,
        (
            {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.32},
            {"name": "metal_impact_clang.wav", "offset_ms": 10.0, "gain": 0.98, "rate": 1.48, "hp": 420.0, "dur": 0.42},
            {"name": "electric_spark_zap.wav", "offset_ms": 14.0, "gain": 0.82, "rate": 1.25, "hp": 1100.0, "dur": 0.36},
        ),
        t_s=_ev_s("outer_plate_pierce"), master_gain=1.08, pan=-0.06, reverb=0.14,
    )

    # MASSIVE ERA counter-detonation right on f=999 (exact BGM resume after 300ms silence!)
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.28, "rate": 1.00},
            {"name": "explosion_deep_boom.wav", "offset_ms": 8.0, "gain": 1.22, "rate": 0.92, "sub_hz": 46.0, "sub_gain": 0.92},
            {"name": "explosion_concussion.wav", "offset_ms": 16.0, "gain": 1.12, "rate": 0.96},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.98, "lp": 150.0},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 28.0, "gain": 0.84, "rate": 0.88, "dur": 1.60},
        ),
        t_s=_ev_s("era_detonate"), master_gain=1.28, pan=0.0, reverb=0.22,
    )

    # BOTH angled steel flyer plates rocketing violently outward & laterally across the copper jet (f=1108)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 1.10, "pan": -0.35, "rate": 1.08},
            {"name": "metal_scrape_slide.wav", "offset_ms": 18.0, "gain": 0.96, "pan": 0.35, "rate": 0.94, "dur": 1.85},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.88, "pan": -0.20, "rate": 1.14},
            {"name": "metal_clank_heavy.wav", "offset_ms": 42.0, "gain": 0.82, "pan": 0.22, "rate": 0.88},
        ),
        t_s=_ev_s("flyer_plates_launch"), master_gain=1.12, reverb=0.18,
    )

    # Continuous moving steel slicing, chopping & shattering the molten copper spear (f=1190..1505, peak at f=1384)
    chop_t0 = _ev_s("copper_jet_chop")
    SFX.place_layered(
        buf,
        (
            {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 1.18, "dur": 1.35},
            {"name": "bullet_ricochet.wav", "offset_ms": 15.0, "gain": 0.95, "pan": -0.38, "rate": 1.10},
            {"name": "electric_spark_zap.wav", "offset_ms": 30.0, "gain": 0.82, "pan": 0.32, "hp": 900.0},
            {"name": "metal_impact_clang.wav", "offset_ms": 65.0, "gain": 0.86, "pan": -0.18, "rate": 1.32, "dur": 0.55},
        ),
        t_s=chop_t0, master_gain=1.10, reverb=0.16,
    )
    # Rhythmic sheared copper shard ricochets across Beat 3B-3C
    for idx, dt_s in enumerate((-1.45, -0.92, -0.45, 0.24, 0.52, 0.82, 1.15, 1.48)):
        pan_i = -0.48 + 0.14 * idx
        SFX.place_foley(
            buf, "bullet_ricochet.wav" if idx % 2 == 0 else "metal_impact_clang.wav",
            t_s=chop_t0 + dt_s, gain=0.68 * (0.95 ** idx), pan=pan_i,
            rate=1.02 + 0.12 * (idx % 3), hp=480.0, dur=0.45, reverb=0.12,
        )

    # Main hull lock & blown casing debris drop right before Beat 4 exterior reveal (f=1518)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.86},
            {"name": "debris_fall_dirt.wav", "offset_ms": 40.0, "gain": 0.72, "dur": 1.25},
        ),
        t_s=_ev_s("cutaway_close"), master_gain=0.92, reverb=0.16,
    )


def _beat4_intact_hull_splatter_payoff(buf: np.ndarray) -> None:
    """Beat 4 (f=1525..1800): Broken copper fragments splatter harmlessly off unbreached thick RHA hull."""
    t_spl = _ev_s("hull_fragment_splatter")
    SFX.place_layered(
        buf,
        (
            {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.15, "rate": 0.78, "sub_hz": 52.0, "sub_gain": 0.76},
            {"name": "metal_clank_heavy.wav", "offset_ms": 14.0, "gain": 0.96, "rate": 0.84},
            {"name": "bullet_ricochet.wav", "offset_ms": 22.0, "gain": 0.88, "pan": -0.35, "rate": 1.18},
            {"name": "debris_fall_dirt.wav", "offset_ms": 95.0, "gain": 0.78, "dur": 1.80},
        ),
        t_s=t_spl, master_gain=1.14, pan=0.06, reverb=0.20,
    )
    for idx, dt_s in enumerate((0.12, 0.25, 0.39, 0.56, 0.74, 0.96)):
        SFX.place_foley(
            buf, "bullet_ricochet.wav", t_s=t_spl + dt_s,
            gain=0.64 * (0.88 ** idx), pan=-0.50 + 0.20 * idx,
            rate=1.08 + 0.14 * (idx % 3), hp=650.0, dur=0.38, reverb=0.14,
        )
    # Heroic intact desert tank payoff settle (f=1689)
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.72, "lp": 160.0, "dur": 1.40},
            {"name": "debris_fall_dirt.wav", "offset_ms": 40.0, "gain": 0.54, "lp": 2400.0, "dur": 1.50},
        ),
        t_s=_ev_s("intact_hull_reveal"), master_gain=0.88, reverb=0.18,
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
