"""gen_sfx.py — Real Studio Foley for S2-27 Car Airbag (`studio_sfx_engine`, ZERO synth, <= 220 lines)."""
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

import airbag_contract as C  # noqa: E402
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
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.18 * SR))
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
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(C.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    # Clean crash-test facility room-tone bed + sled rail approach (f=1..50)
    place_bed(buf, "wind_rush_freefall.wav", 0.0, C.DURATION_S, gain=0.026, lo=65.0, hi=950.0, fade_s=0.35, rate=0.65)
    place_foley(buf, "machinery_servo.wav", 0.02, gain=0.34, pan=-0.20, rate=1.18, bp=(140.0, 3200.0), dur=0.86, fade_in=0.03, fade_out=0.06, reverb=0.10)
    place_foley(buf, "cinema_whoosh_fast.wav", 0.14, gain=0.40, pan=-0.10, rate=1.14, hp=95.0, dur=0.78, reverb=0.10)

    # Beat 1A: 35-mph concrete barrier crash impact (f=51)
    place_layered(buf, [
        {"name": "car_crash_crunch.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.98, "sub_hz": 44.0, "sub_gain": 0.65},
        {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.72, "rate": 0.92, "lp": 360.0, "dur": 1.35},
        {"name": "metal_impact_clang.wav", "offset_ms": 12.0, "gain": 0.74, "rate": 0.92, "hp": 140.0, "dur": 1.25, "pan": -0.22},
        {"name": "glass_shatter_heavy.wav", "offset_ms": 26.0, "gain": 0.58, "rate": 1.04, "hp": 450.0, "dur": 1.40, "pan": 0.24},
    ], _t("bumper_barrier_impact"), master_gain=0.98, pan=0.0, reverb=0.16)

    # Beat 1A/1B: Front MEMS accelerometer trigger (f=101) & high-voltage SRS pulse (f=258)
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.28, "hp": 320.0},
        {"name": "electric_spark_zap.wav", "offset_ms": 12.0, "gain": 0.86, "rate": 1.18, "hp": 260.0, "dur": 0.65},
        {"name": "metal_clank_heavy.wav", "offset_ms": 22.0, "gain": 0.36, "rate": 1.34, "bp": (300.0, 4200.0), "dur": 0.45},
    ], _t("mems_sensor_trigger"), master_gain=0.92, pan=0.16, reverb=0.10)

    place_layered(buf, [
        {"name": "electric_spark_zap.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.08, "hp": 220.0, "pan": -0.24},
        {"name": "electric_taser_arc.wav", "offset_ms": 20.0, "gain": 0.58, "rate": 1.16, "bp": (350.0, 7500.0), "dur": 1.15, "pan": 0.20},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 10.0, "gain": 0.44, "rate": 1.35, "hp": 180.0, "dur": 0.85},
    ], _t("electric_pulse_fire"), master_gain=0.92, pan=0.0, reverb=0.12)

    # Beat 2A: Car teardown / CNC steering wheel hub cutaway & pellet canister reveal (f=404, f=521)
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.68, "rate": 1.04, "bp": (160.0, 4200.0), "dur": 1.20, "pan": -0.18},
        {"name": "metal_clank_heavy.wav", "offset_ms": 46.0, "gain": 0.74, "rate": 0.96, "hp": 140.0, "dur": 0.90, "pan": 0.18},
        {"name": "metal_scrape_slide.wav", "offset_ms": 18.0, "gain": 0.48, "rate": 1.12, "bp": (360.0, 5200.0), "dur": 0.95},
    ], _t("hub_cutaway_open"), master_gain=0.92, pan=0.0, reverb=0.12)

    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.70, "rate": 0.92, "hp": 200.0},
        {"name": "metal_scrape_slide.wav", "offset_ms": 16.0, "gain": 0.46, "rate": 1.24, "bp": (500.0, 5600.0), "dur": 0.75, "pan": -0.15},
        {"name": "cinema_riser_tension.wav", "offset_ms": 60.0, "gain": 0.38, "rate": 1.15, "hp": 90.0, "lp": 3600.0, "dur": 1.65},
    ], _t("pellet_chamber_reveal"), master_gain=0.88, pan=0.0, reverb=0.12)

    # Beat 2B: Pyrotechnic squib igniter spark (f=636) & nitrogen gas surge (f=700) building into silence (f=820)
    place_layered(buf, [
        {"name": "electric_spark_zap.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.14, "hp": 240.0},
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.22, "hp": 400.0},
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 16.0, "gain": 0.84, "rate": 1.16, "hp": 120.0, "dur": 1.10, "sub_hz": 58.0, "sub_gain": 0.38},
    ], _t("squib_igniter_spark"), master_gain=0.95, pan=0.0, reverb=0.12)

    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 0.96, "dur": 1.45, "sub_hz": 50.0, "sub_gain": 0.44},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 22.0, "gain": 0.76, "rate": 1.12, "hp": 180.0, "dur": 1.80, "fade_out": 0.12},
        {"name": "cinema_riser_tension.wav", "offset_ms": 30.0, "gain": 0.52, "rate": 1.24, "hp": 110.0, "dur": 1.85, "fade_out": 0.05},
    ], _t("nitrogen_surge_flash"), master_gain=0.94, pan=0.0, reverb=0.14)

    # Beat 3A: MASSIVE 200-mph airbag deployment right after 300ms BGM silence (f=838 seam pop, f=856 blast)
    place_layered(buf, [
        {"name": "airbag_pop_deploy.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 1.02, "sub_hz": 42.0, "sub_gain": 0.70},
        {"name": "explosion_crack_c4.wav", "offset_ms": 8.0, "gain": 0.72, "rate": 1.14, "hp": 85.0, "dur": 1.20},
        {"name": "metal_tear_rupture.wav", "offset_ms": 12.0, "gain": 0.44, "rate": 1.22, "hp": 220.0, "dur": 0.75, "pan": -0.18},
    ], _t("cover_seam_pop"), master_gain=1.00, pan=0.0, reverb=0.18)

    place_layered(buf, [
        {"name": "fabric_whip_flapping.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.18, "dur": 1.45, "pan": 0.18},
        {"name": "pneumatic_release.wav", "offset_ms": 10.0, "gain": 0.68, "rate": 1.06, "hp": 110.0, "dur": 1.10},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 16.0, "gain": 0.64, "rate": 1.12, "dur": 1.15, "pan": -0.18},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 0.92, "lp": 360.0, "dur": 1.25},
    ], _t("bag_200mph_blast"), master_gain=0.96, pan=0.0, reverb=0.16)

    # Beat 3B: 30ms full bag taut lock (f=1201) + cutaway close (f=1224)
    place_layered(buf, [
        {"name": "parachute_canopy_snap.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.14, "sub_hz": 52.0, "sub_gain": 0.42},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 18.0, "gain": 0.68, "rate": 1.05, "dur": 0.95},
    ], _t("bag_full_30ms"), master_gain=0.90, pan=0.0, reverb=0.12)

    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.42, "rate": 1.15, "bp": (220.0, 4200.0), "dur": 0.55},
        {"name": "metal_latch_snap.wav", "offset_ms": 34.0, "gain": 0.62, "rate": 1.05, "hp": 240.0},
    ], _t("cutaway_close"), master_gain=0.82, pan=-0.12, reverb=0.10)

    # Beat 4A/4B: Rear vent ports bleed hot gas (f=1304), soft face cushion sink (f=1365), zero-bounce stop (f=1539)
    place_layered(buf, [
        {"name": "pneumatic_release.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 0.96, "bp": (180.0, 5600.0), "dur": 1.35, "pan": -0.20},
        {"name": "smoke_hiss_vent.wav", "offset_ms": 22.0, "gain": 0.78, "rate": 1.02, "hp": 220.0, "dur": 1.75, "pan": 0.20},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 60.0, "gain": 0.46, "rate": 0.86, "bp": (260.0, 4800.0), "dur": 2.10},
    ], _t("rear_vents_bleed"), master_gain=0.92, pan=0.0, reverb=0.14)

    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.90, "rate": 0.84, "lp": 1400.0, "sub_hz": 48.0, "sub_gain": 0.42},
        {"name": "fabric_whip_flapping.wav", "offset_ms": 18.0, "gain": 0.58, "rate": 0.76, "lp": 2200.0, "dur": 1.15},
        {"name": "smoke_hiss_vent.wav", "offset_ms": 30.0, "gain": 0.52, "rate": 0.88, "hp": 240.0, "dur": 1.55},
    ], _t("dummy_face_cushion"), master_gain=0.92, pan=-0.08, reverb=0.14)

    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.46, "rate": 0.72, "lp": 950.0, "dur": 0.80},
        {"name": "smoke_hiss_vent.wav", "offset_ms": 16.0, "gain": 0.38, "rate": 0.78, "bp": (200.0, 3200.0), "dur": 1.40, "fade_in": 0.05, "fade_out": 0.35},
    ], _t("soft_sink_stop"), master_gain=0.84, pan=0.0, reverb=0.14)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Car Airbag -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
