"""gen_sfx.py — Studio Real-Foley Engine for S2-04 `how-rpg-destroys-tank` (0 synth, <= 350 lines).

100% genuine recorded CC0 1.0 studio WAVs via `src/studio_sfx_engine.py` locked +/-0f to `rpg_contract.EV`:
- Beat 1 (f=1..432): RPG-7 trigger click -> recoilless tube booster kick & backblast -> muzzle exit -> 4x tail fin snap & lock
- Beat 2 (f=433..696): 10m safe-standoff fly-by -> 6-nozzle main sustainer rocket bark -> roaring acceleration toward tank
- Beat 3 (f=697..1410): Steel nose impact & CNC cutaway -> piezo crystal crush -> high-voltage jolt -> tail detonator -> RDX boom -> Mach-25 copper spear
- Beat 4 (f=1411..1920): Solid copper spear armor strike -> HERO hydrodynamic liquid-steel splash -> rear breach & interior spall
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

import rpg_contract as C  # noqa: E402
import studio_sfx_engine as SFX  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SAMPLES_DIR = AUDIO_DIR / "samples"
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _ev_s(key: str) -> float:
    return float(C.EV[key]) / float(C.FPS)


def _add_ambience(buf: np.ndarray) -> None:
    """Open sunlit armored proving ground wind bed, ducking cleanly into Beat 3 warhead CNC cutaway."""
    t_hit, t_res = _ev_s("nose_impact"), _ev_s("bgm_resume")
    SFX.place_bed(buf, "wind_rush_freefall.wav", 0.0, t_hit + 0.15, gain=0.058, lo=95.0, hi=1450.0, fade_s=0.25)
    SFX.place_bed(buf, "ship_hull_groan.wav", t_hit, t_res - 0.10, gain=0.028, lo=45.0, hi=380.0, fade_s=0.22)
    SFX.place_bed(buf, "wind_rush_freefall.wav", t_res - 0.12, C.DURATION_S, gain=0.062, lo=100.0, hi=1500.0, fade_s=0.28)
    SFX.place_bed(buf, "fire_crackle_loop.wav", _ev_s("armor_breach_exit") - 0.10, C.DURATION_S, gain=0.048, lo=320.0, hi=5200.0, fade_s=0.18)


def _beat1_booster_and_tail_fins(buf: np.ndarray) -> None:
    """Beat 1 (f=1..432): Trigger pull -> recoilless tube booster kick -> muzzle exit -> 4x spring tail fin snap."""
    # Stamped-steel RPG-7 trigger & firing pin release (f=42)
    SFX.place_layered(
        buf,
        (
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.08, "hp": 380.0},
            {"name": "metal_latch_snap.wav", "offset_ms": 10.0, "gain": 0.56, "rate": 1.32, "hp": 650.0, "dur": 0.24},
        ),
        t_s=_ev_s("trigger_pull"), master_gain=0.72, pan=-0.18, reverb=0.08,
    )

    # Recoilless 40mm steel tube booster kick + Venturi rear backblast puff (f=61)
    SFX.place_layered(
        buf,
        (
            {"name": "grenade_launcher_thump.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 0.94, "sub_hz": 56.0, "sub_gain": 0.74},
            {"name": "rpg_launch_whoosh.wav", "offset_ms": 10.0, "gain": 0.96, "rate": 1.04, "dur": 1.55},
            {"name": "pneumatic_release.wav", "offset_ms": 14.0, "gain": 0.78, "pan": -0.34, "rate": 0.92, "hp": 140.0, "dur": 0.85},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 18.0, "gain": 0.76, "pan": -0.18, "rate": 1.08, "dur": 1.10},
        ),
        t_s=_ev_s("booster_fire"), master_gain=1.12, pan=-0.06, reverb=0.16,
    )

    # PG-7V warhead clears steel launcher muzzle (f=216)
    SFX.place_layered(
        buf,
        (
            {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 1.24, "hp": 320.0, "dur": 0.45},
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.46, "rate": 1.35, "bp": (550.0, 5200.0), "dur": 0.36},
            {"name": "bullet_whizz.wav", "offset_ms": 16.0, "gain": 0.72, "rate": 0.92},
        ),
        t_s=_ev_s("tube_exit"), master_gain=0.84, pan=0.08, reverb=0.12,
    )

    # 4 spring-loaded steel stabilizing tail fins snapping open sequentially across stereo field (f=282)
    t_fin = _ev_s("fin_snap")
    SFX.place_layered(
        buf,
        (
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.26, "hp": 320.0, "dur": 0.48},
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.96, "pan": -0.36, "rate": 1.18, "hp": 420.0},
            {"name": "metal_latch_snap.wav", "offset_ms": 18.0, "gain": 0.90, "pan": 0.32, "rate": 1.32, "hp": 480.0},
            {"name": "gun_click_sear.wav", "offset_ms": 34.0, "gain": 0.88, "pan": -0.20, "rate": 1.16, "hp": 520.0},
            {"name": "metal_latch_snap.wav", "offset_ms": 50.0, "gain": 0.94, "pan": 0.26, "rate": 1.44, "hp": 520.0},
            {"name": "cable_snap_whip.wav", "offset_ms": 12.0, "gain": 0.62, "rate": 1.15, "hp": 600.0, "dur": 0.42},
        ),
        t_s=t_fin, master_gain=1.02, pan=0.04, reverb=0.12,
    )

    # Crisp 90-degree detent fin lock with spring bounce settle (f=308)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.08, "hp": 360.0},
            {"name": "metal_clank_heavy.wav", "offset_ms": 8.0, "gain": 0.48, "rate": 1.42, "hp": 550.0, "dur": 0.32},
        ),
        t_s=_ev_s("fin_lock"), master_gain=0.80, pan=0.14, reverb=0.10,
    )


def _beat2_sustainer_ignition(buf: np.ndarray) -> None:
    """Beat 2 (f=433..696): 10m safe standoff fly-by -> 6-nozzle main sustainer ignition bark & rocket roar."""
    t_10m, t_ign, t_peak, t_hit = (
        _ev_s("ten_meter_mark"), _ev_s("sustainer_ignite"), _ev_s("sustainer_boost_peak"), _ev_s("nose_impact"),
    )
    # Streaking rocket reaches 10-meter safe standoff (f=456)
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.72, "pan": -0.24, "rate": 1.12, "hp": 110.0, "dur": 1.25},
            {"name": "bullet_whizz.wav", "offset_ms": 40.0, "gain": 0.66, "pan": 0.14, "rate": 0.86},
        ),
        t_s=t_10m, master_gain=0.82, reverb=0.12,
    )

    # 6-nozzle main sustainer rocket ignition bark (f=569) roaring right to nose_impact (f=752)
    roar_dur = max(1.8, (t_hit - t_ign) + 0.04)
    SFX.place_layered(
        buf,
        (
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 1.08, "rate": 1.10, "hp": 120.0, "dur": 1.65},
            {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 1.14, "bp": (140.0, 2800.0), "dur": 0.52},
            {"name": "rpg_launch_whoosh.wav", "offset_ms": 12.0, "gain": 1.04, "rate": 0.96, "sub_hz": 50.0, "sub_gain": 0.66, "dur": min(2.10, roar_dur)},
            {"name": "rocket_engine_roar.wav", "offset_ms": 22.0, "gain": 1.02, "rate": 1.06, "hp": 65.0, "dur": roar_dur, "fade_out": 0.06},
        ),
        t_s=t_ign, master_gain=1.12, pan=-0.16, reverb=0.16,
    )

    # Full sustainer acceleration peak panning toward armored tank hull (f=603)
    boost_dur = max(1.4, (t_hit - t_peak) + 0.02)
    SFX.place_layered(
        buf,
        (
            {"name": "jet_afterburner_roar.wav", "offset_ms": 0.0, "gain": 0.88, "pan": 0.18, "rate": 1.08, "bp": (85.0, 3600.0), "dur": boost_dur, "fade_out": 0.05},
            {"name": "flamethrower_roar.wav", "offset_ms": 30.0, "gain": 0.64, "pan": 0.06, "rate": 1.02, "bp": (120.0, 2900.0), "dur": boost_dur - 0.05, "fade_out": 0.05},
        ),
        t_s=t_peak, master_gain=0.98, reverb=0.16,
    )


def _beat3_piezo_and_munroe(buf: np.ndarray) -> None:
    """Beat 3 (f=697..1410): Steel nose impact -> piezo crush -> electric jolt -> tail detonator -> RDX boom -> copper spear."""
    t_hit, t_piezo, t_jolt, t_det = (
        _ev_s("nose_impact"), _ev_s("piezo_crush"), _ev_s("electric_jolt"), _ev_s("tail_detonator"),
    )
    t_he, t_cone, t_spear, t_sil0 = (
        _ev_s("he_detonation"), _ev_s("copper_cone_collapse"), _ev_s("spear_formation"), _ev_s("bgm_silence_start"),
    )

    # Heavy RHA tank steel impact crunch + CNC warhead cutaway opening (f=752)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.16, "rate": 0.94, "sub_hz": 56.0, "sub_gain": 0.74},
            {"name": "car_crash_crunch.wav", "offset_ms": 4.0, "gain": 0.86, "rate": 1.12, "hp": 140.0, "dur": 0.85},
            {"name": "metal_clank_heavy.wav", "offset_ms": 14.0, "gain": 0.82, "rate": 0.88, "dur": 0.95},
            {"name": "metal_scrape_slide.wav", "offset_ms": 36.0, "gain": 0.56, "rate": 1.18, "bp": (420.0, 5200.0), "dur": 0.65},
        ),
        t_s=t_hit, master_gain=1.14, pan=0.06, reverb=0.16,
    )

    # Razor-crisp ceramic piezoelectric crystal crush & initial voltage spark (f=866)
    SFX.place_layered(
        buf,
        (
            {"name": "glass_crack_impact.wav", "offset_ms": 0.0, "gain": 1.06, "rate": 1.38, "hp": 1400.0, "dur": 0.62},
            {"name": "bottle_smash.wav", "offset_ms": 10.0, "gain": 0.76, "rate": 1.56, "hp": 2200.0, "dur": 0.44},
            {"name": "electric_spark_zap.wav", "offset_ms": 18.0, "gain": 0.88, "rate": 1.24, "hp": 900.0, "dur": 0.55},
        ),
        t_s=t_piezo, master_gain=1.02, pan=0.22, reverb=0.12,
    )

    # High-voltage piezo electric jolt racing straight back from nose (+R) to tail detonator (-L) (f=984..1082)
    jolt_dur = max(0.60, t_det - t_jolt)
    SFX.place_layered(
        buf,
        (
            {"name": "electric_taser_arc.wav", "offset_ms": 0.0, "gain": 1.08, "rate": 1.12, "hp": 420.0, "dur": jolt_dur, "fade_out": 0.04},
            {"name": "railgun_em_discharge.wav", "offset_ms": 12.0, "gain": 0.54, "rate": 1.32, "bp": (800.0, 6800.0), "dur": jolt_dur, "fade_out": 0.05},
        ),
        t_s=t_jolt, master_gain=0.98, pan=0.0, reverb=0.12,
    )
    for idx, (frac, pan_i) in enumerate(((0.00, 0.56), (0.26, 0.22), (0.54, -0.18), (0.80, -0.52))):
        SFX.place_foley(
            buf, "electric_spark_zap.wav", t_s=t_jolt + frac * jolt_dur,
            gain=0.72 + 0.05 * idx, pan=pan_i, rate=1.18 + 0.14 * idx, hp=1050.0, dur=0.38, reverb=0.10,
        )

    # Tail detonator primer cap pop & flash (f=1082)
    SFX.place_layered(
        buf,
        (
            {"name": "gunshot_pistol.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.28, "hp": 320.0, "dur": 0.48},
            {"name": "electric_spark_zap.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.42, "hp": 1100.0, "dur": 0.35},
            {"name": "metal_latch_snap.wav", "offset_ms": 6.0, "gain": 0.68, "rate": 1.25},
        ),
        t_s=t_det, master_gain=0.96, pan=-0.26, reverb=0.14,
    )

    # MASSIVE RDX / Comp-B shaped-charge detonation wave behind copper cone (f=1138)
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.24, "rate": 1.00},
            {"name": "explosion_deep_boom.wav", "offset_ms": 8.0, "gain": 1.22, "rate": 0.92, "sub_hz": 45.0, "sub_gain": 0.90},
            {"name": "explosion_concussion.wav", "offset_ms": 14.0, "gain": 1.10, "rate": 0.96},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.92, "lp": 160.0, "dur": 1.55},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 24.0, "gain": 0.82, "rate": 0.90, "dur": 1.55},
        ),
        t_s=t_he, master_gain=1.24, pan=-0.04, reverb=0.20,
    )

    # Hollow copper cone collapsing inside-out -> Mach-25 hypervelocity solid copper spear (f=1236 -> 1326 -> 1392)
    cone_dur = max(1.1, t_sil0 - t_cone)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_tear_rupture.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 1.18, "bp": (260.0, 5800.0), "dur": min(1.85, cone_dur)},
            {"name": "metal_scrape_slide.wav", "offset_ms": 20.0, "gain": 0.84, "rate": 1.36, "hp": 480.0, "dur": min(1.75, cone_dur)},
            {"name": "cinema_riser_tension.wav", "offset_ms": 10.0, "gain": 0.72, "rate": 1.22, "bp": (220.0, 5600.0), "dur": cone_dur - 0.04, "fade_out": 0.05},
        ),
        t_s=t_cone, master_gain=0.98, pan=0.0, reverb=0.14,
    )
    spear_dur = max(0.70, t_sil0 - t_spear - 0.02)
    SFX.place_layered(
        buf,
        (
            {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.32},
            {"name": "railgun_em_discharge.wav", "offset_ms": 10.0, "gain": 0.74, "rate": 1.34, "bp": (750.0, 7400.0), "dur": spear_dur, "fade_out": 0.04},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 16.0, "gain": 0.62, "rate": 1.28, "hp": 1600.0, "dur": spear_dur, "fade_out": 0.04},
        ),
        t_s=t_spear, master_gain=0.96, pan=0.08, reverb=0.12,
    )


def _beat4_hydrodynamic_liquid_steel(buf: np.ndarray) -> None:
    """Beat 4 (f=1411..1920): Solid copper spear strike -> HERO hydrodynamic liquid-steel splash -> rear breach."""
    t_strike, t_splash, t_breach = _ev_s("spear_strike_armor"), _ev_s("hydro_splash_peak"), _ev_s("armor_breach_exit")

    # Mach-25 solid copper spear impacts 260mm RHA tank steel front face (f=1460)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 0.84, "sub_hz": 48.0, "sub_gain": 0.84},
            {"name": "explosion_crack_c4.wav", "offset_ms": 4.0, "gain": 0.88, "rate": 1.06, "hp": 180.0, "dur": 0.75},
            {"name": "metal_tear_rupture.wav", "offset_ms": 12.0, "gain": 1.04, "rate": 0.96, "dur": 1.85},
            {"name": "bullet_ricochet.wav", "offset_ms": 20.0, "gain": 0.78, "pan": -0.32, "rate": 1.14},
        ),
        t_s=t_strike, master_gain=1.14, pan=0.04, reverb=0.18,
    )

    # Crushing >100 GPa kinetic pressure groaning & shearing deep through solid steel armor (f=1490..1760)
    SFX.place_layered(
        buf,
        (
            {"name": "ship_hull_groan.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.88, "bp": (75.0, 1400.0), "dur": 2.40},
            {"name": "metal_scrape_slide.wav", "offset_ms": 40.0, "gain": 0.84, "rate": 0.86, "bp": (220.0, 3800.0), "dur": 2.10},
            {"name": "metal_tear_rupture.wav", "offset_ms": 1200.0, "gain": 0.92, "rate": 0.92, "dur": 2.00},
        ),
        t_s=t_strike + 0.45, master_gain=0.96, pan=0.0, reverb=0.16,
    )

    # HERO MONEY-SHOT: Visceral hydrodynamic liquid-steel splash & petal curl (surge at -0.65s -> peak at f=1794)
    SFX.place_layered(
        buf,
        (
            {"name": "water_plunge_submerge.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 0.88, "bp": (140.0, 3600.0)},
            {"name": "mud_squelch.wav", "offset_ms": 35.0, "gain": 0.88, "rate": 0.82, "bp": (180.0, 2600.0)},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.86, "lp": 150.0, "dur": 1.45},
        ),
        t_s=t_splash - 0.65, master_gain=1.06, pan=-0.06, reverb=0.18,
    )
    SFX.place_layered(
        buf,
        (
            {"name": "water_splash_heavy.wav", "offset_ms": 0.0, "gain": 1.22, "rate": 0.90, "bp": (160.0, 4800.0)},
            {"name": "explosion_underwater.wav", "offset_ms": 6.0, "gain": 1.16, "rate": 0.94, "sub_hz": 44.0, "sub_gain": 0.88},
            {"name": "metal_impact_clang.wav", "offset_ms": 14.0, "gain": 0.94, "rate": 0.78, "dur": 1.25},
            {"name": "water_plunge_submerge.wav", "offset_ms": 48.0, "gain": 0.86, "pan": 0.24, "rate": 1.24, "hp": 950.0},
        ),
        t_s=t_splash, master_gain=1.22, pan=0.04, reverb=0.22,
    )

    # Rear armor breach exit + glowing spall spray into tank crew compartment (f=1850)
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 1.06, "rate": 1.02, "dur": 1.15},
            {"name": "metal_tear_rupture.wav", "offset_ms": 8.0, "gain": 0.98, "rate": 1.14, "dur": 1.10},
            {"name": "debris_fall_dirt.wav", "offset_ms": 40.0, "gain": 0.78, "hp": 420.0, "dur": 1.10},
        ),
        t_s=t_breach, master_gain=1.08, pan=0.06, reverb=0.20,
    )
    for idx, (dt_s, pan_i) in enumerate(((0.06, -0.44), (0.16, 0.36), (0.28, -0.22), (0.42, 0.48), (0.58, -0.14))):
        SFX.place_foley(
            buf, "bullet_ricochet.wav" if idx % 2 == 0 else "brass_casing_drop.wav",
            t_s=t_breach + dt_s, gain=0.66 * (0.90 ** idx), pan=pan_i,
            rate=1.05 + 0.14 * (idx % 3), hp=580.0, dur=0.42, reverb=0.14,
        )


def build_sfx_stem(out_wav: Path = SFX_WAV) -> Path:
    SFX.set_episode_samples_dir(SAMPLES_DIR)
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    _add_ambience(buf)
    _beat1_booster_and_tail_fins(buf)
    _beat2_sustainer_ignition(buf)
    _beat3_piezo_and_munroe(buf)
    _beat4_hydrodynamic_liquid_steel(buf)

    n_fi, n_fo = int(round(0.012 * SR)), int(round(0.18 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    buf = (np.tanh(buf * 1.14) / np.tanh(1.14)).astype(np.float32)
    peak = float(np.max(np.abs(buf))) or 1.0
    if peak > 0.95:
        buf *= 0.95 / peak
        peak = 0.95

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(buf * 32767.0, -32768, 32767).astype(np.int16).tobytes())
    print(f"[gen_sfx] Wrote {out_wav.name} ({C.DURATION_S:.2f}s, real-Foley peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
