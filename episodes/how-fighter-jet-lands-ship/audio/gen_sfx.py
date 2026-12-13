"""gen_sfx.py — Permanent Real-Foley Engine for S2-17 Carrier Trap (`studio_sfx_engine`, ZERO synth, <= 240 lines)."""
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

import arrestor_contract as C  # noqa: E402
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
    """Build 34.0s carrier arresting Foley stem using 100% real CC0 studio WAVs synced +/-1f to C.EV."""
    set_episode_samples_dir(AUDIO_DIR / "samples")
    n_tot = int(round(C.DURATION_S * SR))
    buf = np.zeros((n_tot, 2), dtype=np.float32)

    t_td = _t("tire_touchdown_slam")
    t_str = _t("strut_compress_peak")
    t_hk = _t("hook_deck_scrape")
    t_thr = _t("throttle_slam_fwd")
    t_ab = _t("afterburner_surge")
    t_blt = _t("bolter_tension_surge")
    t_w1 = _t("wire1_pass")
    t_w2 = _t("wire2_pass")
    t_sil0 = _t("bgm_silence_start")
    t_snag = _t("wire3_snag")
    t_spk = _t("spark_shower_burst")
    t_pay = _t("cable_payout_peak")
    t_dive = _t("below_deck_dive")
    t_shv = _t("sheave_spin_whir")
    t_hyd = _t("hydraulic_piston_groan")
    t_ret = _t("deck_return_cut")
    t_stop = _t("jet_dead_stop")
    t_dip = _t("nose_dip_settle")
    t_idle = _t("engines_to_idle")

    # Continuous real carrier flight-deck wind, Atlantic stern ocean spray & transparent-bay turbine beds
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_dive + 0.25, gain=0.11, lo=110.0, hi=2600.0, fade_s=0.35, rate=0.96)
    place_bed(buf, "water_splash_heavy.wav", 0.0, t_dive, gain=0.032, lo=160.0, hi=1200.0, fade_s=0.45, rate=0.78)
    place_bed(buf, "wind_rush_freefall.wav", t_dive, t_ret + 0.25, gain=0.055, lo=90.0, hi=1400.0, fade_s=0.30, rate=0.84)
    place_bed(buf, "underwater_rumble.wav", t_dive - 0.15, t_ret + 0.25, gain=0.075, lo=48.0, hi=420.0, fade_s=0.30, rate=0.95)
    place_bed(buf, "wind_rush_freefall.wav", t_ret, C.DURATION_S, gain=0.095, lo=100.0, hi=2400.0, fade_s=0.35, rate=0.92)

    # ── BEAT 1 (0.00-8.00s): 150 mph Approach Scream, Heavy Tire Deck Slam, Oleo Crush & Hook Scrape ──
    place_layered(buf, [
        {"name": "jet_afterburner_roar.wav", "offset_ms": 0.0, "gain": 0.62, "rate": 1.24, "bp": (160.0, 4600.0), "dur": t_td + 0.25, "pan": -0.35, "fade_in": 0.28, "fade_out": 0.14},
        {"name": "wind_rush_freefall.wav", "offset_ms": 120.0, "gain": 0.42, "rate": 1.32, "bp": (320.0, 5200.0), "dur": t_td + 0.10, "pan": -0.20, "fade_in": 0.32, "fade_out": 0.12},
        {"name": "cinema_riser_tension.wav", "offset_ms": 480.0, "gain": 0.34, "rate": 1.05, "hp": 140.0, "dur": max(1.0, t_td - 0.45), "fade_in": 0.25, "fade_out": 0.06},
    ], 0.04, master_gain=0.84, pan=-0.10, reverb=0.14)

    # Tire touchdown slam (f=196) — massive 45,000-lb carrier deck impact + steel hull shudder
    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 1.00, "rate": 0.84, "lp": 900.0, "sub_hz": 46.0, "sub_gain": 0.58},
        {"name": "punch_hit_heavy.wav", "offset_ms": 6.0, "gain": 0.92, "rate": 0.78, "lp": 1600.0},
        {"name": "metal_impact_clang.wav", "offset_ms": 10.0, "gain": 0.74, "rate": 0.88, "bp": (180.0, 3200.0)},
        {"name": "cinema_sub_drop.wav", "offset_ms": 14.0, "gain": 0.58, "rate": 0.92, "lp": 240.0, "dur": 1.25},
    ], t_td, master_gain=1.08, pan=0.0, reverb=0.16)

    # Oleo landing-gear hydraulic crush peak (f=339)
    place_layered(buf, [
        {"name": "hydraulic_hiss.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 0.76, "bp": (180.0, 2400.0), "dur": 1.10},
        {"name": "ship_hull_groan.wav", "offset_ms": 18.0, "gain": 0.66, "rate": 0.92, "lp": 950.0, "dur": 1.25},
        {"name": "metal_clank_heavy.wav", "offset_ms": 0.0, "gain": 0.58, "rate": 0.86, "lp": 2800.0},
    ], t_str, master_gain=0.88, pan=-0.05, reverb=0.14)

    # Forged tailhook striking & scraping steel deck with sparks (f=432)
    place_layered(buf, [
        {"name": "metal_impact_clang.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.18, "hp": 380.0, "dur": 0.65},
        {"name": "metal_scrape_slide.wav", "offset_ms": 12.0, "gain": 0.78, "rate": 1.08, "bp": (800.0, 6800.0), "dur": 2.40},
        {"name": "electric_spark_zap.wav", "offset_ms": 60.0, "gain": 0.36, "rate": 1.38, "hp": 1800.0, "dur": 0.55, "pan": -0.14},
    ], t_hk, master_gain=0.86, pan=0.0, reverb=0.12)
    place_bed(buf, "metal_scrape_slide.wav", t_hk + 1.40, t_w1 - 0.15, gain=0.14, lo=1100.0, hi=6400.0, fade_s=0.22, rate=1.12)

    # ── BEAT 2 (8.00-19.50s): Dual-Throttle Jam, Twin F414 Afterburner Bolter Surge, Wire #1/#2 Skips ──
    place_layered(buf, [
        {"name": "metal_latch_snap.wav", "offset_ms": 0.0, "gain": 0.95, "rate": 1.06, "hp": 220.0},
        {"name": "gun_cock_slide.wav", "offset_ms": 22.0, "gain": 0.80, "rate": 0.96, "bp": (320.0, 5600.0)},
    ], t_thr, master_gain=0.92, pan=-0.16, reverb=0.08)

    # Afterburner ignition + sustained twin F414 full-power bolter roar through Wire #3 catch
    place_layered(buf, [
        {"name": "fire_whoosh_ignite.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.88, "lp": 2400.0, "sub_hz": 52.0, "sub_gain": 0.42},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 24.0, "gain": 0.94, "rate": 1.00, "bp": (90.0, 4200.0), "dur": 4.20},
        {"name": "rocket_engine_roar.wav", "offset_ms": 40.0, "gain": 0.52, "rate": 0.86, "lp": 1200.0, "dur": 3.80},
    ], t_ab, master_gain=0.90, pan=0.0, reverb=0.14)
    place_bed(buf, "jet_afterburner_roar.wav", t_ab + 2.80, t_ret + 1.60, gain=0.22, lo=95.0, hi=3200.0, fade_s=0.32, rate=1.02)

    # Bolter skyward surge + Wire #1 / Wire #2 skip zips
    place_layered(buf, [
        {"name": "jet_afterburner_roar.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.12, "bp": (140.0, 4400.0), "dur": 2.80},
        {"name": "cinema_riser_tension.wav", "offset_ms": 80.0, "gain": 0.40, "rate": 1.08, "hp": 180.0, "dur": 2.40},
    ], t_blt, master_gain=0.78, pan=0.12, reverb=0.14)
    for t_wx, r_wx, p_wx in ((t_w1, 1.18, -0.14), (t_w2, 1.28, 0.14)):
        place_layered(buf, [
            {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.62, "rate": r_wx, "hp": 220.0, "dur": 0.45},
            {"name": "metal_scrape_slide.wav", "offset_ms": 14.0, "gain": 0.48, "rate": r_wx * 1.06, "hp": 1400.0, "dur": 0.24},
        ], t_wx, master_gain=0.78, pan=p_wx, reverb=0.10)
    # Crisp pre-climax breath whoosh inside 300ms BGM silence leading straight into Wire #3 catch
    place_foley(buf, "cinema_whoosh_fast.wav", t_sil0 + 0.04, gain=0.38, rate=1.45, hp=260.0, lp=3600.0, dur=0.26, fade_out=0.04)

    # ── BEAT 3 (19.80-28.80s): CLIMAX — Wire #3 Snag, Spark Shower & Transparent-Deck Mk 7 Hydraulics ──
    place_layered(buf, [
        {"name": "cable_snap_whip.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 0.94, "hp": 140.0},
        {"name": "metal_impact_clang.wav", "offset_ms": 4.0, "gain": 0.98, "rate": 0.92, "bp": (160.0, 6200.0), "sub_hz": 45.0, "sub_gain": 0.64},
        {"name": "metal_clank_heavy.wav", "offset_ms": 10.0, "gain": 0.84, "rate": 0.80, "lp": 2600.0},
        {"name": "cinema_sub_drop.wav", "offset_ms": 12.0, "gain": 0.72, "rate": 0.88, "lp": 220.0, "dur": 1.45},
    ], t_snag, master_gain=1.14, pan=0.0, reverb=0.18)

    # Blazing shower of sparks + braided steel cable whip sizzle (f=1285)
    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 1.18, "bp": (1400.0, 9200.0), "dur": 1.90},
        {"name": "electric_spark_zap.wav", "offset_ms": 20.0, "gain": 0.68, "rate": 1.28, "hp": 1800.0, "dur": 0.85, "pan": -0.22},
        {"name": "fire_crackle_loop.wav", "offset_ms": 35.0, "gain": 0.62, "rate": 1.15, "hp": 2200.0, "dur": 2.10, "pan": 0.18},
        {"name": "cable_snap_whip.wav", "offset_ms": 110.0, "gain": 0.64, "rate": 0.84, "bp": (240.0, 4800.0)},
    ], t_spk, master_gain=0.96, pan=0.0, reverb=0.14)

    # High-speed purchase-cable payout strain through fairlead sheaves (f=1389)
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.74, "rate": 1.22, "bp": (260.0, 4800.0), "dur": 1.50},
        {"name": "metal_tear_rupture.wav", "offset_ms": 30.0, "gain": 0.52, "rate": 0.92, "bp": (220.0, 3200.0), "dur": 1.20},
    ], t_pay, master_gain=0.84, pan=0.08, reverb=0.14)

    # Smooth continuous X-ray crane reveal through transparent carrier flight deck (f=1441)
    place_foley(buf, "cinema_whoosh_fast.wav", t_dive - 0.18, gain=0.56, rate=0.88, bp=(120.0, 2800.0), dur=0.95, reverb=0.16)

    # Spinning 18:1 cast-iron Mk 7 sheaves below transparent deck (f=1446)
    place_layered(buf, [
        {"name": "machinery_servo.wav", "offset_ms": 0.0, "gain": 0.96, "rate": 1.14, "bp": (220.0, 5200.0), "dur": 3.40, "pan": -0.18},
        {"name": "machinery_servo.wav", "offset_ms": 55.0, "gain": 0.82, "rate": 0.82, "bp": (140.0, 2800.0), "dur": 3.60, "pan": 0.18},
        {"name": "metal_scrape_slide.wav", "offset_ms": 30.0, "gain": 0.56, "rate": 0.94, "bp": (900.0, 4600.0), "dur": 2.90},
    ], t_shv, master_gain=0.96, pan=0.0, reverb=0.16)

    # HERO Mk 7 4,000 PSI Hydraulic Brake Cylinder Compression & Metered Orifice Valve Surge (f=1567)
    place_layered(buf, [
        {"name": "hydraulic_hiss.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 0.86, "bp": (160.0, 4800.0), "dur": 2.85, "pan": -0.12},
        {"name": "pneumatic_release.wav", "offset_ms": 28.0, "gain": 0.92, "rate": 0.78, "bp": (220.0, 5200.0), "dur": 1.95, "pan": 0.14},
        {"name": "ship_hull_groan.wav", "offset_ms": 15.0, "gain": 0.88, "rate": 0.84, "lp": 720.0, "dur": 2.60, "sub_hz": 48.0, "sub_gain": 0.52},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.64, "rate": 0.90, "lp": 200.0, "dur": 1.40},
    ], t_hyd, master_gain=1.04, pan=0.0, reverb=0.18)

    # ── BEAT 4 (28.80-34.00s): Smooth Chase Crane-Out, 320-Ft Dead Stop, Nose Dip & F414 Idle Spool-Down ──
    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 0.96, "bp": (140.0, 3200.0), "dur": 0.85},
        {"name": "jet_afterburner_roar.wav", "offset_ms": 60.0, "gain": 0.66, "rate": 0.92, "bp": (100.0, 3000.0), "dur": 1.90, "fade_out": 0.45},
    ], t_ret - 0.10, master_gain=0.84, pan=0.0, reverb=0.14)

    # Exact 320-ft dead stop (f=1836) — cable locks taut, hydraulic pressure relieves
    place_layered(buf, [
        {"name": "body_impact_thud.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 0.80, "lp": 820.0, "sub_hz": 48.0, "sub_gain": 0.46},
        {"name": "cable_snap_whip.wav", "offset_ms": 10.0, "gain": 0.72, "rate": 0.74, "bp": (160.0, 3200.0)},
        {"name": "pneumatic_release.wav", "offset_ms": 22.0, "gain": 0.74, "rate": 0.92, "bp": (280.0, 4400.0), "dur": 1.35},
    ], t_stop, master_gain=0.96, pan=0.0, reverb=0.15)

    # Nose-strut dip settle (f=1878) & twin F414 turbine spool-down to carrier deck idle (f=1920)
    place_layered(buf, [
        {"name": "punch_hit_heavy.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 0.72, "lp": 760.0},
        {"name": "metal_clank_heavy.wav", "offset_ms": 8.0, "gain": 0.62, "rate": 0.82, "lp": 2200.0},
        {"name": "hydraulic_hiss.wav", "offset_ms": 18.0, "gain": 0.58, "rate": 0.95, "bp": (260.0, 3200.0), "dur": 0.85},
    ], t_dip, master_gain=0.90, pan=0.06, reverb=0.12)

    place_layered(buf, [
        {"name": "jet_afterburner_roar.wav", "offset_ms": 0.0, "gain": 0.56, "rate": 0.74, "bp": (85.0, 1800.0), "dur": max(1.2, C.DURATION_S - t_idle - 0.06), "fade_out": 1.15},
        {"name": "steam_catapult_hiss.wav", "offset_ms": 80.0, "gain": 0.34, "rate": 0.88, "bp": (420.0, 4200.0), "dur": 1.80, "fade_out": 0.70},
    ], t_idle, master_gain=0.80, pan=0.0, reverb=0.14)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley CC0 stem -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
