"""gen_sfx.py — Studio Real-Foley Engine for S2-05 `how-tank-fires-shell` (0 synth, <= 350 lines).

100% genuine recorded CC0 1.0 studio WAVs from `assets/sfx_library/` via `src/studio_sfx_engine.py`,
synced +/-0f to `tank_contract.EV`:
- Beat 1: 45-lb 120mm shell ram slide -> heavy chamber thud -> vertical steel breechblock lock clank
- Beat 2: Gunner firing sear -> 28V electric primer arc -> combustible casing 80,000 PSI burn surge
- Beat 3: Earth-shaking 120mm cannon boom -> Mach-5 dart muzzle exit -> 3-petal sabot peel -> 50-ton hydraulic recoil
- Beat 4: Compressed nitrogen battery glide -> breech drop -> smoking stub eject & floor clang -> next shell ready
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
    """Armored turret turbine/steel resonance crossfading cleanly into open desert wind (f=918..1175)."""
    t_fire = _ev_s("cannon_fire")
    t_ext_end = 1175.0 / float(C.FPS)
    SFX.place_bed(buf, "ship_hull_groan.wav", 0.0, t_fire + 0.06, gain=0.034, lo=45.0, hi=360.0, fade_s=0.22)
    SFX.place_bed(buf, "machinery_servo.wav", 0.0, t_fire, gain=0.020, lo=95.0, hi=680.0, fade_s=0.25, rate=0.72)
    SFX.place_bed(buf, "wind_rush_freefall.wav", t_fire - 0.04, t_ext_end + 0.10, gain=0.065, lo=110.0, hi=1500.0, fade_s=0.20)
    SFX.place_bed(buf, "ship_hull_groan.wav", t_ext_end - 0.06, C.DURATION_S, gain=0.034, lo=45.0, hi=360.0, fade_s=0.28)
    SFX.place_bed(buf, "machinery_servo.wav", t_ext_end, C.DURATION_S, gain=0.020, lo=95.0, hi=680.0, fade_s=0.28, rate=0.72)


def _beat1_load_and_breech_lock(buf: np.ndarray) -> None:
    """Beat 1 (f=1..450): Loader rams 45-lb 120mm shell -> heavy chamber thud -> steel breechblock snaps shut."""
    t_ram0, t_ram1 = _ev_s("shell_ram_start"), _ev_s("shell_ram_thud")
    ram_span = max(0.8, t_ram1 - t_ram0)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.72, "pan": -0.32, "rate": 0.80,
             "bp": (260.0, 3200.0), "dur": min(2.0, ram_span * 0.75), "fade_in": 0.08, "fade_out": 0.14},
            {"name": "gun_cock_slide.wav", "offset_ms": 480.0, "gain": 0.56, "pan": -0.20, "rate": 0.74, "lp": 2800.0},
            {"name": "metal_scrape_slide.wav", "offset_ms": max(0.0, (ram_span - 1.35) * 1000.0), "gain": 0.84,
             "pan": -0.10, "rate": 0.94, "bp": (320.0, 3800.0), "dur": 1.35, "fade_in": 0.10, "fade_out": 0.04},
        ),
        t_s=t_ram0, master_gain=0.66, reverb=0.14,
    )

    # Heavy 45-lb shell seating solidly into 120mm breech chamber (f=186)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 1.08, "rate": 0.82, "sub_hz": 52.0, "sub_gain": 0.68},
            {"name": "body_impact_thud.wav", "offset_ms": 4.0, "gain": 0.84, "rate": 0.78, "lp": 540.0, "dur": 0.55},
            {"name": "metal_latch_snap.wav", "offset_ms": 18.0, "gain": 0.72, "rate": 0.95, "hp": 450.0},
        ),
        t_s=t_ram1, master_gain=0.98, pan=-0.04, reverb=0.14,
    )

    # Forged vertical steel breechblock rising rapidly in machined guideways (f=264..312)
    wedge_span = max(0.35, _ev_s("breech_clank") - _ev_s("breech_wedge_start"))
    SFX.place_layered(
        buf,
        (
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 0.86, "dur": wedge_span, "fade_out": 0.04},
            {"name": "metal_scrape_slide.wav", "offset_ms": 25.0, "gain": 0.78, "rate": 1.18,
             "bp": (420.0, 4400.0), "dur": max(0.25, wedge_span - 0.02), "fade_out": 0.03},
            {"name": "machinery_servo.wav", "offset_ms": 10.0, "gain": 0.44, "rate": 1.12,
             "bp": (220.0, 2600.0), "dur": wedge_span, "fade_out": 0.04},
        ),
        t_s=_ev_s("breech_wedge_start"), master_gain=0.82, pan=0.04, reverb=0.12,
    )

    # Thunderous forged-steel vertical breechblock lock CLANK (f=312)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 0.88, "sub_hz": 48.0, "sub_gain": 0.78},
            {"name": "metal_impact_clang.wav", "offset_ms": 8.0, "gain": 0.96, "rate": 1.06, "dur": 0.95},
            {"name": "metal_latch_snap.wav", "offset_ms": 26.0, "gain": 0.92, "rate": 1.08, "hp": 600.0},
            {"name": "gun_cock_slide.wav", "offset_ms": 14.0, "gain": 0.74, "rate": 0.82, "dur": 0.55},
        ),
        t_s=_ev_s("breech_clank"), master_gain=1.12, pan=0.0, reverb=0.16,
    )


def _beat2_electric_primer_and_burn(buf: np.ndarray) -> None:
    """Beat 2 (f=451..918): Gunner trigger sear -> 28V electric primer arc -> 80,000 PSI combustible burn."""
    # Gunner firing trigger / solenoid click (f=498)
    SFX.place_layered(
        buf,
        (
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.98, "pan": 0.20, "rate": 1.04},
            {"name": "metal_latch_snap.wav", "offset_ms": 12.0, "gain": 0.62, "pan": 0.16, "rate": 1.42, "hp": 900.0, "dur": 0.28},
        ),
        t_s=_ev_s("gunner_fire"), master_gain=0.76, reverb=0.10,
    )

    # Crisp 28V electrical arc jolt straight into base primer (f=558)
    SFX.place_layered(
        buf,
        (
            {"name": "electric_spark_zap.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 1.08, "hp": 420.0},
            {"name": "electric_taser_arc.wav", "offset_ms": 10.0, "gain": 0.88, "rate": 1.16, "bp": (900.0, 11000.0), "dur": 0.72},
            {"name": "railgun_em_discharge.wav", "offset_ms": 16.0, "gain": 0.52, "bp": (1200.0, 9500.0), "dur": 0.42},
        ),
        t_s=_ev_s("electric_snap"), master_gain=0.98, pan=-0.05, reverb=0.12,
    )

    # Combustible cellulose-nitrocellulose casing & propellant burn surging toward 80,000 PSI (f=684..900)
    t_ign = _ev_s("propellant_ignite")
    burn_span = max(1.0, _ev_s("bgm_silence_start") - t_ign)
    SFX.place_layered(
        buf,
        (
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 1.10, "sub_hz": 56.0, "sub_gain": 0.54},
            {"name": "flamethrower_roar.wav", "offset_ms": 55.0, "gain": 0.94, "rate": 1.04,
             "dur": min(2.65, burn_span - 0.05), "fade_in": 0.08, "fade_out": 0.16},
            {"name": "fire_crackle_loop.wav", "offset_ms": 30.0, "gain": 0.72, "bp": (1400.0, 9600.0),
             "dur": min(2.95, burn_span), "fade_in": 0.06, "fade_out": 0.14},
        ),
        t_s=t_ign, master_gain=0.90, reverb=0.14,
    )
    # High-pressure chamber ramp tapering razor-cleanly into the 300ms BGM silence before cannon_fire
    t_ramp = t_ign + max(0.6, burn_span - 2.45)
    ramp_dur = max(0.8, (_ev_s("bgm_silence_start") + 0.14) - t_ramp)
    SFX.place_layered(
        buf,
        (
            {"name": "jet_afterburner_roar.wav", "offset_ms": 0.0, "gain": 0.80, "bp": (150.0, 3200.0),
             "dur": ramp_dur, "fade_in": 0.42, "fade_out": 0.08},
            {"name": "cinema_riser_tension.wav", "offset_ms": 100.0, "gain": 0.64,
             "dur": max(0.5, ramp_dur - 0.10), "fade_in": 0.35, "fade_out": 0.06},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 70.0, "gain": 0.70, "bp": (1800.0, 9800.0),
             "dur": max(0.5, ramp_dur - 0.07), "fade_in": 0.30, "fade_out": 0.07},
        ),
        t_s=t_ramp, master_gain=0.86, reverb=0.12,
    )


def _beat3_cannon_boom_sabot_recoil(buf: np.ndarray) -> None:
    """Beat 3 (f=918..1410): 120mm cannon BOOM -> Mach-5 dart exit -> 3-petal sabot peel -> 50-ton hydraulic recoil."""
    # HERO MONEY-SHOT: Earth-shaking 120mm tank cannon BOOM right on f=918 (exact BGM resume!)
    SFX.place_layered(
        buf,
        (
            {"name": "cannon_boom.wav", "offset_ms": 0.0, "gain": 1.32, "rate": 0.92, "sub_hz": 44.0, "sub_gain": 0.96},
            {"name": "explosion_deep_boom.wav", "offset_ms": 6.0, "gain": 1.18, "rate": 0.88},
            {"name": "explosion_concussion.wav", "offset_ms": 14.0, "gain": 1.04, "rate": 0.96},
            {"name": "gunshot_heavy.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.86, "hp": 220.0},
            {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.92, "lp": 150.0},
        ),
        t_s=_ev_s("cannon_fire"), master_gain=1.30, pan=0.0, reverb=0.22,
    )

    # Supersonic Mach-5 tungsten dart ripping out of the 120mm muzzle blast wave (f=996)
    SFX.place_layered(
        buf,
        (
            {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 1.15, "hp": 240.0, "dur": 0.85},
            {"name": "gunshot_rifle.wav", "offset_ms": 4.0, "gain": 0.92, "rate": 1.10, "hp": 350.0, "dur": 0.75},
            {"name": "bullet_whizz.wav", "offset_ms": 18.0, "gain": 1.08, "rate": 1.18, "pan": -0.14},
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 24.0, "gain": 0.82, "rate": 1.22, "pan": 0.14},
        ),
        t_s=_ev_s("muzzle_exit"), master_gain=1.06, reverb=0.16,
    )

    # 3-petal CNC aluminum sabot peeling symmetrically outward in Mach-5 slipstream (f=1074)
    SFX.place_layered(
        buf,
        (
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 1.16, "pan": -0.22},
            {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.28, "pan": -0.68},
            {"name": "metal_latch_snap.wav", "offset_ms": 12.0, "gain": 0.84, "rate": 1.42, "pan": -0.58, "hp": 1200.0},
            {"name": "bullet_whizz.wav", "offset_ms": 45.0, "gain": 0.90, "rate": 1.14, "pan": 0.68},
            {"name": "metal_latch_snap.wav", "offset_ms": 56.0, "gain": 0.78, "rate": 1.28, "pan": 0.62, "hp": 1200.0},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 20.0, "gain": 0.76, "bp": (2000.0, 10500.0), "dur": 1.45},
            {"name": "bullet_ricochet.wav", "offset_ms": 95.0, "gain": 0.68, "rate": 1.34, "pan": -0.32, "hp": 900.0, "dur": 0.65},
        ),
        t_s=_ev_s("sabot_shed"), master_gain=0.98, reverb=0.14,
    )

    # Violent 50-ton hydraulic recoil slam back into turret cradle (f=1188)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 0.76, "sub_hz": 46.0, "sub_gain": 0.84},
            {"name": "punch_hit_heavy.wav", "offset_ms": 4.0, "gain": 0.92, "rate": 0.74, "lp": 650.0},
            {"name": "car_crash_crunch.wav", "offset_ms": 12.0, "gain": 0.64, "rate": 0.82, "bp": (120.0, 2200.0), "dur": 0.75},
        ),
        t_s=_ev_s("recoil_kick"), master_gain=1.08, reverb=0.16,
    )

    # Pressurized hydraulic cylinders soaking up the 50-ton recoil stroke (f=1206..1332)
    groan_dur = max(1.2, _ev_s("recoil_peak") - _ev_s("hydraulic_groan") + 0.15)
    SFX.place_layered(
        buf,
        (
            {"name": "hydraulic_hiss.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 0.92, "dur": groan_dur, "fade_out": 0.12},
            {"name": "ship_hull_groan.wav", "offset_ms": 25.0, "gain": 0.88, "rate": 0.86,
             "bp": (65.0, 950.0), "dur": groan_dur, "fade_out": 0.12},
            {"name": "machinery_servo.wav", "offset_ms": 40.0, "gain": 0.62, "rate": 0.74,
             "bp": (140.0, 2600.0), "dur": max(0.8, groan_dur - 0.10), "fade_out": 0.10},
        ),
        t_s=_ev_s("hydraulic_groan"), master_gain=0.92, reverb=0.14,
    )

    # Heavy hydraulic stop cushioning at full -0.305m recoil stroke (f=1332)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 0.78, "lp": 1400.0, "sub_hz": 50.0, "sub_gain": 0.50},
            {"name": "pneumatic_release.wav", "offset_ms": 15.0, "gain": 0.64, "rate": 0.94, "dur": 0.72},
        ),
        t_s=_ev_s("recoil_peak"), master_gain=0.84, reverb=0.14,
    )


def _beat4_nitrogen_stub_and_reload(buf: np.ndarray) -> None:
    """Beat 4 (f=1411..2040): Nitrogen barrel return -> breech drop -> smoking stub eject/clang -> next shell."""
    # Compressed-nitrogen recuperator gliding barrel smoothly forward to battery (f=1428..1566)
    glide_dur = max(1.0, _ev_s("battery_return") - _ev_s("nitrogen_glide"))
    SFX.place_layered(
        buf,
        (
            {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 0.86, "dur": min(1.45, glide_dur)},
            {"name": "steam_catapult_hiss.wav", "offset_ms": 55.0, "gain": 0.76, "rate": 0.94,
             "bp": (650.0, 6800.0), "dur": max(0.8, glide_dur - 0.05), "fade_in": 0.12, "fade_out": 0.14},
            {"name": "metal_scrape_slide.wav", "offset_ms": 110.0, "gain": 0.50, "rate": 0.78,
             "bp": (180.0, 2400.0), "dur": max(0.8, glide_dur - 0.12), "fade_in": 0.14, "fade_out": 0.12},
        ),
        t_s=_ev_s("nitrogen_glide"), master_gain=0.82, reverb=0.14,
    )

    # Heavy barrel locking back into forward battery (f=1566)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 0.86, "sub_hz": 52.0, "sub_gain": 0.58},
            {"name": "metal_latch_snap.wav", "offset_ms": 18.0, "gain": 0.76, "rate": 1.02},
        ),
        t_s=_ev_s("battery_return"), master_gain=0.86, reverb=0.14,
    )

    # Vertical breechblock dropping open cleanly (f=1614)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.94},
            {"name": "spring_release.wav", "offset_ms": 14.0, "gain": 0.78, "rate": 1.08, "dur": 0.68},
            {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.74, "rate": 0.92, "dur": 0.55},
        ),
        t_s=_ev_s("breech_drop"), master_gain=0.92, reverb=0.14,
    )

    # Extractor kicking smoking 3.4 kg steel base stub out of chamber (f=1662)
    SFX.place_layered(
        buf,
        (
            {"name": "spring_release.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.22, "pan": -0.12, "dur": 0.45},
            {"name": "smoke_hiss_vent.wav", "offset_ms": 16.0, "gain": 0.78, "rate": 1.04, "bp": (900.0, 8200.0), "dur": 1.25},
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 1.28, "dur": 0.42},
        ),
        t_s=_ev_s("stub_eject"), master_gain=0.86, reverb=0.12,
    )

    # Hollow 3.4 kg metal base stub clanging & bouncing twice on armored turret catcher basket (f=1758)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 1.06, "sub_hz": 64.0, "sub_gain": 0.46},
            {"name": "brass_casing_drop.wav", "offset_ms": 6.0, "gain": 0.96, "rate": 0.74},
            {"name": "metal_clank_heavy.wav", "offset_ms": 2.0, "gain": 0.78, "rate": 1.14, "hp": 260.0, "dur": 0.55},
            {"name": "metal_impact_clang.wav", "offset_ms": 230.0, "gain": 0.64, "rate": 1.12, "pan": -0.14, "dur": 0.45},
            {"name": "brass_casing_drop.wav", "offset_ms": 238.0, "gain": 0.58, "rate": 0.78, "pan": -0.10},
            {"name": "brass_casing_drop.wav", "offset_ms": 410.0, "gain": 0.38, "rate": 0.82, "pan": -0.18, "dur": 0.35},
        ),
        t_s=_ev_s("stub_clang"), master_gain=1.08, pan=-0.08, reverb=0.18,
    )

    # Loader swinging fresh 45-lb 120mm shell up into open-breech ready position (f=1860)
    SFX.place_layered(
        buf,
        (
            {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 0.90, "pan": -0.24, "dur": 0.78},
            {"name": "metal_clank_heavy.wav", "offset_ms": 120.0, "gain": 0.82, "rate": 0.92, "pan": -0.10, "sub_hz": 54.0, "sub_gain": 0.44},
            {"name": "metal_latch_snap.wav", "offset_ms": 145.0, "gain": 0.72, "rate": 1.08},
        ),
        t_s=_ev_s("next_shell_ready"), master_gain=0.82, reverb=0.14,
    )


def build_sfx_stem(out_wav: Path) -> Path:
    SFX.set_episode_samples_dir(None)
    buf = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    _add_ambience(buf)
    _beat1_load_and_breech_lock(buf)
    _beat2_electric_primer_and_burn(buf)
    _beat3_cannon_boom_sabot_recoil(buf)
    _beat4_nitrogen_stub_and_reload(buf)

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
