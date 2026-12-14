"""gen_sfx.py — Hollywood Aviation & Missile Real-Foley Engine for S2-06 (`assets/sfx_library/`, ZERO synth, <= 240 lines)."""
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
    # Draw strictly from the 64 genuine recorded CC0 studio WAVs in assets/sfx_library/
    set_episode_samples_dir(None)
    n_tot = int(round(C.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_ir0, t_ir1 = _t("ir_vision_enter"), 1428.0 / float(C.FPS)
    t_sil0, t_50g, t_blast = _t("bgm_silence_start"), _t("turn_50g_snap"), _t("tail_blast")

    # ── Realistic High-Altitude Supersonic Aviation & Afterburner Beds (balanced for crystal-clear VO) ──
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_ir0 + 0.12, gain=0.10, lo=100.0, hi=2600.0, fade_s=0.30, rate=1.14)
    place_bed(buf, "rocket_engine_roar.wav", 0.0, t_ir0 + 0.12, gain=0.048, lo=85.0, hi=1350.0, fade_s=0.30, rate=1.08)
    place_bed(buf, "wind_rush_freefall.wav", t_ir0, t_ir1, gain=0.042, lo=110.0, hi=1700.0, fade_s=0.25, rate=0.94)
    place_bed(buf, "jet_afterburner_roar.wav", t_ir0, t_ir1 + 0.08, gain=0.095, lo=85.0, hi=2400.0, fade_s=0.28, rate=1.06)
    place_bed(buf, "wind_rush_freefall.wav", t_ir1, t_sil0, gain=0.11, lo=95.0, hi=3200.0, fade_s=0.22, rate=1.18)
    place_bed(buf, "rocket_engine_roar.wav", t_ir1, t_sil0, gain=0.12, lo=80.0, hi=2400.0, fade_s=0.20, rate=1.14)
    place_bed(buf, "wind_rush_freefall.wav", t_50g, C.DURATION_S, gain=0.15, lo=90.0, hi=3800.0, fade_s=0.16, rate=1.26)
    place_bed(buf, "rocket_engine_roar.wav", t_50g, t_blast + 0.05, gain=0.18, lo=75.0, hi=3000.0, fade_s=0.12, rate=1.22)
    place_bed(buf, "jet_afterburner_roar.wav", t_50g, t_blast + 0.06, gain=0.16, lo=90.0, hi=3400.0, fade_s=0.14, rate=1.18)

    # Opening Mach-2.5 macro fly-in swoosh
    place_foley(buf, "cinema_whoosh_fast.wav", 0.03, gain=0.46, pan=-0.18, rate=1.08, hp=110.0, lp=4400.0, dur=1.05, reverb=0.12)

    # ── BEAT 1: Mechanical Nose Cutaway Slide, Precision IR Gimbal Servo & 77K Cryo Pressurization ──
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.16, "hp": 240.0},
        {"name": "metal_scrape_slide.wav", "offset_ms": 14.0, "gain": 0.78, "rate": 1.12, "bp": (260.0, 5200.0), "dur": 0.86},
        {"name": "pneumatic_release.wav", "offset_ms": 26.0, "gain": 0.72, "rate": 1.22, "hp": 360.0, "dur": 0.78},
        {"name": "machinery_servo.wav", "offset_ms": 38.0, "gain": 0.54, "rate": 1.24, "bp": (300.0, 5000.0), "dur": 0.75},
    ], _t("nose_cutaway_open"), master_gain=0.92, pan=-0.12, reverb=0.10)

    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.44, "bp": (360.0, 5800.0), "dur": 0.80},
        {"name": "sonar_ping.wav", "offset_ms": 24.0, "gain": 0.40, "rate": 1.30, "bp": (680.0, 4800.0), "dur": 0.55},
    ], _t("ir_eye_reveal"), master_gain=0.88, pan=0.08, reverb=0.12)

    place_layered(buf, [
        {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 1.10, "hp": 280.0, "dur": 0.90},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 16.0, "gain": 0.96, "rate": 1.16, "hp": 850.0, "dur": 2.45},
        {"name": "machinery_servo.wav", "offset_ms": 35.0, "gain": 0.46, "rate": 0.84, "bp": (140.0, 1800.0), "dur": 1.90},
    ], _t("cryo_cooler_start"), master_gain=0.94, pan=0.0, reverb=0.10)

    place_layered(buf, [
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 1.38, "hp": 2000.0, "dur": 1.65},
        {"name": "smoke_hiss_vent.wav", "offset_ms": 20.0, "gain": 0.56, "rate": 1.24, "hp": 1400.0, "dur": 1.40},
        {"name": "glass_crack_impact.wav", "offset_ms": 48.0, "gain": 0.36, "rate": 1.76, "hp": 2500.0, "dur": 0.52, "pan": -0.20},
        {"name": "glass_crack_impact.wav", "offset_ms": 215.0, "gain": 0.30, "rate": 1.96, "hp": 2800.0, "dur": 0.46, "pan": 0.20},
    ], _t("cryo_frost_chill"), master_gain=0.88, pan=0.0, reverb=0.12)

    # ── BEAT 2: Precision IR Gimbal Scan, FLIR Optical Dive & Wing-Shape Thermal Lock ──
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 1.30, "bp": (320.0, 4800.0), "dur": 1.15},
        {"name": "sonar_ping.wav", "offset_ms": 20.0, "gain": 0.50, "rate": 0.82, "bp": (360.0, 3400.0), "dur": 0.85},
    ], _t("seeker_scan_start"), master_gain=0.88, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.18, "hp": 140.0, "dur": 0.82},
        {"name": "electric_spark_zap.wav", "offset_ms": 12.0, "gain": 0.44, "rate": 1.38, "bp": (800.0, 5800.0), "dur": 0.36},
    ], t_ir0, master_gain=0.90, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 0.58, "rate": 1.12, "bp": (460.0, 4400.0), "dur": 0.78},
        {"name": "railgun_em_discharge.wav", "offset_ms": 35.0, "gain": 0.32, "rate": 1.46, "bp": (700.0, 4800.0), "dur": 0.68},
    ], _t("thermal_map_sweep"), master_gain=0.88, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.46, "bp": (620.0, 5400.0), "dur": 0.48},
        {"name": "sonar_ping.wav", "offset_ms": 132.0, "gain": 0.78, "rate": 1.66, "bp": (700.0, 6000.0), "dur": 0.62},
        {"name": "metal_latch_snap.wav", "offset_ms": 138.0, "gain": 0.54, "rate": 1.38, "hp": 450.0},
    ], _t("wing_shape_lock"), master_gain=0.94, pan=0.0, reverb=0.14)

    # ── BEAT 3: 6x Staggered MTV Decoy Flare Ejection Pops & Magnesium Hiss + Fake-Dot Rejection ──
    for idx in range(1, 7):
        pan = -0.56 if idx % 2 == 1 else 0.56
        rv = 0.94 + 0.05 * (idx % 3)
        place_layered(buf, [
            {"name": "airbag_pop_deploy.wav", "offset_ms": 0.0, "gain": 0.92, "rate": rv * 1.12, "hp": 85.0, "dur": 0.40},
            {"name": "fire_whoosh_ignite.wav", "offset_ms": 10.0, "gain": 0.88, "rate": rv * 1.24, "hp": 180.0, "dur": 0.78},
            {"name": "smoke_hiss_vent.wav", "offset_ms": 22.0, "gain": 0.64, "rate": rv * 1.28, "hp": 1200.0, "dur": 0.76},
        ], _t(f"flare_pop_{idx}"), master_gain=0.92, pan=pan, reverb=0.14)

    place_layered(buf, [
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 1.26, "hp": 600.0, "pan": -0.32},
        {"name": "sonar_ping.wav", "offset_ms": 18.0, "gain": 0.48, "rate": 0.64, "bp": (300.0, 2600.0), "dur": 0.32, "pan": -0.32},
        {"name": "gun_click_sear.wav", "offset_ms": 145.0, "gain": 0.76, "rate": 1.36, "hp": 600.0, "pan": 0.32},
        {"name": "sonar_ping.wav", "offset_ms": 162.0, "gain": 0.48, "rate": 0.68, "bp": (300.0, 2600.0), "dur": 0.32, "pan": 0.32},
    ], _t("fake_dots_tagged"), master_gain=0.90, pan=0.0, reverb=0.10)

    place_layered(buf, [
        {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.60, "bp": (680.0, 5600.0), "dur": 0.60},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 38.0, "gain": 0.48, "rate": 1.10, "bp": (140.0, 3200.0), "dur": 1.35},
    ], _t("flare_reject_lock"), master_gain=0.90, pan=0.0, reverb=0.14)

    # ── BEAT 4A: Flush Cutaway Seal, High-Frequency Fin & Exhaust Vane Flutter ──
    place_foley(buf, "cinema_whoosh_fast.wav", 1429.0 / float(C.FPS), gain=0.68, pan=-0.16, rate=1.14, hp=100.0, dur=0.72, reverb=0.12)
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.18, "bp": (260.0, 4800.0), "dur": 0.46},
        {"name": "machinery_servo.wav", "offset_ms": 20.0, "gain": 0.64, "rate": 1.24, "bp": (260.0, 4800.0), "dur": 0.50},
        {"name": "metal_latch_snap.wav", "offset_ms": 110.0, "gain": 0.90, "rate": 1.04, "hp": 220.0},
        {"name": "metal_clank_heavy.wav", "offset_ms": 124.0, "gain": 0.60, "rate": 1.12, "hp": 160.0, "dur": 0.45},
    ], _t("nose_cutaway_close"), master_gain=0.92, pan=0.08, reverb=0.10)

    t_fins = _t("servo_fins_start")
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.52, "bp": (340.0, 6200.0), "dur": 1.35, "pan": -0.26},
        {"name": "machinery_servo.wav", "offset_ms": 155.0, "gain": 0.78, "rate": 1.76, "bp": (420.0, 6800.0), "dur": 1.25, "pan": 0.26},
        {"name": "metal_latch_snap.wav", "offset_ms": 28.0, "gain": 0.64, "rate": 1.42, "hp": 420.0},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 75.0, "gain": 0.56, "rate": 1.38, "hp": 240.0, "dur": 0.82},
    ], t_fins, master_gain=0.94, pan=0.0, reverb=0.10)
    for k in range(10):
        place_foley(
            buf, "metal_latch_snap.wav" if k % 3 == 0 else "gun_click_sear.wav",
            t_fins + k * 0.112, gain=0.46, pan=-0.38 if k % 2 == 0 else 0.38,
            rate=1.22 + 0.10 * (k % 4), hp=720.0, dur=0.12,
        )

    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.62, "bp": (360.0, 5800.0), "dur": 1.05},
        {"name": "hydraulic_hiss.wav", "offset_ms": 16.0, "gain": 0.74, "rate": 1.20, "hp": 300.0, "dur": 1.20},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 24.0, "gain": 0.78, "rate": 1.18, "hp": 140.0, "dur": 1.35},
        {"name": "rocket_engine_roar.wav", "offset_ms": 42.0, "gain": 0.84, "rate": 1.22, "bp": (90.0, 3800.0), "dur": 1.65},
    ], _t("vanes_vector_surge"), master_gain=0.94, pan=0.0, reverb=0.14)

    place_foley(buf, "cinema_riser_tension.wav", t_sil0 - 0.88, gain=0.46, rate=1.20, hp=120.0, lp=3600.0, dur=0.88, fade_in=0.10, fade_out=0.04)

    # ── BEAT 4B CLIMAX: 50-G Snap Turn (post-300ms silence) -> Rocket Shriek -> Laser Fuse -> Massive Tail Blast ──
    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.08, "hp": 110.0, "dur": 1.40, "sub_hz": 46.0, "sub_gain": 0.62},
        {"name": "rpg_launch_whoosh.wav", "offset_ms": 6.0, "gain": 0.96, "rate": 1.04},
        {"name": "cinema_sub_drop.wav", "offset_ms": 8.0, "gain": 0.78, "rate": 0.94, "lp": 360.0, "dur": 1.35},
        {"name": "rocket_engine_roar.wav", "offset_ms": 14.0, "gain": 0.96, "rate": 1.30, "hp": 90.0, "dur": 2.45},
    ], t_50g, master_gain=1.00, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "rocket_engine_roar.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.36, "hp": 140.0, "dur": 2.05, "pan": -0.16},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 10.0, "gain": 0.84, "rate": 1.24, "hp": 120.0, "dur": 2.10, "pan": 0.16},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 18.0, "gain": 0.72, "rate": 1.28, "hp": 180.0, "dur": 1.35},
    ], _t("rocket_shriek_peak"), master_gain=0.96, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 1.76, "bp": (950.0, 7000.0), "dur": 0.22},
        {"name": "sonar_ping.wav", "offset_ms": 135.0, "gain": 0.88, "rate": 2.08, "bp": (1100.0, 7600.0), "dur": 0.22},
        {"name": "sonar_ping.wav", "offset_ms": 265.0, "gain": 0.96, "rate": 2.42, "bp": (1200.0, 8400.0), "dur": 0.24},
        {"name": "electric_spark_zap.wav", "offset_ms": 270.0, "gain": 0.58, "rate": 1.50, "hp": 1200.0, "dur": 0.28},
    ], _t("laser_fuse_ping"), master_gain=0.96, pan=0.0, reverb=0.12)

    # HERO MONEY-SHOT: Massive multi-layer laser-proximity tail detonation (f=1922) + tumbling debris (f=1952)
    place_layered(buf, [
        {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.10, "rate": 1.02, "sub_hz": 44.0, "sub_gain": 0.72},
        {"name": "explosion_deep_boom.wav", "offset_ms": 6.0, "gain": 1.14, "rate": 0.95, "lp": 2800.0},
        {"name": "cinema_sub_drop.wav", "offset_ms": 10.0, "gain": 0.92, "rate": 0.88, "lp": 280.0, "dur": 1.60},
        {"name": "metal_tear_rupture.wav", "offset_ms": 18.0, "gain": 0.96, "rate": 1.06, "hp": 160.0, "pan": 0.16},
        {"name": "explosion_concussion.wav", "offset_ms": 24.0, "gain": 0.82, "rate": 0.98},
        {"name": "debris_fall_dirt.wav", "offset_ms": 38.0, "gain": 0.70, "rate": 1.08, "hp": 280.0, "dur": 1.55, "pan": -0.18},
    ], t_blast, master_gain=1.06, pan=0.0, reverb=0.22)

    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.76, "rate": 0.92, "hp": 220.0, "pan": -0.26},
        {"name": "metal_tear_rupture.wav", "offset_ms": 30.0, "gain": 0.70, "rate": 1.18, "hp": 280.0, "pan": 0.26},
        {"name": "debris_fall_dirt.wav", "offset_ms": 48.0, "gain": 0.62, "rate": 1.14, "hp": 340.0, "dur": 1.40},
        {"name": "fire_crackle_loop.wav", "offset_ms": 20.0, "gain": 0.60, "rate": 1.05, "hp": 260.0, "dur": 1.50},
    ], _t("debris_scatter"), master_gain=0.94, pan=0.0, reverb=0.18)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Hollywood Real-Foley S2-06 -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
