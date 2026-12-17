"""gen_sfx.py — Permanent Real-Foley Engine for S2-25 Navy Railgun (`studio_sfx_engine`, ZERO synth, <= 240 lines)."""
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

import railgun_contract as C  # noqa: E402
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
    n_fi, n_fo = int(round(0.012 * SR)), int(round(0.045 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    # Gentle cinema bus drive so transient spikes don't crush capacitor whine, EM discharge & armor impact body
    buf = (np.tanh(buf * 1.45) * 0.94).astype(np.float32)
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.94:
        buf = buf * (0.94 / pk)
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

    t_cut_open = _t("cutaway_open")
    t_cut_close = _t("cutaway_close")
    t_lorentz = _t("lorentz_launch_slam")
    t_mach7 = _t("mach7_plasma_crack")

    # Continuous real coastal naval deck wind, destroyer hull groan & internal HV bore chamber beds
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_cut_open + 0.18, gain=0.072, lo=110.0, hi=2200.0, fade_s=0.25, rate=0.86)
    place_bed(buf, "ship_hull_groan.wav", 0.0, t_cut_open + 0.20, gain=0.044, lo=55.0, hi=520.0, fade_s=0.30, rate=0.95)
    place_bed(buf, "machinery_servo.wav", t_cut_open, t_cut_close + 0.10, gain=0.036, lo=65.0, hi=420.0, fade_s=0.28, rate=0.58)
    place_bed(buf, "wind_rush_freefall.wav", t_cut_close - 0.05, C.DURATION_S, gain=0.090, lo=100.0, hi=2800.0, fade_s=0.22, rate=0.98)

    # Beat 1A (f=31): Heavy naval railgun turret servo slew & armored lock clank
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.88, "bp": (140.0, 3200.0), "dur": 1.35},
        {"name": "hydraulic_hiss.wav", "offset_ms": 40.0, "gain": 0.58, "rate": 0.96, "hp": 320.0, "dur": 0.95},
        {"name": "metal_clank_heavy.wav", "offset_ms": 220.0, "gain": 0.96, "rate": 0.86, "sub_hz": 50.0, "sub_gain": 0.45},
    ], _t("barrel_lock_hum"), master_gain=0.92, pan=-0.06, reverb=0.14)

    # Beat 1B (f=128): Precision CNC titanium shroud cutaway unlatch & slide open
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 1.08, "hp": 220.0},
        {"name": "machinery_servo.wav", "offset_ms": 22.0, "gain": 0.80, "rate": 1.18, "bp": (240.0, 4800.0), "dur": 1.05},
        {"name": "metal_scrape_slide.wav", "offset_ms": 38.0, "gain": 0.64, "rate": 1.12, "bp": (420.0, 4600.0), "dur": 0.88},
        {"name": "pneumatic_release.wav", "offset_ms": 55.0, "gain": 0.56, "rate": 1.16, "hp": 380.0, "dur": 0.65},
    ], t_cut_open, master_gain=0.94, pan=-0.08, reverb=0.12)

    # Beat 2A (f=259): 32-MJ below-deck capacitor bank high-voltage charging whine & corona ionization climb
    place_layered(buf, [
        {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.28, "bp": (160.0, 6200.0), "dur": 1.55, "fade_in": 0.06},
        {"name": "machinery_servo.wav", "offset_ms": 20.0, "gain": 0.74, "rate": 1.82, "bp": (480.0, 7400.0), "dur": 1.40, "fade_in": 0.10},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 60.0, "gain": 0.42, "rate": 1.38, "hp": 1400.0, "dur": 1.25, "fade_in": 0.12},
        {"name": "electric_taser_arc.wav", "offset_ms": 140.0, "gain": 0.50, "rate": 1.16, "bp": (850.0, 7600.0), "dur": 1.15, "fade_in": 0.08},
    ], _t("cap_charge_whine"), master_gain=0.96, pan=-0.12, reverb=0.14)

    # Beat 2A (f=332): Massive pneumatic copper busbar contactor SLAM + HV arc flash
    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 0.82, "sub_hz": 46.0, "sub_gain": 0.64},
        {"name": "pneumatic_release.wav", "offset_ms": 8.0, "gain": 0.68, "rate": 0.94, "hp": 260.0, "dur": 0.45},
        {"name": "electric_spark_zap.wav", "offset_ms": 12.0, "gain": 1.02, "rate": 1.08, "hp": 620.0},
        {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.66, "rate": 0.96, "lp": 280.0, "dur": 0.78},
    ], _t("contactor_slam"), master_gain=1.04, pan=0.0, reverb=0.14)

    # Beat 2A (f=346): 4.5-MA electromagnetic current surge roaring up busbar & down Rail 1 (pan L -> R)
    place_layered(buf, [
        {"name": "railgun_em_discharge.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.96, "hp": 80.0, "dur": 2.35, "pan": -0.22},
        {"name": "electric_taser_arc.wav", "offset_ms": 18.0, "gain": 0.78, "rate": 0.94, "bp": (420.0, 7600.0), "dur": 2.10, "pan": 0.18},
        {"name": "electric_spark_zap.wav", "offset_ms": 90.0, "gain": 0.60, "rate": 1.24, "hp": 900.0, "pan": 0.28},
    ], _t("current_rail1_surge"), master_gain=0.96, pan=0.0, reverb=0.14)

    # Beat 2B (f=506): Plasma bridge cracks across conductive aluminum armature sled behind tungsten dart
    place_layered(buf, [
        {"name": "electric_spark_zap.wav", "offset_ms": 0.0, "gain": 1.08, "rate": 1.14, "hp": 500.0},
        {"name": "electric_taser_arc.wav", "offset_ms": 14.0, "gain": 0.98, "rate": 1.08, "bp": (550.0, 9200.0), "dur": 1.85},
        {"name": "railgun_em_discharge.wav", "offset_ms": 26.0, "gain": 0.68, "rate": 1.18, "bp": (180.0, 4800.0), "dur": 1.55},
        {"name": "metal_latch_snap.wav", "offset_ms": 4.0, "gain": 0.60, "rate": 1.32, "hp": 700.0},
    ], _t("armature_arc_jump"), master_gain=1.00, pan=0.04, reverb=0.12)

    # Beat 2C (f=721): Return current races back along parallel Rail 2 completing closed circuit (pan R -> L)
    place_layered(buf, [
        {"name": "railgun_em_discharge.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.06, "hp": 95.0, "dur": 2.20, "pan": 0.24},
        {"name": "electric_taser_arc.wav", "offset_ms": 20.0, "gain": 0.80, "rate": 1.14, "bp": (480.0, 8200.0), "dur": 2.05, "pan": -0.22},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 14.0, "gain": 0.56, "rate": 1.18, "bp": (220.0, 3600.0), "dur": 0.95, "pan": -0.18},
    ], _t("return_rail_complete"), master_gain=0.96, pan=0.0, reverb=0.14)

    # Beat 3A (f=969): Crushing B-field magnetic compression surge climbing cleanly into 300ms silence!
    place_layered(buf, [
        {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.98, "rate": 0.86, "bp": (75.0, 5200.0), "dur": 4.15, "fade_in": 0.14, "fade_out": 0.04},
        {"name": "railgun_em_discharge.wav", "offset_ms": 40.0, "gain": 0.86, "rate": 0.82, "bp": (70.0, 3600.0), "dur": 3.80, "fade_in": 0.12},
        {"name": "electric_taser_arc.wav", "offset_ms": 90.0, "gain": 0.72, "rate": 0.96, "bp": (650.0, 8600.0), "dur": 3.45, "fade_in": 0.15},
    ], _t("magnetic_rings_ignite"), master_gain=0.98, pan=0.0, reverb=0.16)
    place_foley(buf, "electric_spark_zap.wav", _t("bgm_silence_start") + 0.04, gain=0.76, pan=0.0, rate=1.28, hp=700.0, dur=0.24, reverb=0.10)

    # Beat 3B (f=1237): CRUSHING LORENTZ FORCE F = I x B catapult launch slam & electromagnetic rail boom!
    place_layered(buf, [
        {"name": "railgun_em_discharge.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 1.04, "sub_hz": 44.0, "sub_gain": 0.72},
        {"name": "cannon_boom.wav", "offset_ms": 2.0, "gain": 0.92, "rate": 1.08, "lp": 2200.0, "dur": 1.20},
        {"name": "explosion_crack_c4.wav", "offset_ms": 4.0, "gain": 0.98, "rate": 1.14, "hp": 140.0, "dur": 1.30},
        {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.88, "rate": 0.92, "lp": 320.0, "dur": 1.40},
        {"name": "bullet_whizz.wav", "offset_ms": 20.0, "gain": 0.96, "rate": 0.92, "hp": 300.0, "pan": 0.24},
        {"name": "electric_spark_zap.wav", "offset_ms": 10.0, "gain": 0.76, "rate": 1.22, "hp": 800.0, "pan": -0.16},
    ], t_lorentz, master_gain=1.08, pan=0.0, reverb=0.16)

    # Beat 3B->4A (f=1326): Titanium shroud slams 100% sealed before exterior Mach-7 blast
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 1.35, "bp": (260.0, 4600.0), "dur": 0.24},
        {"name": "metal_clank_heavy.wav", "offset_ms": 38.0, "gain": 0.94, "rate": 1.06, "hp": 140.0, "dur": 0.36},
        {"name": "metal_latch_snap.wav", "offset_ms": 48.0, "gain": 0.82, "rate": 1.15, "hp": 320.0},
    ], t_cut_close, master_gain=0.92, pan=-0.06, reverb=0.10)

    # Beat 4A (f=1338): HERO MACH-7 MUZZLE PLASMA CRACK, ELECTROMAGNETIC DISCHARGE BOOM & SONIC DOUBLE-CRACK!
    place_layered(buf, [
        {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 1.02, "sub_hz": 42.0, "sub_gain": 0.76},
        {"name": "cannon_boom.wav", "offset_ms": 4.0, "gain": 1.06, "rate": 0.96, "lp": 2600.0},
        {"name": "flashbang_bang.wav", "offset_ms": 2.0, "gain": 0.68, "rate": 1.12, "hp": 320.0, "dur": 0.65},
        {"name": "explosion_concussion.wav", "offset_ms": 10.0, "gain": 1.06, "rate": 0.96},
        {"name": "railgun_em_discharge.wav", "offset_ms": 6.0, "gain": 0.94, "rate": 1.18, "hp": 220.0, "pan": -0.14},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 22.0, "gain": 0.84, "rate": 0.94, "hp": 140.0, "pan": 0.16},
        {"name": "bullet_whizz.wav", "offset_ms": 44.0, "gain": 0.92, "rate": 0.86, "hp": 260.0, "pan": 0.30},
    ], t_mach7, master_gain=1.10, pan=0.0, reverb=0.22)

    # Beat 4A (f=1541): Hypersonic Mach-7 plasma wake & shock-crushed air flash screaming over ocean
    place_layered(buf, [
        {"name": "bullet_whizz.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 0.82, "hp": 200.0, "pan": -0.28},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 16.0, "gain": 0.88, "rate": 1.16, "hp": 140.0, "dur": 1.35, "pan": 0.24},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 26.0, "gain": 0.78, "rate": 1.12, "hp": 240.0, "dur": 1.40},
        {"name": "electric_taser_arc.wav", "offset_ms": 12.0, "gain": 0.52, "rate": 1.24, "bp": (900.0, 8800.0), "dur": 0.95},
    ], _t("plasma_flash_peak"), master_gain=0.98, pan=0.0, reverb=0.16)

    # Beat 4B Cut (f=1747, 29.12s): Blistering Mach-7 incoming supersonic whip-crack racing straight into steel armor!
    t_approach = 1747.0 / float(C.FPS)
    place_layered(buf, [
        {"name": "rpg_launch_whoosh.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.24, "hp": 160.0, "dur": 0.72, "pan": -0.42},
        {"name": "bullet_whizz.wav", "offset_ms": 140.0, "gain": 1.06, "rate": 0.76, "hp": 220.0, "pan": -0.18},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 40.0, "gain": 0.62, "rate": 1.30, "bp": (220.0, 4800.0), "dur": 0.68, "fade_in": 0.05},
    ], t_approach, master_gain=1.00, pan=0.0, reverb=0.14)

    # Beat 4B (f=1788, 1794): Rapid-fire 100ms supersonic breaches through Steel Plates A-1 & A-2!
    for ev_key, pan_v, rate_v, mg in (
        ("armor_plate1_punch", -0.26, 0.96, 1.06),
        ("armor_plate2_punch",  0.00, 1.06, 1.08),
    ):
        place_layered(buf, [
            {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.12, "rate": rate_v, "sub_hz": 46.0, "sub_gain": 0.58},
            {"name": "gunshot_heavy.wav", "offset_ms": 2.0, "gain": 0.92, "rate": rate_v * 1.12, "hp": 180.0, "dur": 0.42},
            {"name": "metal_tear_rupture.wav", "offset_ms": 8.0, "gain": 1.04, "rate": rate_v * 1.06, "hp": 160.0, "dur": 0.55},
            {"name": "bullet_ricochet.wav", "offset_ms": 16.0, "gain": 0.62, "rate": rate_v * 1.14, "hp": 420.0, "dur": 0.45},
        ], _t(ev_key), master_gain=mg, pan=pan_v, reverb=0.16)

    # Beat 4B FINALE CLIMAX (f=1800, 30.00s — EXACT VO END = 100% UNDUCKED THUNDEROUS SUPERSONIC IMPACT!)
    place_layered(buf, [
        {"name": "cannon_boom.wav", "offset_ms": 0.0, "gain": 1.18, "rate": 0.92, "sub_hz": 42.0, "sub_gain": 0.80, "dur": 0.50},
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.20, "rate": 0.94, "dur": 0.50},
        {"name": "explosion_crack_c4.wav", "offset_ms": 2.0, "gain": 1.16, "rate": 1.06, "dur": 0.50},
        {"name": "flashbang_bang.wav", "offset_ms": 3.0, "gain": 0.78, "rate": 1.08, "hp": 260.0, "dur": 0.48},
        {"name": "metal_tear_rupture.wav", "offset_ms": 8.0, "gain": 1.14, "rate": 1.02, "hp": 140.0, "dur": 0.48},
        {"name": "explosion_concussion.wav", "offset_ms": 10.0, "gain": 1.10, "rate": 0.90, "dur": 0.48},
        {"name": "bullet_ricochet.wav", "offset_ms": 22.0, "gain": 0.72, "rate": 1.18, "hp": 380.0, "dur": 0.45},
        {"name": "debris_fall_dirt.wav", "offset_ms": 32.0, "gain": 0.60, "rate": 1.15, "hp": 420.0, "dur": 0.45},
    ], _t("armor_plate3_punch"), master_gain=1.18, pan=0.06, reverb=0.20)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Navy Railgun -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
