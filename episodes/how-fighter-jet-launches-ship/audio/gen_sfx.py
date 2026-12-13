"""gen_sfx.py — Permanent Real-Foley Engine for S2-16 Carrier Catapult (`studio_sfx_engine`, ZERO synth, <= 240 lines)."""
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

import catapult_contract as C  # noqa: E402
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
    n_fi, n_fo = int(round(0.015 * SR)), int(round(0.24 * SR))
    buf[:n_fi] *= np.linspace(0.0, 1.0, n_fi, dtype=np.float32)[:, None]
    buf[-n_fo:] *= np.linspace(1.0, 0.0, n_fo, dtype=np.float32)[:, None]
    pk = float(np.max(np.abs(buf))) or 1.0
    if pk > 0.92:
        buf = buf * (0.92 / pk)
    buf = (np.tanh(buf * 1.12) / np.tanh(1.12)).astype(np.float32)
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

    t_dive = _t("cutaway_dive")
    t_emerge = _t("deck_emerge")
    t_pop = _t("holdback_pop")
    t_wb = _t("water_brake_hit")

    # Continuous real carrier flight-deck maritime wind & subterranean C-13 steam-gallery beds
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_dive + 0.16, gain=0.070, lo=110.0, hi=2100.0, fade_s=0.22, rate=0.84)
    place_bed(buf, "ship_hull_groan.wav", 0.0, t_dive + 0.16, gain=0.040, lo=55.0, hi=460.0, fade_s=0.28, rate=0.92)
    place_bed(buf, "ship_hull_groan.wav", t_dive, t_emerge + 0.12, gain=0.052, lo=50.0, hi=380.0, fade_s=0.25, rate=0.76)
    place_bed(buf, "gas_hiss_pressurized.wav", t_dive + 0.25, t_emerge, gain=0.036, lo=420.0, hi=4800.0, fade_s=0.30, rate=0.88)
    place_bed(buf, "wind_rush_freefall.wav", t_emerge - 0.06, C.DURATION_S, gain=0.092, lo=100.0, hi=2800.0, fade_s=0.22, rate=0.96)

    # Beat 1A (f=12..189): 30-ton F/A-18E nose gear rolling across non-skid deck into catapult shuttle
    roll_dur = max(1.2, _t("shuttle_lock") - _t("jet_roll_start"))
    place_layered(buf, [
        {"name": "ship_hull_groan.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 0.90, "bp": (60.0, 420.0), "dur": roll_dur, "fade_in": 0.14},
        {"name": "metal_scrape_slide.wav", "offset_ms": 180.0, "gain": 0.42, "rate": 0.78, "bp": (260.0, 2400.0), "dur": max(0.8, roll_dur - 0.25)},
        {"name": "hydraulic_hiss.wav", "offset_ms": 620.0, "gain": 0.34, "rate": 0.92, "bp": (550.0, 4600.0), "dur": 1.15},
    ], _t("jet_roll_start"), master_gain=0.72, pan=-0.14, reverb=0.12)

    # Beat 1A (f=189): Forged steel launch bar drops & slams into deck shuttle spreader
    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 1.06, "rate": 0.88, "sub_hz": 48.0, "sub_gain": 0.54},
        {"name": "metal_impact_clang.wav", "offset_ms": 6.0, "gain": 0.88, "rate": 0.96, "hp": 160.0},
        {"name": "metal_latch_snap.wav", "offset_ms": 16.0, "gain": 0.82, "rate": 1.04, "hp": 320.0},
    ], _t("shuttle_lock"), master_gain=0.96, pan=-0.04, reverb=0.14)

    # Beat 1B (f=246, f=297): Steel holdback bar swings up & locks tension pin dead still
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 1.12, "bp": (240.0, 3800.0), "dur": 0.72},
        {"name": "metal_scrape_slide.wav", "offset_ms": 24.0, "gain": 0.48, "rate": 1.08, "bp": (420.0, 4200.0), "dur": 0.58},
    ], _t("holdback_engage"), master_gain=0.76, pan=-0.10, reverb=0.10)
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 1.04, "rate": 1.02, "hp": 260.0},
        {"name": "metal_clank_heavy.wav", "offset_ms": 8.0, "gain": 0.92, "rate": 1.10, "sub_hz": 54.0, "sub_gain": 0.42},
        {"name": "pneumatic_release.wav", "offset_ms": 20.0, "gain": 0.48, "rate": 1.18, "hp": 420.0, "dur": 0.42},
    ], _t("holdback_pin"), master_gain=0.94, pan=0.0, reverb=0.12)

    # Beat 1C (f=432..528): Armored hydraulic Jet Blast Deflector rises 0->48 deg & locks
    jbd_dur = max(1.0, _t("jbd_locked") - _t("jbd_rise_start"))
    place_layered(buf, [
        {"name": "hydraulic_hiss.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.92, "bp": (180.0, 5600.0), "dur": jbd_dur + 0.12, "fade_in": 0.08},
        {"name": "machinery_servo.wav", "offset_ms": 18.0, "gain": 0.82, "rate": 0.86, "bp": (140.0, 3600.0), "dur": jbd_dur + 0.05, "fade_in": 0.08},
        {"name": "ship_hull_groan.wav", "offset_ms": 40.0, "gain": 0.46, "rate": 1.04, "bp": (80.0, 620.0), "dur": jbd_dur},
    ], _t("jbd_rise_start"), master_gain=0.88, pan=0.10, reverb=0.16)
    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 0.80, "sub_hz": 46.0, "sub_gain": 0.56},
        {"name": "metal_impact_clang.wav", "offset_ms": 10.0, "gain": 0.82, "rate": 0.88, "hp": 140.0},
        {"name": "pneumatic_release.wav", "offset_ms": 22.0, "gain": 0.62, "rate": 0.94, "hp": 300.0, "dur": 0.55},
    ], _t("jbd_locked"), master_gain=0.96, pan=0.08, reverb=0.16)

    # Beat 2A (f=618, f=656, f=702): Pilot slams throttles -> twin F414 afterburners ignite & shake steel deck!
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.84, "rate": 1.18, "hp": 380.0},
        {"name": "machinery_servo.wav", "offset_ms": 16.0, "gain": 0.68, "rate": 1.44, "bp": (420.0, 6800.0), "dur": 0.95},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 30.0, "gain": 0.82, "rate": 0.92, "dur": 2.90, "fade_in": 0.14},
    ], _t("throttle_slam"), master_gain=0.92, pan=-0.06, reverb=0.14)
    place_layered(buf, [
        {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.94, "lp": 2200.0, "sub_hz": 44.0, "sub_gain": 0.64},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 8.0, "gain": 1.08, "rate": 1.02, "dur": 2.65, "pan": -0.18},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 24.0, "gain": 1.02, "rate": 0.98, "dur": 2.55, "pan": 0.18},
        {"name": "cinema_sub_drop.wav", "offset_ms": 12.0, "gain": 0.72, "rate": 0.90, "lp": 240.0, "dur": 1.25},
    ], _t("afterburner_ignite"), master_gain=1.02, pan=0.0, reverb=0.18)
    place_layered(buf, [
        {"name": "ship_hull_groan.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 0.82, "bp": (55.0, 480.0), "dur": 1.55},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 15.0, "gain": 0.48, "rate": 1.06, "hp": 1200.0, "dur": 1.40},
    ], _t("deck_shake_peak"), master_gain=0.84, pan=0.0, reverb=0.14)

    # Beat 2B (f=786..1159): Cutaway dive below deck -> nuclear steam valves open -> 1,050 PSI cylinder flood!
    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.04, "bp": (140.0, 4200.0), "dur": 0.92},
        {"name": "metal_scrape_slide.wav", "offset_ms": 18.0, "gain": 0.56, "rate": 1.12, "bp": (320.0, 4600.0), "dur": 0.68},
        {"name": "pneumatic_release.wav", "offset_ms": 34.0, "gain": 0.52, "rate": 1.06, "hp": 340.0, "dur": 0.54},
    ], t_dive, master_gain=0.88, pan=-0.06, reverb=0.12)

    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.92, "sub_hz": 50.0, "sub_gain": 0.44},
        {"name": "steam_catapult_hiss.wav", "offset_ms": 14.0, "gain": 0.98, "rate": 0.94, "dur": 2.45, "fade_in": 0.08, "pan": -0.14},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 28.0, "gain": 0.82, "rate": 1.04, "hp": 650.0, "dur": 2.30, "pan": 0.14},
        {"name": "hydraulic_hiss.wav", "offset_ms": 42.0, "gain": 0.56, "rate": 0.96, "bp": (260.0, 3800.0), "dur": 1.85},
    ], _t("steam_valve_open"), master_gain=0.94, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "steam_catapult_hiss.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 1.06, "dur": 2.60, "fade_in": 0.10},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 20.0, "gain": 0.86, "rate": 1.14, "hp": 800.0, "dur": 2.45},
    ], _t("steam_flood_peak"), master_gain=0.94, pan=0.0, reverb=0.16)

    # 1,050 PSI hair-trigger tension surge climbing straight into 300ms digital BGM silence (f=1074..1159)
    place_layered(buf, [
        {"name": "cinema_riser_tension.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.12, "bp": (90.0, 5400.0), "dur": 1.48, "fade_in": 0.08, "fade_out": 0.03},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 12.0, "gain": 0.84, "rate": 1.24, "hp": 950.0, "dur": 1.42, "fade_out": 0.03},
        {"name": "ship_hull_groan.wav", "offset_ms": 20.0, "gain": 0.62, "rate": 1.16, "bp": (90.0, 1200.0), "dur": 1.38},
    ], _t("pressure_spike"), master_gain=0.96, pan=0.0, reverb=0.14)
    # Crisp holdback shear-pin tick inside the 300ms BGM silence right before explosive pop!
    place_foley(buf, "metal_latch_snap.wav", _t("bgm_silence_start") + 0.05, gain=0.76, pan=0.0, rate=1.28, hp=650.0, dur=0.22, reverb=0.10)

    # Beat 3A (f=1177): EXPLOSIVE HOLDBACK POP-RELEASE & CATAPULT IGNITION!
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 1.12, "sub_hz": 44.0, "sub_gain": 0.70},
        {"name": "pneumatic_release.wav", "offset_ms": 4.0, "gain": 1.06, "rate": 1.08, "hp": 220.0},
        {"name": "metal_latch_snap.wav", "offset_ms": 2.0, "gain": 0.94, "rate": 1.24, "hp": 520.0},
        {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.92, "rate": 0.92, "lp": 300.0, "dur": 1.35},
        {"name": "steam_catapult_hiss.wav", "offset_ms": 14.0, "gain": 1.04, "rate": 1.14, "dur": 2.55},
    ], t_pop, master_gain=1.08, pan=0.0, reverb=0.18)

    # Beat 3B (f=1260): Twin forged pistons rocketing through slotted C-13 tubes (pan L -> R)
    place_layered(buf, [
        {"name": "steam_catapult_hiss.wav", "offset_ms": 0.0, "gain": 1.04, "rate": 1.22, "dur": 2.40, "pan": -0.20},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 18.0, "gain": 0.94, "rate": 1.08, "dur": 2.35, "pan": 0.16},
        {"name": "machinery_servo.wav", "offset_ms": 10.0, "gain": 0.72, "rate": 1.48, "bp": (260.0, 6200.0), "dur": 2.10},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 45.0, "gain": 0.78, "rate": 1.12, "hp": 140.0, "dur": 1.15, "pan": 0.24},
    ], _t("piston_rocket"), master_gain=0.98, pan=0.0, reverb=0.16)

    # Beat 3C (f=1392, f=1536, f=1662): Emerge onto sunlit deck -> 0 to 165 mph supersonic catapult blast!
    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.94, "rate": 1.16, "hp": 120.0, "dur": 1.05, "pan": -0.18},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 12.0, "gain": 1.10, "rate": 1.04, "dur": 3.20},
        {"name": "steam_catapult_hiss.wav", "offset_ms": 22.0, "gain": 0.96, "rate": 1.18, "dur": 2.80, "pan": 0.16},
    ], t_emerge, master_gain=1.02, pan=0.0, reverb=0.18)

    place_layered(buf, [
        {"name": "jet_afterburner_roar.wav", "offset_ms": 0.0, "gain": 1.12, "rate": 1.10, "dur": 3.40, "pan": -0.16},
        {"name": "steam_catapult_hiss.wav", "offset_ms": 14.0, "gain": 0.98, "rate": 1.24, "dur": 2.95, "pan": 0.18},
        {"name": "cinema_sub_drop.wav", "offset_ms": 8.0, "gain": 0.80, "rate": 0.94, "lp": 280.0, "dur": 1.40},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 30.0, "gain": 0.88, "rate": 1.22, "hp": 160.0, "dur": 1.25, "pan": 0.28},
    ], _t("catapult_blast"), master_gain=1.04, pan=0.0, reverb=0.18)

    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 1.28, "hp": 140.0, "dur": 1.35, "pan": -0.26},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 16.0, "gain": 1.04, "rate": 1.16, "dur": 2.80, "pan": 0.28},
        {"name": "gas_hiss_pressurized.wav", "offset_ms": 22.0, "gain": 0.62, "rate": 1.28, "hp": 900.0, "dur": 1.65},
    ], _t("peak_165mph"), master_gain=1.02, pan=0.0, reverb=0.18)

    # Beat 4 (f=1852, f=1883, f=1959): Bow water-brake plunge arrest -> shuttle dead stop -> skyward F/A-18E leap!
    place_layered(buf, [
        {"name": "water_splash_heavy.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 1.00, "sub_hz": 44.0, "sub_gain": 0.62},
        {"name": "water_plunge_submerge.wav", "offset_ms": 8.0, "gain": 1.06, "rate": 0.96},
        {"name": "metal_impact_clang.wav", "offset_ms": 2.0, "gain": 0.96, "rate": 0.88, "hp": 140.0},
        {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.84, "rate": 0.90, "lp": 260.0, "dur": 1.20},
        {"name": "underwater_bubbles.wav", "offset_ms": 34.0, "gain": 0.80, "rate": 1.08, "dur": 1.55},
        {"name": "pneumatic_release.wav", "offset_ms": 18.0, "gain": 0.72, "rate": 1.02, "hp": 360.0, "dur": 0.72},
    ], t_wb, master_gain=1.06, pan=-0.06, reverb=0.18)

    place_layered(buf, [
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 0.86, "sub_hz": 48.0, "sub_gain": 0.48},
        {"name": "hydraulic_hiss.wav", "offset_ms": 16.0, "gain": 0.74, "rate": 1.08, "hp": 320.0, "dur": 0.85},
        {"name": "water_splash_heavy.wav", "offset_ms": 24.0, "gain": 0.62, "rate": 1.14, "hp": 420.0, "dur": 0.95},
    ], _t("shuttle_stop"), master_gain=0.92, pan=-0.08, reverb=0.14)

    place_layered(buf, [
        {"name": "jet_afterburner_roar.wav", "offset_ms": 0.0, "gain": 1.06, "rate": 1.12, "dur": 1.65, "pan": 0.16, "fade_out": 0.25},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 12.0, "gain": 0.98, "rate": 1.18, "hp": 140.0, "dur": 1.35, "pan": 0.28},
        {"name": "pneumatic_release.wav", "offset_ms": 28.0, "gain": 0.56, "rate": 1.16, "hp": 380.0, "dur": 0.58},
    ], _t("jet_liftoff") - 0.12, master_gain=0.98, pan=0.12, reverb=0.20)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Carrier Catapult -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
