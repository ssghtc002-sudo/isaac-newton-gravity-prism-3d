"""gen_sfx.py — Cinema V2 Hollywood IMAX Tank Real-Foley Engine for S2-05 (0 synth, <= 345 lines).

100% genuine recorded CC0 1.0 studio WAVs from `assets/sfx_library/` via `src/studio_sfx_engine.py`,
precision-calibrated for dynamic headroom & synced +/-0f to `tank_contract.EV`:
- Beat 1: 45-lb shell steel slide -> solid chamber thud -> forged steel breechblock slam-lock
- Beat 2: Gunner firing sear -> 28V electric primer arc -> rapid combustible casing burn roar -> clean 300ms breath
- Beat 3: 4-layer seismic 80,000 PSI 120mm cannon climax -> Mach-5 crack & 3x sabot peel -> 50-ton hydraulic recoil
- Beat 4: Compressed nitrogen glide return -> breech drop -> hot steel stub double-bounce clang -> next shell ready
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

import studio_sfx_engine as SFX  # noqa: E402
import tank_contract as C  # noqa: E402

SR = SFX.SR
N_SAMPLES = int(round(C.DURATION_S * SR))
SFX_WAV = AUDIO_DIR / "output" / "sfx_stem.wav"


def _ev_s(key: str) -> float:
    return float(C.EV[key]) / float(C.FPS)


def _add_ambience(buf: np.ndarray) -> None:
    """Tight armored turret hum gated cleanly before 300ms silence -> open desert wind -> turret return."""
    t_sil0 = _ev_s("bgm_silence_start")
    t_fire = _ev_s("cannon_fire")
    t_ext_end = 1175.0 / float(C.FPS)
    SFX.place_bed(buf, "ship_hull_groan.wav", 0.0, t_sil0 - 0.04, gain=0.024, lo=45.0, hi=260.0, fade_s=0.14)
    SFX.place_bed(buf, "machinery_servo.wav", 0.0, t_sil0 - 0.06, gain=0.014, lo=110.0, hi=620.0, fade_s=0.16, rate=0.74)
    SFX.place_bed(buf, "wind_rush_freefall.wav", t_fire + 0.02, t_ext_end + 0.08, gain=0.058, lo=120.0, hi=1600.0, fade_s=0.18)
    SFX.place_bed(buf, "ship_hull_groan.wav", t_ext_end - 0.04, C.DURATION_S, gain=0.024, lo=45.0, hi=260.0, fade_s=0.22)
    SFX.place_bed(buf, "machinery_servo.wav", t_ext_end, C.DURATION_S, gain=0.014, lo=110.0, hi=620.0, fade_s=0.24, rate=0.74)


def _beat1_load_and_breech_lock(buf: np.ndarray) -> None:
    """Beat 1 (f=1..450): Heavy 45-lb shell steel slide -> solid chamber thud -> forged steel breechblock slam-lock."""
    t_ram0, t_ram1 = _ev_s("shell_ram_start"), _ev_s("shell_ram_thud")
    ram_span = max(0.8, t_ram1 - t_ram0)
    # Compensate 321ms onset on metal_scrape_slide so steel-on-steel glide starts immediately on ram
    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.62, "pan": -0.32, "rate": 0.84,
             "bp": (280.0, 3600.0), "dur": min(1.85, ram_span * 0.72), "fade_in": 0.05, "fade_out": 0.14},
            {"name": "gun_cock_slide.wav", "offset_ms": 540.0, "gain": 0.50, "pan": -0.18, "rate": 0.72, "lp": 2800.0},
            {"name": "metal_scrape_slide.wav", "offset_ms": max(0.0, (ram_span - 1.38) * 1000.0), "gain": 0.74,
             "pan": -0.08, "rate": 0.98, "bp": (340.0, 4200.0), "dur": 1.32, "fade_in": 0.08, "fade_out": 0.04},
        ),
        t_s=max(0.0, t_ram0 - 0.18), master_gain=0.58, reverb=0.14,
    )

    # Heavy 45-lb shell seating thud into 120mm steel chamber (f=186)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.80, "sub_hz": 50.0, "sub_gain": 0.58},
            {"name": "punch_hit_heavy.wav", "offset_ms": 2.0, "gain": 0.82, "rate": 0.76, "lp": 520.0, "dur": 0.48},
            {"name": "metal_latch_snap.wav", "offset_ms": 14.0, "gain": 0.86, "rate": 0.96, "hp": 520.0},
        ),
        t_s=t_ram1, master_gain=0.78, pan=-0.04, reverb=0.14,
    )

    # Forged vertical steel breechblock accelerating upward in guideways (f=264..312)
    wedge_span = max(0.35, _ev_s("breech_clank") - _ev_s("breech_wedge_start"))
    SFX.place_layered(
        buf,
        (
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 0.90, "dur": wedge_span, "fade_out": 0.04},
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.70, "rate": 1.24,
             "bp": (460.0, 4800.0), "dur": max(0.28, wedge_span), "fade_out": 0.03},
        ),
        t_s=max(0.0, _ev_s("breech_wedge_start") - 0.12), master_gain=0.62, pan=0.04, reverb=0.12,
    )

    # Thunderous forged-steel vertical breechblock SLAM-LOCK (f=312)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 1.06, "hp": 620.0},
            {"name": "metal_impact_clang.wav", "offset_ms": 4.0, "gain": 0.84, "rate": 0.96, "dur": 0.82},
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.84, "sub_hz": 46.0, "sub_gain": 0.68},
            {"name": "punch_hit_heavy.wav", "offset_ms": 2.0, "gain": 0.78, "rate": 0.70, "lp": 320.0, "dur": 0.42},
        ),
        t_s=_ev_s("breech_clank"), master_gain=0.84, pan=0.0, reverb=0.16,
    )


def _beat2_electric_primer_and_burn(buf: np.ndarray) -> None:
    """Beat 2 (f=451..918): Gunner sear -> razor 28V electric primer arc -> rapid combustible casing burn roar."""
    # Gunner firing trigger / solenoid sear snap (f=498)
    SFX.place_layered(
        buf,
        (
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 1.15, "pan": 0.18, "rate": 1.02, "hp": 320.0},
            {"name": "metal_latch_snap.wav", "offset_ms": 8.0, "gain": 0.72, "pan": 0.14, "rate": 1.48, "hp": 1100.0, "dur": 0.24},
        ),
        t_s=_ev_s("gunner_fire"), master_gain=0.68, reverb=0.10,
    )

    # Razor-sharp 28V electric primer arc snap into base flash tube (f=558)
    SFX.place_layered(
        buf,
        (
            {"name": "electric_spark_zap.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 1.12, "hp": 480.0},
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.32, "hp": 800.0},
            {"name": "electric_taser_arc.wav", "offset_ms": 8.0, "gain": 0.88, "rate": 1.18,
             "bp": (1100.0, 11500.0), "dur": 0.56, "fade_out": 0.08},
        ),
        t_s=_ev_s("electric_snap"), master_gain=0.80, pan=-0.04, reverb=0.12,
    )

    # Combustible cellulose-nitrocellulose casing rapid burn roar — trimmed cleanly before 300ms silence!
    t_ign = _ev_s("propellant_ignite")
    t_sil0 = _ev_s("bgm_silence_start")
    burn_dur = max(1.0, (t_sil0 - 0.05) - t_ign)
    SFX.place_layered(
        buf,
        (
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.14, "sub_hz": 54.0, "sub_gain": 0.44,
             "dur": min(1.65, burn_dur), "fade_out": 0.14},
            {"name": "explosion_crack_c4.wav", "offset_ms": 6.0, "gain": 0.52, "rate": 1.18, "hp": 220.0,
             "dur": 0.58, "fade_out": 0.14},
            {"name": "flamethrower_roar.wav", "offset_ms": 38.0, "gain": 0.54, "rate": 1.06, "bp": (120.0, 3800.0),
             "dur": max(0.6, burn_dur - 0.04), "fade_in": 0.06, "fade_out": 0.14},
            {"name": "fire_crackle_loop.wav", "offset_ms": 20.0, "gain": 0.56, "bp": (1600.0, 9800.0),
             "dur": max(0.6, burn_dur - 0.02), "fade_in": 0.05, "fade_out": 0.12},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": max(0.0, (burn_dur - 1.45) * 1000.0), "gain": 0.42,
             "bp": (1400.0, 8800.0), "dur": min(1.42, burn_dur), "fade_in": 0.35, "fade_out": 0.08},
        ),
        t_s=t_ign, master_gain=0.72, reverb=0.14,
    )


def _beat3_cannon_boom_sabot_recoil(buf: np.ndarray) -> None:
    """Beat 3 (f=918..1410): 4-layer seismic 120mm cannon climax -> Mach-5 sabot peel -> 50-ton hydraulic recoil."""
    # HERO IMAX CLIMAX: 80,000 PSI 120mm Tank Cannon 4-Layer Seismic Blast right after exact 300ms BGM silence!
    SFX.place_layered(
        buf,
        (
            {"name": "cannon_boom.wav", "offset_ms": 0.0, "gain": 1.04, "rate": 0.90, "sub_hz": 42.0, "sub_gain": 0.72},
            {"name": "explosion_deep_boom.wav", "offset_ms": 5.0, "gain": 0.86, "rate": 0.86, "dur": 2.40, "fade_out": 0.24},
            {"name": "explosion_concussion.wav", "offset_ms": 12.0, "gain": 0.76, "rate": 0.95, "hp": 90.0, "dur": 1.85, "fade_out": 0.22},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.78, "lp": 140.0, "dur": 1.45, "fade_out": 0.20},
            {"name": "gunshot_heavy.wav", "offset_ms": 0.0, "gain": 0.58, "rate": 0.92, "hp": 380.0, "dur": 0.55, "fade_out": 0.12},
        ),
        t_s=_ev_s("cannon_fire"), master_gain=0.92, pan=0.0, reverb=0.22,
    )

    # Mach-5 tungsten dart supersonic muzzle crack & hypersonic shock flyby (f=996)
    SFX.place_layered(
        buf,
        (
            {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 1.24, "pan": -0.22, "hp": 260.0},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 12.0, "gain": 0.72, "rate": 1.28, "pan": 0.22, "dur": 0.95, "fade_out": 0.14},
            {"name": "gunshot_rifle.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 1.18, "hp": 450.0, "dur": 0.52, "fade_out": 0.10},
        ),
        t_s=_ev_s("muzzle_exit"), master_gain=0.78, reverb=0.14,
    )

    # 3x symmetrical CNC aluminum sabot petals snapping & peeling in Mach-5 slipstream (f=1074)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.46, "pan": -0.68, "hp": 1150.0},
            {"name": "bullet_whizz.wav", "offset_ms": 6.0, "gain": 0.88, "rate": 1.32, "pan": -0.66},
            {"name": "metal_latch_snap.wav", "offset_ms": 34.0, "gain": 0.92, "rate": 1.32, "pan": 0.0, "hp": 1150.0},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 18.0, "gain": 0.80, "rate": 1.20, "pan": 0.0, "dur": 1.10, "fade_out": 0.16},
            {"name": "metal_latch_snap.wav", "offset_ms": 66.0, "gain": 0.90, "rate": 1.22, "pan": 0.68, "hp": 1150.0},
            {"name": "bullet_whizz.wav", "offset_ms": 72.0, "gain": 0.84, "rate": 1.16, "pan": 0.68},
        ),
        t_s=_ev_s("sabot_shed"), master_gain=0.78, reverb=0.14,
    )

    # Violent 50-ton hydraulic recoil slam back into turret cradle (f=1188)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.74, "sub_hz": 45.0, "sub_gain": 0.66},
            {"name": "punch_hit_heavy.wav", "offset_ms": 3.0, "gain": 0.84, "rate": 0.72, "lp": 500.0, "dur": 0.50},
        ),
        t_s=_ev_s("recoil_kick"), master_gain=0.82, reverb=0.16,
    )

    # 50-ton hydraulic cylinder compression soak (f=1206..1332)
    groan_dur = max(1.2, _ev_s("recoil_peak") - _ev_s("hydraulic_groan") + 0.12)
    SFX.place_layered(
        buf,
        (
            {"name": "hydraulic_hiss.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 0.94, "bp": (320.0, 6200.0),
             "dur": groan_dur, "fade_in": 0.04, "fade_out": 0.12},
            {"name": "ship_hull_groan.wav", "offset_ms": 18.0, "gain": 0.78, "rate": 0.84, "bp": (55.0, 820.0),
             "dur": groan_dur, "fade_in": 0.06, "fade_out": 0.12},
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.60, "rate": 0.78, "bp": (180.0, 2400.0),
             "dur": groan_dur, "fade_in": 0.06, "fade_out": 0.12},
        ),
        t_s=_ev_s("hydraulic_groan"), master_gain=0.72, reverb=0.14,
    )

    # Cushioned hydraulic full-stroke stop (f=1332)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 0.76, "lp": 1200.0, "sub_hz": 48.0, "sub_gain": 0.42},
            {"name": "pneumatic_release.wav", "offset_ms": 12.0, "gain": 0.44, "rate": 0.96, "bp": (420.0, 5200.0), "dur": 0.55},
        ),
        t_s=_ev_s("recoil_peak"), master_gain=0.68, reverb=0.14,
    )


def _beat4_nitrogen_stub_and_reload(buf: np.ndarray) -> None:
    """Beat 4 (f=1411..2040): Compressed nitrogen glide -> breech drop -> hot stub clang -> next shell ready."""
    # Compressed-nitrogen recuperator gliding barrel smoothly forward (f=1428..1566)
    glide_dur = max(1.0, _ev_s("battery_return") - _ev_s("nitrogen_glide"))
    SFX.place_layered(
        buf,
        (
            {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 0.86, "bp": (260.0, 5800.0),
             "dur": min(1.35, glide_dur), "fade_in": 0.04, "fade_out": 0.14},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 40.0, "gain": 0.56, "rate": 0.98, "bp": (900.0, 7400.0),
             "dur": max(0.8, glide_dur - 0.06), "fade_in": 0.10, "fade_out": 0.16},
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.46, "rate": 0.80, "bp": (200.0, 2600.0),
             "dur": max(0.8, glide_dur - 0.08), "fade_in": 0.12, "fade_out": 0.12},
        ),
        t_s=_ev_s("nitrogen_glide"), master_gain=0.66, reverb=0.14,
    )

    # Heavy barrel seating into forward battery (f=1566)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 0.86, "sub_hz": 50.0, "sub_gain": 0.48},
            {"name": "metal_latch_snap.wav", "offset_ms": 14.0, "gain": 0.82, "rate": 1.04, "hp": 520.0},
        ),
        t_s=_ev_s("battery_return"), master_gain=0.72, reverb=0.14,
    )

    # Vertical breechblock dropping open cleanly (f=1614)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.92},
            {"name": "spring_release.wav", "offset_ms": 10.0, "gain": 0.68, "rate": 1.08, "dur": 0.58},
            {"name": "gun_cock_slide.wav", "offset_ms": 16.0, "gain": 0.66, "rate": 0.94, "dur": 0.48},
        ),
        t_s=_ev_s("breech_drop"), master_gain=0.74, reverb=0.14,
    )

    # Extractor kicking smoking hot metal base stub out of chamber (f=1662)
    SFX.place_layered(
        buf,
        (
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.24, "pan": -0.10, "dur": 0.42},
            {"name": "smoke_hiss_vent.wav", "offset_ms": 12.0, "gain": 0.54, "rate": 1.06, "bp": (950.0, 8200.0), "dur": 1.15},
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.58, "rate": 1.32, "dur": 0.40},
        ),
        t_s=_ev_s("stub_eject"), master_gain=0.72, reverb=0.12,
    )

    # Hot smoking steel base stub clanging & double-bouncing in wire catcher basket (f=1758)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.16, "hp": 220.0, "dur": 0.52},
            {"name": "brass_casing_drop.wav", "offset_ms": 4.0, "gain": 1.08, "rate": 0.74},
            {"name": "metal_impact_clang.wav", "offset_ms": 2.0, "gain": 0.88, "rate": 1.08, "sub_hz": 62.0, "sub_gain": 0.36, "dur": 0.85},
            {"name": "metal_impact_clang.wav", "offset_ms": 225.0, "gain": 0.54, "rate": 1.14, "pan": -0.14, "dur": 0.45},
            {"name": "brass_casing_drop.wav", "offset_ms": 232.0, "gain": 0.68, "rate": 0.78, "pan": -0.10},
            {"name": "brass_casing_drop.wav", "offset_ms": 405.0, "gain": 0.44, "rate": 0.84, "pan": -0.18, "dur": 0.35},
        ),
        t_s=_ev_s("stub_clang"), master_gain=0.84, pan=-0.08, reverb=0.18,
    )

    # Loader swinging fresh 45-lb 120mm shell up to open breech ready position (f=1860)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.58, "rate": 0.92, "pan": -0.22, "dur": 0.74},
            {"name": "metal_clank_heavy.wav", "offset_ms": 115.0, "gain": 0.76, "rate": 0.92, "pan": -0.08, "sub_hz": 52.0, "sub_gain": 0.38},
            {"name": "metal_latch_snap.wav", "offset_ms": 140.0, "gain": 0.78, "rate": 1.08, "hp": 500.0},
        ),
        t_s=_ev_s("next_shell_ready"), master_gain=0.68, reverb=0.14,
    )


def build_sfx_stem(out_wav: Path) -> Path:
    SFX.set_episode_samples_dir(None)
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    _add_ambience(buf)
    _beat1_load_and_breech_lock(buf)
    _beat2_electric_primer_and_burn(buf)
    _beat3_cannon_boom_sabot_recoil(buf)
    _beat4_nitrogen_stub_and_reload(buf)

    # Gentle bus glue preserving full IMAX dynamic contrast between clicks and the 120mm cannon climax
    buf = (np.tanh(buf * 1.05) / np.tanh(1.05)).astype(np.float32)
    peak = float(np.max(np.abs(buf)))
    if peak > 0.95:
        buf *= 0.95 / peak
        peak = 0.95
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(out_wav), SR, (np.clip(buf, -1.0, 1.0) * 32767.0).astype(np.int16))
    print(f"[gen_sfx] V2 Hollywood tank real-Foley {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
