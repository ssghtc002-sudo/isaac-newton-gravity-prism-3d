"""gen_sfx.py — Permanent Real-Foley Engine for S2-06 Heat-Seeking Missile (`studio_sfx_engine`, ZERO synth, <= 240 lines)."""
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

import missile_contract as C  # noqa: E402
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
    n_fi, n_fo = int(round(0.012 * SR)), int(round(0.20 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.92:
        buf = buf * (0.92 / pk)
    buf = (np.tanh(buf * 1.10) / np.tanh(1.10)).astype(np.float32)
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

    t_ir0, t_ir1 = _t("ir_vision_enter"), 1428.0 / float(C.FPS)
    t_50g, t_blast = _t("turn_50g_snap"), _t("tail_blast")

    # Continuous real recorded high-altitude slipstream, missile solid-rocket motor & QF-16 afterburner beds
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_ir0 + 0.15, gain=0.11, lo=90.0, hi=2800.0, fade_s=0.30, rate=1.12)
    place_bed(buf, "rocket_engine_roar.wav", 0.0, t_ir0 + 0.15, gain=0.055, lo=80.0, hi=1400.0, fade_s=0.30, rate=1.08)
    place_bed(buf, "wind_rush_freefall.wav", t_ir0, t_ir1, gain=0.045, lo=110.0, hi=1800.0, fade_s=0.25, rate=0.92)
    place_bed(buf, "jet_afterburner_roar.wav", t_ir0, t_ir1 + 0.10, gain=0.085, lo=85.0, hi=2200.0, fade_s=0.28, rate=1.04)
    place_bed(buf, "wind_rush_freefall.wav", t_ir1, C.DURATION_S, gain=0.14, lo=85.0, hi=3600.0, fade_s=0.28, rate=1.22)
    place_bed(buf, "rocket_engine_roar.wav", t_ir1, t_blast + 0.06, gain=0.15, lo=75.0, hi=2600.0, fade_s=0.22, rate=1.15)
    place_bed(buf, "jet_afterburner_roar.wav", t_50g - 0.10, t_blast + 0.08, gain=0.16, lo=90.0, hi=3400.0, fade_s=0.18, rate=1.18)

    # Opening Mach-2.5 fly-in macro swoosh
    place_foley(buf, "cinema_whoosh_fast.wav", 0.04, gain=0.40, pan=-0.18, rate=1.06, hp=110.0, lp=4200.0, dur=1.10, reverb=0.12)

    # Beat 1A: CNC titanium nose cutaway unlatches & glides open (f=95)
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.15, "hp": 240.0},
        {"name": "machinery_servo.wav", "offset_ms": 18.0, "gain": 0.72, "rate": 1.18, "bp": (260.0, 5200.0), "dur": 0.95},
        {"name": "pneumatic_release.wav", "offset_ms": 34.0, "gain": 0.50, "rate": 1.24, "hp": 400.0, "dur": 0.72},
    ], _t("nose_cutaway_open"), master_gain=0.90, pan=-0.12, reverb=0.10)

    # Beat 1A->1B: Gimbal IR eye slews into clear sapphire dome (f=194)
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.58, "rate": 1.42, "bp": (380.0, 5800.0), "dur": 0.75},
        {"name": "sonar_ping.wav", "offset_ms": 24.0, "gain": 0.34, "rate": 1.26, "bp": (650.0, 4800.0), "dur": 0.55},
    ], _t("ir_eye_reveal"), master_gain=0.84, pan=0.08, reverb=0.12)

    # Beat 1B: Stirling cryo-cooler pressurized argon hiss + 77K rime-ice crystallization (f=290, f=332)
    place_layered(buf, [
        {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.12, "hp": 320.0, "dur": 0.85},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 16.0, "gain": 0.92, "rate": 1.16, "hp": 900.0, "dur": 2.40},
        {"name": "machinery_servo.wav", "offset_ms": 40.0, "gain": 0.42, "rate": 0.82, "bp": (120.0, 1600.0), "dur": 1.85},
    ], _t("cryo_cooler_start"), master_gain=0.92, pan=0.0, reverb=0.10)

    place_layered(buf, [
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.38, "hp": 2200.0, "dur": 1.65},
        {"name": "glass_crack_impact.wav", "offset_ms": 45.0, "gain": 0.34, "rate": 1.72, "hp": 2400.0, "dur": 0.55, "pan": -0.18},
        {"name": "glass_crack_impact.wav", "offset_ms": 220.0, "gain": 0.28, "rate": 1.94, "hp": 2800.0, "dur": 0.48, "pan": 0.20},
    ], _t("cryo_frost_chill"), master_gain=0.86, pan=0.0, reverb=0.12)

    # Beat 2: IR seeker sweeps ahead -> FLIR optical cut -> thermal wing-shape map -> lock tone (f=518, 600, 773, 887)
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.60, "rate": 1.28, "bp": (320.0, 4600.0), "dur": 1.15},
        {"name": "sonar_ping.wav", "offset_ms": 20.0, "gain": 0.46, "rate": 0.78, "bp": (350.0, 3200.0), "dur": 0.85},
    ], _t("seeker_scan_start"), master_gain=0.86, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 1.18, "hp": 140.0, "dur": 0.82},
        {"name": "electric_spark_zap.wav", "offset_ms": 12.0, "gain": 0.42, "rate": 1.35, "bp": (800.0, 5600.0), "dur": 0.36},
    ], t_ir0, master_gain=0.88, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 0.54, "rate": 1.08, "bp": (450.0, 4200.0), "dur": 0.78},
        {"name": "railgun_em_discharge.wav", "offset_ms": 35.0, "gain": 0.30, "rate": 1.45, "bp": (700.0, 4800.0), "dur": 0.70},
    ], _t("thermal_map_sweep"), master_gain=0.86, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.44, "bp": (600.0, 5200.0), "dur": 0.48},
        {"name": "sonar_ping.wav", "offset_ms": 135.0, "gain": 0.74, "rate": 1.62, "bp": (680.0, 5800.0), "dur": 0.62},
        {"name": "metal_latch_snap.wav", "offset_ms": 140.0, "gain": 0.52, "rate": 1.35, "hp": 450.0},
    ], _t("wing_shape_lock"), master_gain=0.92, pan=0.0, reverb=0.14)

    # Beat 3: 6x staggered pyrotechnic MTV decoy flare pops + fake-dot rejection + aircraft lock hold
    for idx in range(1, 7):
        pan = -0.52 if idx % 2 == 1 else 0.52
        rate_v = 0.94 + 0.05 * (idx % 3)
        place_layered(buf, [
            {"name": "grenade_launcher_thump.wav", "offset_ms": 0.0, "gain": 0.86, "rate": rate_v * 1.16, "hp": 90.0, "dur": 0.36},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 12.0, "gain": 0.82, "rate": rate_v * 1.24, "hp": 180.0, "dur": 0.72},
            {"name": "gas_hiss_pressurized.wav", "offset_ms": 28.0, "gain": 0.48, "rate": rate_v * 1.32, "hp": 1900.0, "dur": 0.65},
        ], _t(f"flare_pop_{idx}"), master_gain=0.90, pan=pan, reverb=0.14)

    place_layered(buf, [
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.25, "hp": 600.0, "pan": -0.30},
        {"name": "sonar_ping.wav", "offset_ms": 18.0, "gain": 0.46, "rate": 0.64, "bp": (300.0, 2600.0), "dur": 0.32, "pan": -0.30},
        {"name": "gun_click_sear.wav", "offset_ms": 145.0, "gain": 0.72, "rate": 1.34, "hp": 600.0, "pan": 0.30},
        {"name": "sonar_ping.wav", "offset_ms": 162.0, "gain": 0.46, "rate": 0.68, "bp": (300.0, 2600.0), "dur": 0.32, "pan": 0.30},
    ], _t("fake_dots_tagged"), master_gain=0.88, pan=0.0, reverb=0.10)

    place_layered(buf, [
        {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 1.58, "bp": (680.0, 5600.0), "dur": 0.60},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 40.0, "gain": 0.44, "rate": 1.10, "bp": (140.0, 3200.0), "dur": 1.35},
    ], _t("flare_reject_lock"), master_gain=0.88, pan=0.0, reverb=0.14)

    # Beat 4A: Exterior chase cut -> nose hatch seals flush -> rapid servo fin chatter & JVC exhaust vane surge
    place_foley(buf, "cinema_whoosh_fast.wav", 1429.0 / float(C.FPS), gain=0.62, pan=-0.14, rate=1.14, hp=100.0, dur=0.72, reverb=0.12)
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.24, "bp": (260.0, 4800.0), "dur": 0.52},
        {"name": "metal_latch_snap.wav", "offset_ms": 110.0, "gain": 0.86, "rate": 1.04, "hp": 220.0},
        {"name": "metal_clank_heavy.wav", "offset_ms": 124.0, "gain": 0.56, "rate": 1.12, "hp": 160.0, "dur": 0.45},
    ], _t("nose_cutaway_close"), master_gain=0.90, pan=0.08, reverb=0.10)

    # High-frequency fin servo chatter (dozens of adjustments/sec)
    t_fins = _t("servo_fins_start")
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.80, "rate": 1.48, "bp": (340.0, 6200.0), "dur": 1.35, "pan": -0.22},
        {"name": "machinery_servo.wav", "offset_ms": 165.0, "gain": 0.74, "rate": 1.72, "bp": (420.0, 6800.0), "dur": 1.20, "pan": 0.22},
        {"name": "hydraulic_hiss.wav", "offset_ms": 60.0, "gain": 0.52, "rate": 1.30, "hp": 600.0, "dur": 1.10},
    ], t_fins, master_gain=0.92, pan=0.0, reverb=0.10)
    for k in range(10):
        place_foley(
            buf, "gun_click_sear.wav", t_fins + k * 0.115, gain=0.46,
            pan=-0.38 if k % 2 == 0 else 0.38, rate=1.18 + 0.11 * (k % 4), hp=700.0, dur=0.12,
        )

    # Tungsten-copper JVC exhaust vanes vectoring supersonic rocket plume (f=1556) + pre-silence tension riser
    place_layered(buf, [
        {"name": "hydraulic_hiss.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 1.18, "hp": 300.0, "dur": 1.25},
        {"name": "rpg_launch_whoosh.wav", "offset_ms": 22.0, "gain": 0.76, "rate": 1.12, "hp": 110.0, "dur": 1.45},
        {"name": "rocket_engine_roar.wav", "offset_ms": 40.0, "gain": 0.84, "rate": 1.22, "bp": (90.0, 3800.0), "dur": 1.85},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 55.0, "gain": 0.62, "rate": 1.14, "hp": 220.0, "dur": 1.20},
    ], _t("vanes_vector_surge"), master_gain=0.94, pan=0.0, reverb=0.14)

    place_foley(buf, "cinema_riser_tension.wav", _t("bgm_silence_start") - 0.85, gain=0.42, rate=1.22, hp=120.0, lp=3600.0, dur=0.88, fade_in=0.10, fade_out=0.05)

    # Beat 4B: 50-G extreme turn snap -> rocket shriek peak -> optical laser fuse triple-ping
    place_layered(buf, [
        {"name": "rpg_launch_whoosh.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.04, "sub_hz": 46.0, "sub_gain": 0.58},
        {"name": "cinema_sub_drop.wav", "offset_ms": 8.0, "gain": 0.72, "rate": 0.94, "lp": 380.0, "dur": 1.35},
        {"name": "rocket_engine_roar.wav", "offset_ms": 18.0, "gain": 0.92, "rate": 1.28, "hp": 95.0, "dur": 2.40},
        {"name": "wind_rush_freefall.wav", "offset_ms": 30.0, "gain": 0.70, "rate": 1.38, "hp": 420.0, "dur": 2.20},
    ], t_50g, master_gain=0.98, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "jet_afterburner_roar.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.24, "hp": 120.0, "dur": 2.15, "pan": 0.16},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 14.0, "gain": 0.66, "rate": 1.26, "hp": 180.0, "dur": 1.35, "pan": -0.16},
        {"name": "metal_scrape_slide.wav", "offset_ms": 50.0, "gain": 0.34, "rate": 1.32, "bp": (550.0, 3800.0), "dur": 0.95},
    ], _t("rocket_shriek_peak"), master_gain=0.94, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 1.72, "bp": (900.0, 6800.0), "dur": 0.24},
        {"name": "sonar_ping.wav", "offset_ms": 135.0, "gain": 0.84, "rate": 2.04, "bp": (1100.0, 7400.0), "dur": 0.22},
        {"name": "sonar_ping.wav", "offset_ms": 265.0, "gain": 0.92, "rate": 2.38, "bp": (1200.0, 8200.0), "dur": 0.24},
        {"name": "electric_spark_zap.wav", "offset_ms": 270.0, "gain": 0.54, "rate": 1.48, "hp": 1200.0, "dur": 0.28},
    ], _t("laser_fuse_ping"), master_gain=0.94, pan=0.0, reverb=0.12)

    # HERO MONEY-SHOT: Dead-center warhead tail detonation + structural shear & tumbling debris scatter (f=1922, f=1952)
    place_layered(buf, [
        {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.06, "rate": 1.02, "sub_hz": 44.0, "sub_gain": 0.68},
        {"name": "explosion_deep_boom.wav", "offset_ms": 6.0, "gain": 1.12, "rate": 0.96, "lp": 2800.0},
        {"name": "explosion_concussion.wav", "offset_ms": 14.0, "gain": 0.86, "rate": 0.98},
        {"name": "metal_tear_rupture.wav", "offset_ms": 22.0, "gain": 0.92, "rate": 1.06, "hp": 160.0, "pan": 0.14},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 34.0, "gain": 0.80, "rate": 0.88, "hp": 120.0, "pan": -0.14},
    ], t_blast, master_gain=1.04, pan=0.0, reverb=0.22)

    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 0.92, "hp": 220.0, "pan": -0.24},
        {"name": "metal_tear_rupture.wav", "offset_ms": 32.0, "gain": 0.66, "rate": 1.18, "hp": 280.0, "pan": 0.24},
        {"name": "debris_fall_dirt.wav", "offset_ms": 48.0, "gain": 0.54, "rate": 1.12, "hp": 360.0, "dur": 1.35},
        {"name": "fire_crackle_loop.wav", "offset_ms": 20.0, "gain": 0.56, "rate": 1.05, "hp": 260.0, "dur": 1.45},
    ], _t("debris_scatter"), master_gain=0.92, pan=0.0, reverb=0.18)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Heat-Seeking Missile -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
