"""gen_sfx.py — Studio Real-Foley Engine for S2-23 Bunker Buster (`studio_sfx_engine`, ZERO synth, <= 240 lines)."""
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

import bunker_contract as C  # noqa: E402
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


def _tf(frame: int) -> float:
    return float(frame) / float(C.FPS)


def _write_sfx_wav(buf: np.ndarray, out_wav: Path) -> float:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    n_fi, n_fo = int(round(0.010 * SR)), int(round(0.22 * SR))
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

    # Mode C rocky desert wind -> Mode D subterranean bunker cavern pressure rumble
    t_sub = _t("concrete_impact")
    place_bed(buf, "wind_rush_freefall.wav", 0.0, t_sub + 0.9, gain=0.032, lo=95.0, hi=1200.0, fade_s=0.35, rate=0.72)
    place_bed(buf, "underwater_rumble.wav", t_sub, C.DURATION_S, gain=0.042, lo=32.0, hi=240.0, fade_s=0.55, rate=0.56)
    place_bed(buf, "wind_rush_freefall.wav", t_sub, C.DURATION_S, gain=0.014, lo=70.0, hi=420.0, fade_s=0.45, rate=0.46)

    # Beat 1A: Thin-skin Mk-82 bomb falling whistle -> shallow surface roof concrete slap explosion
    place_layered(buf, [
        {"name": "wind_rush_freefall.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.38, "bp": (380.0, 3200.0), "dur": 2.22, "fade_in": 0.14, "fade_out": 0.06},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 950.0, "gain": 0.72, "rate": 0.78, "bp": (260.0, 2800.0), "dur": 1.25},
        {"name": "bullet_whizz.wav", "offset_ms": 1720.0, "gain": 0.56, "rate": 0.62, "bp": (500.0, 3600.0), "dur": 0.52},
    ], _t("normal_bomb_whistle"), master_gain=0.84, pan=-0.22, reverb=0.12)

    place_layered(buf, [
        {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.02, "rate": 1.12, "hp": 110.0, "dur": 0.95},
        {"name": "explosion_deep_boom.wav", "offset_ms": 6.0, "gain": 0.78, "rate": 1.18, "lp": 950.0, "dur": 1.10, "sub_hz": 58.0, "sub_gain": 0.42},
        {"name": "debris_fall_dirt.wav", "offset_ms": 40.0, "gain": 0.74, "rate": 1.08, "hp": 220.0, "dur": 1.35, "pan": -0.15},
    ], _t("normal_roof_explode"), master_gain=1.02, pan=-0.22, reverb=0.14)

    # Beat 1B: GBU-28 supersonic vertical dive roar & forged steel casing cutaway slide
    place_layered(buf, [
        {"name": "jet_afterburner_roar.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.16, "bp": (160.0, 3800.0), "dur": 4.02, "fade_in": 0.14, "fade_out": 0.08},
        {"name": "wind_rush_freefall.wav", "offset_ms": 120.0, "gain": 0.86, "rate": 1.48, "bp": (320.0, 4400.0), "dur": 3.88, "fade_in": 0.16, "fade_out": 0.06},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 2800.0, "gain": 0.76, "rate": 0.86, "dur": 1.25},
    ], _t("gbu28_dive_start"), master_gain=0.90, pan=0.04, reverb=0.10)

    place_layered(buf, [
        {"name": "metal_scrape_slide.wav", "offset_ms": 0.0, "gain": 0.82, "rate": 0.88, "bp": (240.0, 4200.0), "dur": 0.48},
        {"name": "metal_clank_heavy.wav", "offset_ms": 48.0, "gain": 0.92, "rate": 0.92, "hp": 120.0, "dur": 0.42},
        {"name": "metal_latch_snap.wav", "offset_ms": 110.0, "gain": 0.74, "rate": 1.05, "hp": 360.0},
    ], _t("casing_cutaway_open"), master_gain=0.92, pan=0.0, reverb=0.12)

    # Beat 2: Supersonic roof concrete slab punch + #11 steel rebar snap & molten spark shear
    place_layered(buf, [
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 1.05, "rate": 0.88, "lp": 240.0, "dur": 1.65},
        {"name": "explosion_deep_boom.wav", "offset_ms": 0.0, "gain": 1.08, "rate": 0.86, "lp": 860.0, "dur": 1.95, "sub_hz": 42.0, "sub_gain": 0.68},
        {"name": "concrete_crush.wav", "offset_ms": 6.0, "gain": 1.12, "rate": 0.94, "hp": 80.0, "dur": 2.25},
        {"name": "metal_impact_clang.wav", "offset_ms": 4.0, "gain": 0.76, "rate": 0.82, "bp": (320.0, 4800.0), "dur": 0.75},
    ], _t("concrete_impact"), master_gain=1.14, pan=0.0, reverb=0.20)

    place_layered(buf, [
        {"name": "cable_snap_whip.wav", "offset_ms": 0.0, "gain": 1.04, "rate": 1.06, "hp": 260.0, "pan": -0.26},
        {"name": "metal_tear_rupture.wav", "offset_ms": 16.0, "gain": 1.08, "rate": 0.92, "hp": 160.0, "dur": 1.85},
        {"name": "concrete_crush.wav", "offset_ms": 28.0, "gain": 0.92, "rate": 1.04, "bp": (140.0, 3600.0), "dur": 2.00},
        {"name": "electric_spark_zap.wav", "offset_ms": 55.0, "gain": 0.66, "rate": 1.24, "hp": 900.0, "dur": 0.55, "pan": 0.24},
        {"name": "cable_snap_whip.wav", "offset_ms": 340.0, "gain": 0.92, "rate": 1.18, "hp": 320.0, "pan": 0.28},
        {"name": "cable_snap_whip.wav", "offset_ms": 720.0, "gain": 0.82, "rate": 0.96, "hp": 260.0, "pan": -0.20},
    ], _t("rebar_snap_crunch"), master_gain=1.04, pan=0.0, reverb=0.18)

    # Beat 3A-3B: Tail HTVSF zoom -> shockwave telemetry pulse -> concrete breaks to open air -> zero-G drop
    place_layered(buf, [
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 0.0, "gain": 0.66, "rate": 1.22, "bp": (220.0, 3200.0), "dur": 0.65},
        {"name": "metal_latch_snap.wav", "offset_ms": 42.0, "gain": 0.68, "rate": 1.28, "hp": 520.0},
    ], _t("tail_fuze_zoom"), master_gain=0.84, pan=0.0, reverb=0.12)

    place_layered(buf, [
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 0.88, "rate": 1.08, "lp": 280.0, "dur": 0.85},
        {"name": "concrete_crush.wav", "offset_ms": 8.0, "gain": 0.66, "rate": 0.84, "bp": (120.0, 1400.0), "dur": 0.95},
        {"name": "electric_spark_zap.wav", "offset_ms": 14.0, "gain": 0.54, "rate": 1.48, "hp": 1100.0, "dur": 0.28},
    ], _t("shockwave_measure"), master_gain=0.88, pan=0.0, reverb=0.16)

    place_layered(buf, [
        {"name": "concrete_crush.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.08, "hp": 120.0, "dur": 0.95},
        {"name": "debris_fall_dirt.wav", "offset_ms": 18.0, "gain": 0.86, "rate": 0.96, "hp": 180.0, "dur": 1.35},
        {"name": "cinema_whoosh_fast.wav", "offset_ms": 40.0, "gain": 0.72, "rate": 0.92, "bp": (180.0, 2600.0), "dur": 0.85},
    ], _t("open_air_drop"), master_gain=0.92, pan=0.0, reverb=0.22)

    place_layered(buf, [
        {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.84, "bp": (420.0, 4800.0), "dur": 0.52},
        {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.72, "rate": 1.32, "hp": 650.0},
    ], _t("decel_drop_beep"), master_gain=0.88, pan=0.0, reverb=0.14)

    # Beat 3C: Floor 1 -> Floor 2 -> Floor 3 escalating smart-fuze pings + exact Floor 1 & Floor 2 slab punches
    for key, rate, pan in (("floor_1_ping", 0.96, -0.10), ("floor_2_ping", 1.15, 0.0), ("floor_3_ping", 1.36, 0.10)):
        place_layered(buf, [
            {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 1.06, "rate": rate, "hp": 320.0, "dur": 0.58},
            {"name": "gun_click_sear.wav", "offset_ms": 0.0, "gain": 0.78, "rate": 1.24 * rate, "hp": 720.0},
            {"name": "cinema_sub_drop.wav", "offset_ms": 6.0, "gain": 0.62, "rate": 1.15, "lp": 220.0, "dur": 0.36},
        ], _t(key), master_gain=1.04, pan=pan, reverb=0.16)

    for f_slab, rate_s, pan_s in ((1315, 1.00, -0.06), (1373, 0.92, 0.06)):
        place_layered(buf, [
            {"name": "concrete_crush.wav", "offset_ms": 0.0, "gain": 1.04, "rate": rate_s, "sub_hz": 46.0, "sub_gain": 0.56, "dur": 0.68},
            {"name": "metal_clank_heavy.wav", "offset_ms": 4.0, "gain": 0.86, "rate": rate_s * 1.08, "hp": 160.0, "dur": 0.45},
            {"name": "cable_snap_whip.wav", "offset_ms": 14.0, "gain": 0.76, "rate": 1.16, "hp": 280.0, "pan": -pan_s * 2.5},
            {"name": "electric_spark_zap.wav", "offset_ms": 22.0, "gain": 0.52, "rate": 1.30, "hp": 950.0, "dur": 0.25},
        ], _tf(f_slab), master_gain=1.02, pan=pan_s, reverb=0.20)

    # Beat 4A: Deep command vault amber warhead arming sequence (finishes cleanly right before 300ms BGM silence)
    place_layered(buf, [
        {"name": "sonar_ping.wav", "offset_ms": 0.0, "gain": 0.92, "rate": 1.48, "hp": 480.0, "dur": 0.22},
        {"name": "sonar_ping.wav", "offset_ms": 190.0, "gain": 0.98, "rate": 1.70, "hp": 540.0, "dur": 0.22},
        {"name": "sonar_ping.wav", "offset_ms": 380.0, "gain": 1.06, "rate": 1.94, "hp": 620.0, "dur": 0.28},
        {"name": "electric_spark_zap.wav", "offset_ms": 370.0, "gain": 0.74, "rate": 1.38, "hp": 800.0, "dur": 0.30},
        {"name": "metal_latch_snap.wav", "offset_ms": 385.0, "gain": 0.96, "rate": 1.22, "hp": 420.0},
        {"name": "gun_click_sear.wav", "offset_ms": 620.0, "gain": 0.94, "rate": 1.36, "hp": 600.0},
    ], _t("fuze_amber_arm"), master_gain=1.02, pan=0.0, reverb=0.14)

    # Beat 4B CLIMAX: Buried command-vault detonation right after 300ms silence -> console rip -> wall bounce -> collapse
    place_layered(buf, [
        {"name": "explosion_crack_c4.wav", "offset_ms": 0.0, "gain": 1.14, "rate": 0.96, "hp": 55.0},
        {"name": "explosion_concussion.wav", "offset_ms": 4.0, "gain": 1.18, "rate": 0.90, "sub_hz": 38.0, "sub_gain": 0.85},
        {"name": "explosion_deep_boom.wav", "offset_ms": 10.0, "gain": 1.16, "rate": 0.84, "dur": 2.95},
        {"name": "cinema_sub_drop.wav", "offset_ms": 0.0, "gain": 1.08, "rate": 0.80, "lp": 200.0, "dur": 2.40},
        {"name": "metal_tear_rupture.wav", "offset_ms": 24.0, "gain": 0.82, "rate": 0.96, "hp": 220.0, "dur": 1.45, "pan": -0.22},
        {"name": "glass_shatter_heavy.wav", "offset_ms": 36.0, "gain": 0.68, "rate": 1.05, "hp": 650.0, "dur": 1.10, "pan": 0.26},
    ], _t("vault_detonation"), master_gain=1.22, pan=0.0, reverb=0.34)

    # Trapped shockwave slamming L -> R -> L -> R off thick reinforced vault walls
    for dt_ms, pan_b, g_b, rate_b in ((0.0, -0.72, 1.00, 0.96), (270.0, 0.72, 0.88, 1.04), (560.0, -0.58, 0.76, 0.90), (880.0, 0.56, 0.64, 0.98)):
        place_layered(buf, [
            {"name": "explosion_concussion.wav", "offset_ms": 0.0, "gain": g_b, "rate": rate_b, "lp": 1100.0, "dur": 0.85, "sub_hz": 44.0, "sub_gain": 0.52 * g_b},
            {"name": "cannon_boom.wav", "offset_ms": 8.0, "gain": g_b * 0.72, "rate": rate_b * 0.92, "lp": 820.0, "dur": 0.75},
            {"name": "metal_clank_heavy.wav", "offset_ms": 12.0, "gain": g_b * 0.52, "rate": rate_b * 1.12, "bp": (260.0, 3200.0), "dur": 0.45},
        ], _t("wall_shock_bounce") + dt_ms * 1e-3, master_gain=1.04, pan=pan_b, reverb=0.28)

    # Buckling columns & inward multi-floor concrete fortress collapse seismic cascade
    place_layered(buf, [
        {"name": "ship_hull_groan.wav", "offset_ms": 0.0, "gain": 0.86, "rate": 0.76, "bp": (75.0, 1400.0), "dur": 2.45},
        {"name": "concrete_crush.wav", "offset_ms": 18.0, "gain": 1.14, "rate": 0.82, "sub_hz": 40.0, "sub_gain": 0.68, "dur": 2.95},
        {"name": "explosion_deep_boom.wav", "offset_ms": 85.0, "gain": 0.96, "rate": 0.78, "lp": 640.0, "dur": 2.85},
        {"name": "debris_fall_dirt.wav", "offset_ms": 140.0, "gain": 1.02, "rate": 0.88, "hp": 120.0, "dur": 2.90, "pan": -0.18},
        {"name": "debris_fall_dirt.wav", "offset_ms": 620.0, "gain": 0.92, "rate": 0.78, "hp": 110.0, "dur": 2.40, "pan": 0.22},
    ], _t("bunker_collapse"), master_gain=1.14, pan=0.0, reverb=0.30)
    place_foley(buf, "concrete_crush.wav", _t("bunker_collapse") + 1.15, gain=0.72, pan=-0.12, rate=0.74, lp=920.0, dur=1.95, reverb=0.26)

    peak = _write_sfx_wav(buf, out_wav)
    print(f"[gen_sfx] Real-Foley Bunker Buster V2 -> {out_wav.name} ({C.DURATION_S:.2f}s, peak={peak:.2f})", flush=True)
    return out_wav


def generate_sfx() -> Path:
    return build_sfx_stem(SFX_WAV)


if __name__ == "__main__":
    generate_sfx()
